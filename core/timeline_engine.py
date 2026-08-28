"""Calendar-aware timeline analysis for the AI Travel Planner."""

from __future__ import annotations

from datetime import date, datetime, time as dt_time, timedelta
from typing import Any, Dict, Optional

from core.trip_optimizer import (
    duration_text,
    parse_datetime_value,
    parse_time_minutes,
)


def format_clock(total_minutes: int) -> str:
    total_minutes = total_minutes % (24 * 60)
    hour = total_minutes // 60
    minute = total_minutes % 60
    return f"{hour:02d}:{minute:02d}"


def build_day_timeline(day) -> list[dict[str, Any]]:
    """Normalize activities, meals, and local transport into a readable sequence."""
    events: list[dict[str, Any]] = []

    for activity in day.activities:
        start = parse_time_minutes(activity.time)
        if start is None:
            continue

        duration = max(0, int(activity.duration_minutes))
        events.append(
            {
                "type": "activity",
                "start_minutes": start,
                "end_minutes": start + duration,
                "start": format_clock(start),
                "end": format_clock(start + duration),
                "title": activity.name,
                "category": activity.category,
                "duration_minutes": duration,
                "cost": float(activity.estimated_cost),
            }
        )

    for meal in day.meals:
        events.append(
            {
                "type": "meal",
                "start_minutes": None,
                "end_minutes": None,
                "start": "Flexible",
                "end": "Flexible",
                "title": meal.suggestion,
                "category": meal.meal_type,
                "duration_minutes": None,
                "cost": float(meal.estimated_cost),
            }
        )

    for segment in day.transport:
        departure = getattr(segment, "departure_time", "")
        arrival = getattr(segment, "arrival_time", "")
        events.append(
            {
                "type": "transport",
                "start_minutes": parse_time_minutes(departure),
                "end_minutes": parse_time_minutes(arrival),
                "start": departure or "Flexible",
                "end": arrival or "Flexible",
                "title": f"{segment.from_location} → {segment.to_location}",
                "category": segment.mode,
                "duration_minutes": int(segment.duration_minutes),
                "cost": float(segment.estimated_cost),
            }
        )

    timed = [event for event in events if event["start_minutes"] is not None]
    untimed = [event for event in events if event["start_minutes"] is None]
    timed.sort(key=lambda event: (event["start_minutes"], event["type"] != "transport"))

    return timed + untimed


def analyze_day_timeline(day) -> Dict[str, Any]:
    timeline = build_day_timeline(day)
    timed = [event for event in timeline if event["start_minutes"] is not None]

    overlaps: list[dict[str, Any]] = []
    gaps: list[dict[str, Any]] = []
    transitions: list[dict[str, Any]] = []

    previous: Optional[dict[str, Any]] = None

    for event in timed:
        if previous is not None:
            gap = event["start_minutes"] - previous["end_minutes"]

            if gap < 0:
                overlaps.append(
                    {
                        "previous": previous["title"],
                        "current": event["title"],
                        "overlap_minutes": abs(gap),
                    }
                )
            else:
                gaps.append(
                    {
                        "after": previous["title"],
                        "before": event["title"],
                        "gap_minutes": gap,
                    }
                )

            transitions.append(
                {
                    "from_event": previous["title"],
                    "to_event": event["title"],
                    "available_buffer_minutes": max(0, gap),
                }
            )

        previous = event

    total_timed_minutes = sum(
        max(0, event["end_minutes"] - event["start_minutes"])
        for event in timed
    )

    largest_gap = max((gap["gap_minutes"] for gap in gaps), default=0)

    return {
        "timeline": timeline,
        "timed_event_count": len(timed),
        "total_timed_minutes": total_timed_minutes,
        "total_timed_text": duration_text(total_timed_minutes),
        "overlaps": overlaps,
        "gaps": gaps,
        "transitions": transitions,
        "largest_gap_minutes": largest_gap,
        "largest_gap_text": duration_text(largest_gap),
        "continuity_status": "conflict" if overlaps else "continuous",
    }


def analyze_trip_timeline(plan) -> Dict[str, Any]:
    """Analyze destination days plus date-aware journey buffers."""
    try:
        trip_start = date.fromisoformat(plan.start_date)
    except ValueError:
        trip_start = date.today()

    days = []
    all_warnings: list[dict[str, Any]] = []

    for day in plan.daily_itinerary:
        analysis = analyze_day_timeline(day)
        analysis["day_number"] = day.day_number
        analysis["title"] = day.title
        days.append(analysis)

        for overlap in analysis["overlaps"]:
            all_warnings.append(
                {"type": "schedule_overlap", "day_number": day.day_number, **overlap}
            )

    outbound_legs = list(plan.outbound_journey.legs or [])
    return_legs = list(plan.return_journey.legs or [])

    arrival_dt = None
    if outbound_legs:
        arrival_dt = parse_datetime_value(
            outbound_legs[-1].arrival_time,
            trip_start,
        )

    return_departure_dt = None
    final_date = trip_start + timedelta(days=max(0, len(plan.daily_itinerary) - 1))

    if return_legs:
        return_departure_dt = parse_datetime_value(
            return_legs[0].departure_time,
            final_date,
        )

    first_activity_dt = None
    if days and days[0]["timeline"]:
        timed = [
            event for event in days[0]["timeline"]
            if event["start_minutes"] is not None
        ]
        if timed:
            first_activity_dt = datetime.combine(
                trip_start,
                dt_time.min,
            ) + timedelta(minutes=timed[0]["start_minutes"])

            if arrival_dt and first_activity_dt < arrival_dt:
                first_activity_dt += timedelta(days=1)

    last_activity_dt = None
    if days:
        timed = [
            event for event in days[-1]["timeline"]
            if event["end_minutes"] is not None
        ]
        if timed:
            last_activity_dt = datetime.combine(
                final_date,
                dt_time.min,
            ) + timedelta(minutes=timed[-1]["end_minutes"])

    arrival_buffer = None
    if arrival_dt and first_activity_dt:
        arrival_buffer = max(
            0,
            int((first_activity_dt - arrival_dt).total_seconds() // 60),
        )

        required = 120 if (plan.outbound_journey.total_duration_minutes or 0) >= 360 else 60
        if arrival_buffer < required:
            all_warnings.append(
                {
                    "type": "arrival_buffer",
                    "message": (
                        f"Only {duration_text(arrival_buffer)} between estimated arrival "
                        "and the first destination activity."
                    ),
                }
            )

    return_buffer = None
    if return_departure_dt and last_activity_dt:
        return_buffer = int(
            (return_departure_dt - last_activity_dt).total_seconds() // 60
        )
        if return_buffer < 90:
            all_warnings.append(
                {
                    "type": "return_buffer",
                    "message": (
                        f"Only {duration_text(max(0, return_buffer))} between the final activity "
                        "and estimated return departure."
                    ),
                }
            )

    return {
        "days": days,
        "arrival_to_first_activity_minutes": arrival_buffer,
        "arrival_to_first_activity_text": duration_text(arrival_buffer),
        "last_activity_to_return_minutes": return_buffer,
        "last_activity_to_return_text": duration_text(return_buffer),
        "conflict_count": sum(len(day["overlaps"]) for day in days),
        "warnings": all_warnings,
        "timeline_status": "needs_attention" if all_warnings else "ready",
    }
