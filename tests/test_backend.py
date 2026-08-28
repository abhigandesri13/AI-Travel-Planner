"""Step 4 structured-backend smoke test.

Run with:
    python test_backend.py
"""

from ai_client import AIClient
from planner import validate_inputs


if __name__ == "__main__":
    ok, msg, params = validate_inputs(
        {
            "origin": "Hyderabad",
            "destination": "Goa",
            "start_date": "2026-09-10",
            "duration_days": 3,
            "travelers": 2,
            "budget_level": "tight",
            "interests": "beaches, food, culture",
            "transport": "bus/train",
            "stay_type": "hostel",
            "travel_style": "balanced",
        }
    )
    if not ok:
        raise SystemExit(msg)

    result = AIClient().generate_structured_itinerary(params)
    plan = result["itinerary"]
    print("Structured itinerary generation successful.")
    print(f"Destination: {plan.destination}")
    print(f"Days: {len(plan.daily_itinerary)}")
    print(f"Estimated trip cost: {plan.currency} {plan.estimated_trip_cost:.0f}")
    print(f"Validation: {result['validation']}")
