"""End-to-end evaluation smoke test for the Step 5 travel planner backend."""

from ai_client import AIClient
from planner import evaluate_plan, validate_inputs


def main() -> None:
    raw = {
        "origin": "Hyderabad",
        "destination": "Goa",
        "start_date": "2026-09-10",
        "duration_days": 3,
        "travelers": 2,
        "budget_level": "moderate",
        "budget_amount": 15000,
        "interests": "beaches,food,culture",
        "transport": "bus/train",
        "stay_type": "hostel",
        "travel_style": "balanced",
    }

    ok, message, params = validate_inputs(raw)
    if not ok:
        raise RuntimeError(message)

    result = AIClient().generate_structured_itinerary(params)
    plan = result["itinerary"]
    evaluation = evaluate_plan(plan, params)

    print("Step 5 evaluation successful.")
    print(f"Destination: {plan.destination}")
    print(f"Days: {plan.duration_days}")
    print(f"Budget total (deterministic): {evaluation['budget']['total_cost']} {plan.currency}")
    print(f"Budget status: {evaluation['budget']['budget_status']}")
    print(f"Overall quality score: {evaluation['score']['overall_score']}/100")
    print(f"Preference match: {evaluation['score']['preference_match_percent']}%")
    print(f"Budget adherence: {evaluation['score']['budget_adherence_percent']}%")
    print(f"Completeness: {evaluation['score']['completeness_percent']}%")
    print(f"Day balance: {evaluation['score']['day_balance_percent']}%")
    print("Explanations:")
    for item in evaluation["score"]["explanations"]:
        print(f"- {item}")


if __name__ == "__main__":
    main()
