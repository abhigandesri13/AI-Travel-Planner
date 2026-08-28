"""Deterministic practical execution checks for the AI Travel Planner."""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any, Dict, Optional

from core.schemas import TripPlan


_TIME_RE = re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?:\s*(am|pm))?", re.IGNORECASE)
_GENERIC_LOCATION_WORDS = {
    "bus", "stand", "station", "railway", "junction", "terminal", "depot",
    "airport", "central", "international", "domestic", "metro", "road",
}


def parse_time_minutes(value: str) -> Optional[int]:
    """Parse a clock or ISO datetime value and return minutes after midnight."""
    if not value:
        return None

    text = str(value).strip()

    # Prefer ISO datetime/date when present.
    try:
        iso = text.replace("Z", "+00:00")
        dt = datetime.fromisoformat(iso)
        return dt.hour * 60 + dt.minute
    except ValueError:
        pass

    match = _TIME_RE.search(text)
    if not match:
        return None

    hour = int(match.group(1))
    minute = int(match.group(2))
    suffix = (match.group(3) or "").lower()

    if minute > 59:
        return None

    if suffix:
        if not 1 <= hour <= 12:
            return None
        if suffix == "pm" and hour != 12:
            hour += 12
        elif suffix == "am" and hour == 12:
            hour = 0
    elif hour > 23:
        return None

    return hour * 60 + minute


def parse_datetime_value(value: str, reference_date: Optional[date] = None) -> Optional[datetime]:
    """Parse ISO datetime first, then attach a reference date to a clock-only value."""
    if not value:
        return None

    text = str(value).strip()

    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        pass

    try:
        parsed_time = parse_time_minutes(text)
        if parsed_time is None:
            return None
        ref = reference_date or date.today()
        return datetime.combine(ref, datetime.min.time()) + timedelta(minutes=parsed_time)
    except Exception:
        return None


def duration_text(minutes: Optional[int]) -> str:
    if minutes is None:
        return "—"
    total = max(0, int(minutes))
    hours, mins = divmod(total, 60)
    if hours and mins:
        return f"{hours}h {mins}m"
    if hours:
        return f"{hours}h"
    return f"{mins}m"


def _normalize_location(value: str) -> str:
    """Normalize common station/terminal suffixes for route comparisons."""
    text = re.sub(r"[^a-z0-9\s]", " ", str(value or "").lower())
    text = re.sub(r"\s+", " ", text).strip()

    tokens = [token for token in text.split() if token not in _GENERIC_LOCATION_WORDS]
    return " ".join(tokens)


def locations_match(a: str, b: str) -> bool:
    """Match a city against its station/terminal/airport representation."""
    na = _normalize_location(a)
    nb = _normalize_location(b)

    if not na or not nb:
        return False

    if na == nb or na in nb or nb in na:
        return True

    # Exact city-like token overlap is useful for "Goa" vs "Madgaon Goa".
    ta, tb = set(na.split()), set(nb.split())
    meaningful = ta & tb
    return len(meaningful) >= 1


def _activity_windows(day) -> list[dict[str, Any]]:
    windows = []
    for activity in day.activities:
        start = parse_time_minutes(activity.time)
        if start is None:
            continue
        duration = max(0, int(activity.duration_minutes))
        windows.append(
            {
                "time": activity.time,
                "name": activity.name,
                "category": activity.category,
                "duration_minutes": duration,
                "start_minutes": start,
                "end_minutes": start + duration,
                "end_time": f"{((start + duration) // 60) % 24:02d}:{(start + duration) % 60:02d}",
                "estimated_cost": float(activity.estimated_cost),
            }
        )
    windows.sort(key=lambda item: item["start_minutes"])
    return windows


def _meal_coverage(day) -> dict[str, bool]:
    coverage = {"breakfast": False, "lunch": False, "snack": False, "dinner": False}
    for meal in day.meals:
        kind = (meal.meal_type or "").strip().lower()
        for key in coverage:
            if key in kind:
                coverage[key] = True
                break
    return coverage


def _infer_load(workload_minutes: int, pace: str) -> str:
    pace = (pace or "balanced").strip().lower()

    if pace == "relaxed":
        if workload_minutes <= 300:
            return "light"
        if workload_minutes <= 420:
            return "balanced"
        if workload_minutes <= 540:
            return "busy"
        return "overloaded"

    if pace == "packed":
        if workload_minutes <= 300:
            return "light"
        if workload_minutes <= 600:
            return "balanced"
        if workload_minutes <= 720:
            return "busy"
        return "overloaded"

    if workload_minutes < 180:
        return "light"
    if workload_minutes <= 480:
        return "balanced"
    if workload_minutes <= 600:
        return "busy"
    return "overloaded"


def _safe_start_date(plan: TripPlan) -> date:
    try:
        return date.fromisoformat(plan.start_date)
    except ValueError:
        return date.today()


def _journey_absolute_edge(journey, first: bool, reference_date: date) -> Optional[datetime]:
    legs = list(journey.legs or [])
    if not legs:
        return None

    leg = legs[0] if first else legs[-1]
    value = leg.departure_time if first else leg.arrival_time
    return parse_datetime_value(value, reference_date)


def optimize_trip_execution(plan: TripPlan) -> Dict[str, Any]:
    """Analyze the itinerary using calendar-aware timing and route normalization."""
    warnings: list[str] = []
    recommendations: list[str] = []
    day_summaries: list[dict[str, Any]] = []

    total_activity_minutes = 0
    total_local_travel_minutes = 0
    total_schedule_gap_minutes = 0
    total_overlap_minutes = 0

    meal_counts = {"breakfast": 0, "lunch": 0, "snack": 0, "dinner": 0}

    trip_start = _safe_start_date(plan)
    final_itinerary_date = trip_start + timedelta(days=max(0, len(plan.daily_itinerary) - 1))

    for day in plan.daily_itinerary:
        windows = _activity_windows(day)
        activity_minutes = sum(item["duration_minutes"] for item in windows)
        local_minutes = sum(max(0, int(seg.duration_minutes)) for seg in day.transport)

        total_activity_minutes += activity_minutes
        total_local_travel_minutes += local_minutes

        coverage = _meal_coverage(day)
        for key, present in coverage.items():
            if present:
                meal_counts[key] += 1

        overlap_minutes = 0
        gap_minutes = 0
        previous_end = None

        for item in windows:
            start = item["start_minutes"]
            end = item["end_minutes"]

            if previous_end is not None:
                delta = start - previous_end
                if delta < 0:
                    overlap_minutes += abs(delta)
                    warnings.append(
                        f"Day {day.day_number} has overlapping activities around "
                        f"{item['time']} ({item['name']})."
                    )
                else:
                    gap_minutes += delta

            previous_end = max(previous_end or end, end)

        total_schedule_gap_minutes += gap_minutes
        total_overlap_minutes += overlap_minutes

        workload = activity_minutes + local_minutes
        pace = getattr(plan, "activity_pace", "balanced")
        load_status = _infer_load(workload, pace)

        if load_status == "overloaded":
            warnings.append(
                f"Day {day.day_number} is overloaded ({duration_text(workload)} active workload)."
            )
            recommendations.append(
                f"Reduce Day {day.day_number} by one major activity or add a longer rest block."
            )
        elif load_status == "busy":
            warnings.append(
                f"Day {day.day_number} is busy ({duration_text(workload)} active workload)."
            )
            recommendations.append(
                f"Keep flexible buffers on Day {day.day_number} for traffic and delays."
            )

        day_summaries.append(
            {
                "day_number": day.day_number,
                "title": day.title,
                "activity_minutes": activity_minutes,
                "local_travel_minutes": local_minutes,
                "workload_minutes": workload,
                "workload_text": duration_text(workload),
                "load_status": load_status,
                "activity_windows": windows,
                "schedule_gap_minutes": gap_minutes,
                "overlap_minutes": overlap_minutes,
                "meal_coverage": coverage,
                "meal_count": len(day.meals),
                "transport_segment_count": len(day.transport),
                "daily_cost": float(day.daily_estimated_cost),
            }
        )

    # Meal checks are calendar-aware:
    # - Arrival day may reasonably omit breakfast when arriving later in the day.
    # - Final-day dinner is optional when the return leaves before dinner.
    days = len(plan.daily_itinerary)
    outbound_last = plan.outbound_journey.legs[-1] if plan.outbound_journey.legs else None
    return_first = plan.return_journey.legs[0] if plan.return_journey.legs else None

    arrival_dt = (
        parse_datetime_value(outbound_last.arrival_time, trip_start)
        if outbound_last else None
    )
    return_departure_dt = (
        parse_datetime_value(return_first.departure_time, final_itinerary_date)
        if return_first else None
    )

    for meal_name in ("breakfast", "lunch", "dinner"):
        missing_days = days - meal_counts[meal_name]

        # Allow breakfast on the first destination day to be omitted when
        # estimated arrival is after 10:00.
        if meal_name == "breakfast" and arrival_dt is not None and arrival_dt.hour >= 10:
            missing_days = max(0, missing_days - 1)

        # Allow dinner on the final itinerary day when return departure is before 18:30.
        if meal_name == "dinner" and return_departure_dt is not None:
            if return_departure_dt.date() <= final_itinerary_date and (
                return_departure_dt.hour + return_departure_dt.minute / 60 < 18.5
            ):
                missing_days = max(0, missing_days - 1)

        if missing_days > 0:
            warnings.append(
                f"Meal planning is incomplete: {days - missing_days}/{days} days include {meal_name}."
            )

    # Route coverage: compare location semantics rather than exact strings.
    outbound_legs = list(plan.outbound_journey.legs or [])
    return_legs = list(plan.return_journey.legs or [])

    route_coverage_ok = bool(
        outbound_legs
        and return_legs
        and locations_match(outbound_legs[0].from_location, plan.origin)
        and locations_match(outbound_legs[-1].to_location, plan.destination)
        and locations_match(return_legs[0].from_location, plan.destination)
        and locations_match(return_legs[-1].to_location, plan.origin)
    )

    if not route_coverage_ok:
        warnings.append(
            "Route coverage needs review: outbound should reach the destination "
            "and the return should finish at the starting point."
        )

    # Calendar-aware buffers.
    first_activity_start = None
    if day_summaries and day_summaries[0]["activity_windows"]:
        first_activity_start = day_summaries[0]["activity_windows"][0]["start_minutes"]

    arrival_buffer_minutes: Optional[int] = None
    if arrival_dt is not None and first_activity_start is not None:
        activity_date = trip_start
        candidate = datetime.combine(activity_date, datetime.min.time()) + timedelta(
            minutes=first_activity_start
        )

        # If the journey arrival is on/after the trip's start date and the first
        # activity clock time is earlier than arrival, interpret it as the next day.
        if candidate < arrival_dt:
            candidate += timedelta(days=1)

        arrival_buffer_minutes = int((candidate - arrival_dt).total_seconds() // 60)

        required = 120 if (plan.outbound_journey.total_duration_minutes or 0) >= 360 else 60
        if arrival_buffer_minutes < required:
            warnings.append(
                f"Day 1 has only {duration_text(arrival_buffer_minutes)} between "
                "estimated arrival and the first activity."
            )
            recommendations.append(
                "Move the first major activity later to allow transfer, check-in, food, and recovery."
            )

    # Final activity → return departure. If the return departure includes a date,
    # respect it. Otherwise anchor it to the final itinerary date.
    final_activity_end = None
    if day_summaries and day_summaries[-1]["activity_windows"]:
        final_activity_end = day_summaries[-1]["activity_windows"][-1]["end_minutes"]

    return_buffer_minutes: Optional[int] = None
    if return_departure_dt is not None and final_activity_end is not None:
        final_candidate = datetime.combine(
            final_itinerary_date, datetime.min.time()
        ) + timedelta(minutes=final_activity_end)
        if final_candidate > return_departure_dt:
            final_candidate -= timedelta(days=1)

        return_buffer_minutes = int(
            (return_departure_dt - final_candidate).total_seconds() // 60
        )

        if return_buffer_minutes < 90:
            warnings.append(
                f"Final-day schedule leaves only {duration_text(return_buffer_minutes)} "
                "before estimated return departure."
            )
            recommendations.append(
                "Finish sightseeing earlier and keep at least 90 minutes for checkout and transfer."
            )

    outbound_duration = int(plan.outbound_journey.total_duration_minutes or 0)
    return_duration = int(plan.return_journey.total_duration_minutes or 0)

    total_travel_minutes = outbound_duration + total_local_travel_minutes + return_duration
    active_destination_minutes = total_activity_minutes + total_local_travel_minutes
    average_daily_workload = round(active_destination_minutes / days, 1) if days else 0.0

    penalties = 0.0
    if total_overlap_minutes:
        penalties += 15.0
    if any(item["load_status"] == "overloaded" for item in day_summaries):
        penalties += 15.0
    elif any(item["load_status"] == "busy" for item in day_summaries):
        penalties += 5.0
    if not route_coverage_ok:
        penalties += 15.0
    if arrival_buffer_minutes is not None:
        healthy = 120 if outbound_duration >= 360 else 60
        if arrival_buffer_minutes < healthy:
            penalties += 10.0
    if return_buffer_minutes is not None and return_buffer_minutes < 90:
        penalties += 10.0

    meal_warning_count = sum(
        1 for warning in warnings if warning.startswith("Meal planning is incomplete:")
    )
    penalties += min(10.0, meal_warning_count * 2.5)

    execution_score = round(max(0.0, min(100.0, 100.0 - penalties)), 1)

    if execution_score >= 90:
        readiness = "excellent"
    elif execution_score >= 75:
        readiness = "good"
    elif execution_score >= 60:
        readiness = "needs_attention"
    else:
        readiness = "high_risk"

    return {
        "day_summaries": day_summaries,
        "total_activity_minutes": total_activity_minutes,
        "total_local_travel_minutes": total_local_travel_minutes,
        "total_travel_minutes": total_travel_minutes,
        "total_travel_text": duration_text(total_travel_minutes),
        "outbound_travel_minutes": outbound_duration,
        "return_travel_minutes": return_duration,
        "average_daily_workload_minutes": average_daily_workload,
        "average_daily_workload_text": duration_text(int(average_daily_workload)),
        "total_schedule_gap_minutes": total_schedule_gap_minutes,
        "overlap_minutes": total_overlap_minutes,
        "meal_counts": meal_counts,
        "route_coverage_ok": route_coverage_ok,
        "arrival_buffer_minutes": arrival_buffer_minutes,
        "return_buffer_minutes": return_buffer_minutes,
        "execution_score": execution_score,
        "execution_readiness": readiness,
        "warnings": warnings,
        "recommendations": recommendations,
        "overall_status": "needs_attention" if warnings else "ready_to_execute",
        "notes": [
            "Travel times, fares, and schedules are estimates unless verified through a live provider.",
            "Keep additional buffer for traffic, station/airport procedures, check-in, and unexpected delays.",
            "The execution score is a deterministic planning metric, not a guarantee that a trip will run exactly as scheduled.",
        ],
    }
