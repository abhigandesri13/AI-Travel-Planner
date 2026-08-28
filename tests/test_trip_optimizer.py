from core.schemas import TripPlan
from core.trip_optimizer import optimize_trip_execution

plan = TripPlan.model_validate({
    "origin": "Hyderabad",
    "destination": "Goa",
    "start_date": "2026-09-10",
    "duration_days": 2,
    "travelers": 2,
    "currency": "INR",
    "travel_style": "balanced",
    "summary": "Test plan",
    "highlights": ["Beaches"],
    "outbound_journey": {
        "route_name": "Hyderabad to Goa",
        "legs": [{"from_location":"Hyderabad","to_location":"Goa","mode":"train","departure_time":"20:00","arrival_time":"09:00","duration_minutes":780,"estimated_cost_per_person":900,"notes":"Estimated."}],
        "total_duration_minutes":780,
        "total_estimated_cost_per_person":900,
    },
    "accommodation": {"stay_type":"hostel","area":"North Goa","nights":2,"nightly_estimated_cost":700,"total_estimated_cost":1400},
    "daily_itinerary": [
        {"day_number":1,"title":"Arrival","focus":"Check in and relax","activities":[{"time":"11:30","name":"Check-in","category":"stay","description":"Check-in and rest","estimated_cost":0,"duration_minutes":60}],"meals":[{"meal_type":"breakfast","suggestion":"Light breakfast","estimated_cost":100},{"meal_type":"lunch","suggestion":"Local meal","estimated_cost":180},{"meal_type":"dinner","suggestion":"Dinner","estimated_cost":220}],"transport":[],"daily_estimated_cost":500},
        {"day_number":2,"title":"Beaches","focus":"Beach day","activities":[{"time":"09:00","name":"Beach","category":"nature","description":"Relax","estimated_cost":0,"duration_minutes":180},{"time":"15:00","name":"Fort","category":"culture","description":"Explore fort","estimated_cost":50,"duration_minutes":120}],"meals":[{"meal_type":"breakfast","suggestion":"Breakfast","estimated_cost":100},{"meal_type":"lunch","suggestion":"Lunch","estimated_cost":180},{"meal_type":"dinner","suggestion":"Dinner","estimated_cost":220}],"transport":[{"from_location":"Beach","to_location":"Fort","mode":"cab","estimated_cost":150,"duration_minutes":30}],"daily_estimated_cost":700},
    ],
    "return_journey": {
        "route_name":"Goa to Hyderabad",
        "legs":[{"from_location":"Goa","to_location":"Hyderabad","mode":"train","departure_time":"19:00","arrival_time":"08:00","duration_minutes":780,"estimated_cost_per_person":900,"notes":"Estimated."}],
        "total_duration_minutes":780,
        "total_estimated_cost_per_person":900,
    },
})

result = optimize_trip_execution(plan)
assert result["route_coverage_ok"] is True
assert result["total_local_travel_minutes"] == 30
assert result["meal_counts"]["breakfast"] == 2
assert result["return_buffer_minutes"] is not None
print("Trip optimizer offline test successful.")
print("Execution status:", result["overall_status"])
print("Warnings:", result["warnings"])
