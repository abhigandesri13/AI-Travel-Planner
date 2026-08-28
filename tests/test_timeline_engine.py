from core.schemas import (
    AccommodationPlan,
    Activity,
    DayPlan,
    JourneyPlan,
    Meal,
    TravelLeg,
    TripPlan,
)
from core.timeline_engine import analyze_day_timeline, analyze_trip_timeline


day = DayPlan(
    day_number=1,
    title="Arrival & check-in",
    focus="Settle in after travel",
    activities=[
        Activity(
            time="19:00",
            name="Hostel check-in",
            category="logistics",
            description="Check in and settle.",
            estimated_cost=0,
            duration_minutes=30,
        ),
        Activity(
            time="20:00",
            name="Dinner",
            category="food",
            description="Nearby dinner.",
            estimated_cost=200,
            duration_minutes=60,
        ),
    ],
    meals=[
        Meal(
            meal_type="dinner",
            suggestion="Vegetarian dinner",
            estimated_cost=200,
        )
    ],
)

plan = TripPlan(
    origin="Hyderabad",
    destination="Goa",
    start_date="2026-09-10",
    duration_days=1,
    travelers=2,
    currency="INR",
    travel_style="balanced",
    summary="Test",
    highlights=["Beach"],
    outbound_journey=JourneyPlan(
        route_name="Hyderabad → Goa",
        legs=[
            TravelLeg(
                from_location="Hyderabad",
                to_location="Goa",
                mode="train",
                departure_time="06:00",
                arrival_time="17:00",
                duration_minutes=660,
                estimated_cost_per_person=1000,
            )
        ],
        total_duration_minutes=660,
        total_estimated_cost_per_person=1000,
    ),
    accommodation=AccommodationPlan(
        stay_type="hostel",
        area="Calangute",
        nights=1,
        nightly_estimated_cost=800,
        total_estimated_cost=800,
    ),
    daily_itinerary=[
        day
    ],
    return_journey=JourneyPlan(
        route_name="Goa → Hyderabad",
        legs=[
            TravelLeg(
                from_location="Goa",
                to_location="Hyderabad",
                mode="train",
                departure_time="23:30",
                arrival_time="10:30",
                duration_minutes=660,
                estimated_cost_per_person=1000,
            )
        ],
        total_duration_minutes=660,
        total_estimated_cost_per_person=1000,
    ),
    estimated_transport_cost=2000,
    estimated_food_cost=200,
    estimated_activity_cost=0,
    estimated_trip_cost=3000,
    safety_tips=[],
    packing_tips=[],
    planning_notes=[],
)

day_result = analyze_day_timeline(day)
trip_result = analyze_trip_timeline(plan)

assert day_result["continuity_status"] == "continuous"
assert len(day_result["timeline"]) >= 3
assert trip_result["conflict_count"] == 0
assert trip_result["timeline_status"] == "ready"
assert trip_result["arrival_to_first_activity_minutes"] == 120
assert trip_result["last_activity_to_return_minutes"] == 150

print("Timeline engine offline test successful.")
print("Arrival buffer:", trip_result["arrival_to_first_activity_text"])
print("Return buffer:", trip_result["last_activity_to_return_text"])
print("Conflicts:", trip_result["conflict_count"])
print("Status:", trip_result["timeline_status"])
