import traceback

from ai_client import AIClient
from config import Config
from planner import build_prompt


params = {
    "origin": "Hyderabad",
    "destination": "Goa",
    "start_date": "2026-09-10",
    "duration_days": 3,
    "travelers": 2,
    "budget_level": "moderate",
    "budget_amount": 20000,
    "currency": "INR",
    "interests": ["beaches", "food", "culture"],
    "transport": "bus/train",
    "stay_type": "hostel",
    "travel_style": "balanced",
    "food_preference": "vegetarian",
    "activity_pace": "balanced",
}

print("Groq configured:", bool(Config.GROQ_API_KEY))
print("Groq model:", Config.GROQ_MODEL)

try:
    client = AIClient()
    prompt = build_prompt(params)
    plan, model = client._generate_groq(prompt)

    print("GROQ STRUCTURED OUTPUT SUCCESS")
    print("Model:", model)
    print("Route:", plan.origin, "->", plan.destination)
    print("Days:", plan.duration_days)
    print("Outbound:", plan.outbound_journey.route_name)
    print("Return:", plan.return_journey.route_name)
    print("Daily plans:", len(plan.daily_itinerary))

except Exception as exc:
    print("GROQ STRUCTURED OUTPUT FAILED")
    print("Type:", type(exc).__name__)
    print("Error:", exc)
    traceback.print_exc()
