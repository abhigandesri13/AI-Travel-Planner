"""Business-level validation for end-to-end travel plans."""

from typing import Any, Dict
from core.schemas import TripPlan


def validate_trip_plan(plan: TripPlan, requested_days: int, origin: str, destination: str) -> Dict[str, Any]:
    issues = []

    if plan.origin.strip().lower() != origin.strip().lower():
        issues.append("Generated origin does not match the requested starting point.")
    if plan.destination.strip().lower() != destination.strip().lower():
        issues.append("Generated destination does not match the requested destination.")
    if plan.duration_days != requested_days:
        issues.append(f"Requested {requested_days} days but model returned {plan.duration_days} days.")
    if len(plan.daily_itinerary) != requested_days:
        issues.append(f"Requested {requested_days} itinerary days but received {len(plan.daily_itinerary)}.")

    if not plan.outbound_journey.legs:
        issues.append("Outbound journey must contain at least one leg.")
    if not plan.return_journey.legs:
        issues.append("Return journey must contain at least one leg.")

    if not plan.outbound_journey.legs[0].from_location.strip():
        issues.append("Outbound journey is missing a starting location.")
    if not plan.return_journey.legs[-1].to_location.strip():
        issues.append("Return journey is missing a final destination.")

    for label, journey in (("outbound", plan.outbound_journey), ("return", plan.return_journey)):
        calculated_duration = sum(max(0, leg.duration_minutes) for leg in journey.legs)
        if journey.total_duration_minutes < calculated_duration:
            issues.append(f"{label.title()} journey total duration is lower than its leg durations.")
        calculated_cost = sum(max(0, leg.estimated_cost_per_person) for leg in journey.legs)
        if journey.total_estimated_cost_per_person < calculated_cost:
            issues.append(f"{label.title()} journey total cost is lower than its leg costs.")

    if plan.accommodation.nights < 0:
        issues.append("Accommodation nights cannot be negative.")
    if plan.estimated_trip_cost < 0:
        issues.append("Estimated trip cost cannot be negative.")

    return {"valid": not issues, "issues": issues}
