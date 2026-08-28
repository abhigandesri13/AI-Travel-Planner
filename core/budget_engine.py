"""Deterministic trip budget calculations for the end-to-end planner."""

from __future__ import annotations

from typing import Any, Dict, Optional
from core.schemas import TripPlan


DEFAULT_BUDGET_RANGES = {
    "tight": (1000.0, 2500.0),
    "moderate": (2500.0, 5000.0),
    "flexible": (5000.0, 10000.0),
    "comfortable": (5000.0, 10000.0),
}


def calculate_budget(plan: TripPlan, budget_amount: Optional[float] = None) -> Dict[str, Any]:
    travelers = max(1, plan.travelers)

    outbound_per_person = max(0.0, plan.outbound_journey.total_estimated_cost_per_person)
    return_per_person = max(0.0, plan.return_journey.total_estimated_cost_per_person)
    local_per_person = sum(
        max(0.0, segment.estimated_cost)
        for day in plan.daily_itinerary
        for segment in day.transport
    )
    food_per_person = sum(
        max(0.0, meal.estimated_cost)
        for day in plan.daily_itinerary
        for meal in day.meals
    )
    activity_per_person = sum(
        max(0.0, activity.estimated_cost)
        for day in plan.daily_itinerary
        for activity in day.activities
    )

    accommodation_cost = max(0.0, plan.accommodation.total_estimated_cost)
    outbound_cost = outbound_per_person * travelers
    return_cost = return_per_person * travelers
    local_transport_cost = local_per_person * travelers
    food_cost = food_per_person * travelers
    activity_cost = activity_per_person * travelers

    transport_cost = outbound_cost + return_cost + local_transport_cost
    subtotal = transport_cost + accommodation_cost + food_cost + activity_cost
    buffer_cost = round(subtotal * 0.05, 2)
    total_cost = round(subtotal + buffer_cost, 2)

    budget_reference = _resolve_budget_reference(plan, budget_amount)
    utilization = None
    remaining = None
    status = "unknown"
    if budget_reference:
        utilization = round(total_cost / budget_reference * 100, 2)
        remaining = round(budget_reference - total_cost, 2)
        if utilization <= 90:
            status = "comfortable"
        elif utilization <= 100:
            status = "near_budget"
        else:
            status = "over_budget"

    total_travel_minutes = (
        plan.outbound_journey.total_duration_minutes
        + plan.return_journey.total_duration_minutes
        + sum(
            max(0, segment.duration_minutes)
            for day in plan.daily_itinerary
            for segment in day.transport
        )
    )

    return {
        "currency": plan.currency,
        "travelers": travelers,
        "outbound_cost": round(outbound_cost, 2),
        "return_cost": round(return_cost, 2),
        "local_transport_cost": round(local_transport_cost, 2),
        "transport_cost": round(transport_cost, 2),
        "accommodation_cost": round(accommodation_cost, 2),
        "food_cost": round(food_cost, 2),
        "activity_cost": round(activity_cost, 2),
        "buffer_cost": buffer_cost,
        "total_cost": total_cost,
        "per_person_cost": round(total_cost / travelers, 2),
        "daily_average_cost": round(total_cost / max(1, plan.duration_days), 2),
        "total_travel_minutes": total_travel_minutes,
        "budget_reference": budget_reference,
        "budget_utilization_percent": utilization,
        "budget_remaining": remaining,
        "budget_status": status,
    }


def _resolve_budget_reference(plan: TripPlan, budget_amount: Optional[float]) -> Optional[float]:
    if budget_amount is not None:
        try:
            value = float(budget_amount)
            return value if value > 0 else None
        except (TypeError, ValueError):
            return None

    style = (getattr(plan, "travel_style", "") or "").lower()
    if style in DEFAULT_BUDGET_RANGES:
        low, high = DEFAULT_BUDGET_RANGES[style]
        midpoint = (low + high) / 2
        return round(midpoint * plan.duration_days * plan.travelers, 2)
    return None
