"""Deterministic itinerary quality scoring for end-to-end trips."""

from __future__ import annotations

from typing import Any, Dict, Iterable, Set
from core.budget_engine import calculate_budget
from core.schemas import TripPlan


def score_itinerary(
    plan: TripPlan,
    *,
    requested_days: int,
    requested_interests: Iterable[str] | None = None,
    budget_amount: float | None = None,
) -> Dict[str, Any]:
    budget = calculate_budget(plan, budget_amount=budget_amount)
    preference = _preference_score(plan, requested_interests or [])
    budget_score = _budget_score(budget)
    duration = _duration_score(plan, requested_days)
    completeness = _completeness_score(plan)
    balance = _day_balance_score(plan)
    travel_efficiency = _travel_efficiency_score(plan)
    route_coverage = _route_coverage_score(plan)

    overall = round(
        duration * 0.10
        + completeness * 0.18
        + preference * 0.20
        + budget_score * 0.20
        + balance * 0.12
        + travel_efficiency * 0.10
        + route_coverage * 0.10,
        1,
    )

    return {
        "overall_score": overall,
        "overall_grade": _grade(overall),
        "preference_match_percent": round(preference, 1),
        "budget_adherence_percent": round(budget_score, 1),
        "duration_compliance_percent": round(duration, 1),
        "completeness_percent": round(completeness, 1),
        "day_balance_percent": round(balance, 1),
        "travel_efficiency_percent": round(travel_efficiency, 1),
        "route_coverage_percent": round(route_coverage, 1),
        "budget": budget,
        "explanations": _explanations(overall, preference, budget_score, completeness, travel_efficiency, route_coverage, budget),
    }


def _duration_score(plan: TripPlan, requested_days: int) -> float:
    if requested_days <= 0:
        return 0.0
    ratio = 1 - abs(len(plan.daily_itinerary) - requested_days) / requested_days
    return max(0.0, min(1.0, ratio)) * 100


def _completeness_score(plan: TripPlan) -> float:
    checks = [
        bool(plan.origin),
        bool(plan.destination),
        bool(plan.outbound_journey.legs),
        bool(plan.return_journey.legs),
        bool(plan.accommodation.area),
        bool(plan.accommodation.stay_type),
        bool(plan.daily_itinerary),
        bool(plan.highlights),
        bool(plan.safety_tips),
        bool(plan.packing_tips),
    ]
    for day in plan.daily_itinerary:
        checks.extend([
            bool(day.activities),
            bool(day.meals),
            bool(day.transport),
            bool(day.tips),
        ])
    return round(sum(checks) / len(checks) * 100 if checks else 0.0, 1)


def _preference_score(plan: TripPlan, requested_interests: Iterable[str]) -> float:
    requested: Set[str] = {str(x).strip().lower() for x in requested_interests if str(x).strip()}
    if not requested:
        return 100.0
    tokens = []
    for day in plan.daily_itinerary:
        for activity in day.activities:
            tokens.append(f"{activity.category} {activity.name} {activity.description}".lower())
    haystack = " ".join(tokens)
    matched = sum(1 for interest in requested if interest in haystack)
    return matched / len(requested) * 100


def _budget_score(budget: Dict[str, Any]) -> float:
    utilization = budget.get("budget_utilization_percent")
    if utilization is None:
        return 75.0
    if utilization <= 90:
        return 100.0
    if utilization <= 100:
        return 100.0 - (utilization - 90.0)
    return max(0.0, 90.0 - (utilization - 100.0) * 2.0)


def _day_balance_score(plan: TripPlan) -> float:
    counts = [len(day.activities) for day in plan.daily_itinerary]
    if not counts:
        return 0.0
    spread = max(counts) - min(counts)
    return round(max(0.0, 100.0 - spread * 10.0), 1)


def _travel_efficiency_score(plan: TripPlan) -> float:
    local_minutes = sum(
        max(0, segment.duration_minutes)
        for day in plan.daily_itinerary
        for segment in day.transport
    )
    activity_minutes = sum(
        max(0, activity.duration_minutes)
        for day in plan.daily_itinerary
        for activity in day.activities
    )
    total = local_minutes + activity_minutes
    if total <= 0:
        return 70.0
    ratio = activity_minutes / total
    return round(max(0.0, min(100.0, ratio * 100.0)), 1)


def _route_coverage_score(plan: TripPlan) -> float:
    start_ok = plan.outbound_journey.legs[0].from_location.strip().lower() == plan.origin.strip().lower()
    destination_ok = plan.outbound_journey.legs[-1].to_location.strip().lower() == plan.destination.strip().lower()
    return 100.0 if start_ok and destination_ok else 50.0 if (start_ok or destination_ok) else 0.0


def _grade(score: float) -> str:
    if score >= 90: return "Excellent"
    if score >= 80: return "Very Good"
    if score >= 70: return "Good"
    if score >= 60: return "Needs Improvement"
    return "Poor"


def _explanations(overall, preference, budget_score, completeness, travel_efficiency, route_coverage, budget):
    notes = []
    if preference >= 90:
        notes.append("Strong alignment with requested interests.")
    elif preference < 70:
        notes.append("Some requested interests have limited coverage.")
    if budget.get("budget_status") == "over_budget":
        notes.append("Estimated trip cost exceeds the selected budget reference.")
    elif budget.get("budget_status") == "near_budget":
        notes.append("Estimated cost is close to the budget limit.")
    else:
        notes.append("Estimated cost has reasonable budget headroom.")
    if travel_efficiency < 70:
        notes.append("A larger share of daytime is spent moving between locations.")
    if route_coverage < 100:
        notes.append("Origin-to-destination route coverage needs review.")
    if completeness < 80:
        notes.append("Some practical travel details are missing.")
    notes.append(f"Overall quality score: {overall}/100.")
    return notes
