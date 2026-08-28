from typing import Any, Dict, Optional
from config import Config
from core.budget_engine import calculate_budget
from core.scoring_engine import score_itinerary
from core.trip_optimizer import optimize_trip_execution


def validate_inputs(data: Dict[str, Any]):
    origin = (data.get("origin") or "").strip()
    destination = (data.get("destination") or "").strip()
    start_date = (data.get("start_date") or "").strip()
    try:
        duration_days = int(data.get("duration_days") or 0)
    except (TypeError, ValueError):
        duration_days = 0
    try:
        travelers = int(data.get("travelers") or 1)
    except (TypeError, ValueError):
        travelers = 1

    budget_level = (data.get("budget_level") or "tight").strip().lower()
    interests = [i.strip().lower() for i in (data.get("interests") or "").split(",") if i.strip()]
    transport = (data.get("transport") or "bus/train").strip().lower()
    stay_type = (data.get("stay_type") or "hostel").strip().lower()
    travel_style = (data.get("travel_style") or "balanced").strip().lower()
    food_preference = (data.get("food_preference") or "no preference").strip().lower()
    activity_pace = (data.get("activity_pace") or "balanced").strip().lower()
    currency = Config.DEFAULT_CURRENCY

    budget_amount: Optional[float] = None
    raw_budget = data.get("budget_amount")
    if raw_budget not in (None, ""):
        try:
            budget_amount = float(raw_budget)
        except (TypeError, ValueError):
            return False, "Budget amount must be a valid number.", None
        if budget_amount <= 0:
            return False, "Budget amount must be greater than zero.", None

    if not origin:
        return False, "Starting point is required.", None
    if not destination:
        return False, "Destination is required.", None
    if origin.lower() == destination.lower():
        return False, "Starting point and destination should be different.", None
    if duration_days < Config.MIN_DAYS or duration_days > Config.MAX_DAYS:
        return False, f"Duration must be between {Config.MIN_DAYS} and {Config.MAX_DAYS} days.", None
    if travelers < 1 or travelers > 20:
        return False, "Travelers must be between 1 and 20.", None

    return True, "", {
        "origin": origin,
        "destination": destination,
        "start_date": start_date,
        "duration_days": duration_days,
        "travelers": travelers,
        "budget_level": budget_level,
        "budget_amount": budget_amount,
        "interests": interests,
        "transport": transport,
        "stay_type": stay_type,
        "travel_style": travel_style,
        "food_preference": food_preference,
        "activity_pace": activity_pace,
        "currency": currency,
    }


def build_prompt(params: Dict[str, Any]) -> str:
    interests = ", ".join(params["interests"]) if params["interests"] else "general sightseeing"
    budget_line = f"Maximum total budget: {params['budget_amount']} {params['currency']}" if params.get("budget_amount") else "No fixed amount; stay within the selected budget level."
    return f"""
You are an end-to-end travel planning engine. Create a practical, student-friendly trip plan from the starting point to the destination and back.

Route:
- Starting point: {params['origin']}
- Destination: {params['destination']}
- Start date: {params['start_date'] or 'an upcoming date'}
- Trip duration at destination: {params['duration_days']} days
- Travelers: {params['travelers']}
- Budget level: {params['budget_level']}
- {budget_line}
- Travel style: {params['travel_style']}
- Interests: {interests}
- Preferred transport: {params['transport']}
- Preferred stay: {params['stay_type']}
- Food preference: {params['food_preference']}
- Activity pace: {params['activity_pace']}
- Currency: {params['currency']}

Planning rules:
1. Plan the complete journey: starting point -> destination -> starting point.
2. Plan an outbound journey with realistic estimated departure/arrival times and at least one transfer buffer before Day 1 activities.
3. Plan accommodation for the destination stay with area, nights, check-in/out, and estimated total cost for the whole group.
4. Produce exactly one day plan per requested destination day.
5. For every day, build an executable schedule: time-ordered activities, realistic activity durations, meals, local transport between places, costs per traveler, and practical tips.
6. Keep activities geographically sensible and allow realistic movement time between them. Avoid excessive backtracking.
7. Include rest/check-in time on arrival days when the journey is long. Do not schedule sightseeing immediately after a long journey without a reasonable buffer.
8. Include breakfast, lunch, and dinner planning for each day when practical, respecting the food preference.
9. On the final destination day, avoid packing activities too close to the return departure. Leave at least 90 minutes of practical transfer/check-out buffer where times are specified.
10. Plan the return journey: destination -> starting point, including estimated departure/arrival and total duration/cost.
11. Calculate costs consistently: journey costs per traveler, local transport/activity/food costs per traveler, accommodation as a group total unless clearly shared.
12. Include total travel time across outbound + local + return movement.
13. Include safety, packing, and booking verification notes.
14. All prices and travel times are ESTIMATES, not live schedules. Do not invent exact train/bus numbers or claim live availability.
15. Return ONLY data matching the provided schema.
"""


def evaluate_plan(plan, params: Dict[str, Any]) -> Dict[str, Any]:
    budget = calculate_budget(plan, budget_amount=params.get("budget_amount"))
    score = score_itinerary(
        plan,
        requested_days=params["duration_days"],
        requested_interests=params.get("interests", []),
        budget_amount=params.get("budget_amount"),
    )
    execution = optimize_trip_execution(plan)
    return {"budget": budget, "score": score, "execution": execution}
