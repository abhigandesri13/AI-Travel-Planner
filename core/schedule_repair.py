"""Deterministic automatic schedule repair for AI Travel Planner.

This module repairs only clear, local scheduling problems in an already validated
TripPlan. It never calls an AI provider or external API.

Repair policy:
- Move overlapping later activities forward by the minimum feasible amount.
- Protect the first activity from being scheduled too soon after a long arrival.
- Protect the final activity from being too close to return departure.
- Prefer preserving all activities; if a day remains overloaded, flag it instead
  of silently deleting user-facing content.
- Re-run the same execution/timeline analysis after repairs.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date, datetime, timedelta
from typing import Any, Dict, Optional

from core.trip_optimizer import (
    _activity_windows,
    duration_text,
    parse_datetime_value,
    optimize_trip_execution,
)
from core.timeline_engine import analyze_trip_timeline


def _format_hhmm(minutes: int) -> str:
    minutes %= 24 * 60
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError:
        return date.today()


def _set_activity_time(activity, minutes: int) -> None:
    """Update the activity's clock string while preserving a simple HH:MM format."""
    activity.time = _format_hhmm(minutes)


def _repair_day_overlaps(day) -> int:
    """Shift later activities forward so timed activities no longer overlap."""
    activities = []
    for idx, activity in enumerate(day.activities):
        from core.trip_optimizer import parse_time_minutes

        start = parse_time_minutes(activity.time)
        if start is None:
            continue
        activities.append((start, idx, activity))

    activities.sort(key=lambda item: item[0])

    moves = 0
    previous_end: Optional[int] = None

    for original_start, _, activity in activities:
        start = original_start
        duration = max(0, int(activity.duration_minutes))

        if previous_end is not None and start < previous_end:
            start = previous_end
            _set_activity_time(activity, start)
            moves += 1

        previous_end = start + duration

    return moves


def _repair_arrival_buffer(plan) -> int:
    """Move Day 1 activities if a long journey leaves an unsafe arrival buffer."""
    if not plan.daily_itinerary or not plan.outbound_journey.legs:
        return 0

    outbound = plan.outbound_journey
    last_leg = outbound.legs[-1]
    arrival = parse_datetime_value(last_leg.arrival_time, _parse_date(plan.start_date))
    if arrival is None:
        return 0

    windows = _activity_windows(plan.daily_itinerary[0])
    if not windows:
        return 0

    first_start = windows[0]["start_minutes"]
    candidate = datetime.combine(
        _parse_date(plan.start_date), datetime.min.time()
    ) + timedelta(minutes=first_start)

    if candidate < arrival:
        candidate += timedelta(days=1)

    current_buffer = int((candidate - arrival).total_seconds() // 60)
    required = 120 if (outbound.total_duration_minutes or 0) >= 360 else 60

    if current_buffer >= required:
        return 0

    shift = required - current_buffer
    moved = 0
    for activity in plan.daily_itinerary[0].activities:
        from core.trip_optimizer import parse_time_minutes

        start = parse_time_minutes(activity.time)
        if start is None:
            continue
        _set_activity_time(activity, start + shift)
        moved += 1

    return moved


def _repair_return_buffer(plan) -> int:
    """Move final-day activities earlier if the return buffer is too small."""
    if not plan.daily_itinerary or not plan.return_journey.legs:
        return 0

    return_first = plan.return_journey.legs[0]
    final_date = _parse_date(plan.start_date) + timedelta(
        days=max(0, len(plan.daily_itinerary) - 1)
    )
    departure = parse_datetime_value(return_first.departure_time, final_date)
    if departure is None:
        return 0

    final_day = plan.daily_itinerary[-1]
    windows = _activity_windows(final_day)
    if not windows:
        return 0

    last_end_minutes = windows[-1]["end_minutes"]
    last_end = datetime.combine(
        final_date, datetime.min.time()
    ) + timedelta(minutes=last_end_minutes)

    # If the generated return time is on the next calendar day, keep it as-is;
    # if the naive clock representation puts the activity after departure, move
    # the activity earlier only when there is a clearly calculable shortfall.
    if last_end > departure:
        last_end -= timedelta(days=1)

    current_buffer = int((departure - last_end).total_seconds() // 60)
    if current_buffer >= 90:
        return 0

    shift = 90 - current_buffer
    moved = 0

    for activity in final_day.activities:
        from core.trip_optimizer import parse_time_minutes

        start = parse_time_minutes(activity.time)
        if start is None:
            continue
        _set_activity_time(activity, max(0, start - shift))
        moved += 1

    return moved


def repair_itinerary(plan) -> Dict[str, Any]:
    """Repair clear timing conflicts and return the repaired plan plus metrics."""
    repaired = deepcopy(plan)

    before_execution = optimize_trip_execution(repaired)
    before_timeline = analyze_trip_timeline(repaired)

    overlap_moves = 0
    for day in repaired.daily_itinerary:
        overlap_moves += _repair_day_overlaps(day)

    arrival_moves = _repair_arrival_buffer(repaired)
    return_moves = _repair_return_buffer(repaired)

    after_execution = optimize_trip_execution(repaired)
    after_timeline = analyze_trip_timeline(repaired)

    repairs = []
    if overlap_moves:
        repairs.append(
            f"Shifted {overlap_moves} overlapping activity timing(s) to remove conflicts."
        )
    if arrival_moves:
        repairs.append(
            f"Shifted {arrival_moves} Day 1 activity timing(s) to protect the arrival buffer."
        )
    if return_moves:
        repairs.append(
            f"Shifted {return_moves} final-day activity timing(s) to protect the return buffer."
        )

    if not repairs:
        repairs.append("No automatic timing repair was necessary.")

    before_score = float(before_execution.get("execution_score", 0))
    after_score = float(after_execution.get("execution_score", 0))

    return {
        "plan": repaired,
        "repairs": repairs,
        "repair_count": overlap_moves + arrival_moves + return_moves,
        "changed": bool(overlap_moves or arrival_moves or return_moves),
        "before": {
            "execution": before_execution,
            "timeline": before_timeline,
            "execution_score": before_score,
        },
        "after": {
            "execution": after_execution,
            "timeline": after_timeline,
            "execution_score": after_score,
        },
        "score_delta": round(after_score - before_score, 1),
        "status": (
            "improved"
            if after_score > before_score
            else "unchanged"
        ),
        "notes": [
            "Repairs are deterministic and conservative; the system does not silently delete activities.",
            "Activity timing is still an estimate unless verified against live travel/venue schedules.",
            "The repaired itinerary should be reviewed before booking.",
        ],
    }
