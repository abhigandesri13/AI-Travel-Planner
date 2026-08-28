"""One controlled online smoke test for the multi-provider AI gateway."""

from planner import validate_inputs
from ai_client import AIClient


params_raw = {
    "origin": "Hyderabad",
    "destination": "Goa",
    "start_date": "2026-09-10",
    "duration_days": 3,
    "travelers": 2,
    "budget_level": "moderate",
    "budget_amount": 20000,
    "interests": "beaches, food, culture",
    "transport": "bus/train",
    "stay_type": "hostel",
    "travel_style": "balanced",
    "food_preference": "no preference",
    "activity_pace": "balanced",
}

ok, msg, params = validate_inputs(params_raw)
if not ok:
    raise RuntimeError(msg)

result = AIClient().generate_structured_itinerary(params)
plan = result["itinerary"]

print("AI Gateway test successful.")
print(f"Provider used: {result['provider']}")
print(f"Model used: {result['model']}")
print(f"Route: {plan.origin} -> {plan.destination} -> {plan.origin}")
print(f"Days: {plan.duration_days}")
print(f"Validation: {result['validation']}")
