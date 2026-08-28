from ai_client import AIClient
from planner import evaluate_plan, validate_inputs


if __name__ == "__main__":
    raw = {
        "origin": "Hyderabad",
        "destination": "Goa",
        "start_date": "2026-09-10",
        "duration_days": 3,
        "travelers": 2,
        "budget_level": "moderate",
        "budget_amount": 20000,
        "interests": "beaches,food,culture",
        "transport": "bus/train",
        "stay_type": "hostel",
        "travel_style": "balanced",
        "food_preference": "no preference",
        "activity_pace": "balanced",
    }
    ok, message, params = validate_inputs(raw)
    if not ok:
        raise SystemExit(message)
    result = AIClient().generate_structured_itinerary(params)
    plan = result["itinerary"]
    evaluation = evaluate_plan(plan, params)
    print("End-to-end backend test successful.")
    print(f"Route: {plan.origin} -> {plan.destination} -> {plan.origin}")
    print(f"Days: {plan.duration_days}")
    print(f"Outbound estimate: {plan.outbound_journey.total_duration_minutes} min / {plan.outbound_journey.total_estimated_cost_per_person:.0f} per person")
    print(f"Return estimate: {plan.return_journey.total_duration_minutes} min / {plan.return_journey.total_estimated_cost_per_person:.0f} per person")
    print(f"Total trip estimate: {evaluation['budget']['total_cost']:.0f} {plan.currency}")
    print(f"Trip quality: {evaluation['score']['overall_score']}/100")
    print(f"Validation: {result['validation']}")
