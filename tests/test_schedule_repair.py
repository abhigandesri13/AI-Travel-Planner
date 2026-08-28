from core.schemas import (
    Activity,
    AccommodationPlan,
    DayPlan,
    JourneyPlan,
    Meal,
    TravelLeg,
    TripPlan,
)
from core.schedule_repair import repair_itinerary
from core.timeline_engine import analyze_day_timeline
from core.trip_optimizer import parse_time_minutes


plan = TripPlan(
    origin="Hyderabad",
    destination="Goa",
    start_date="2026-09-10",
    duration_days=2,
    travelers=2,
    currency="INR",
    travel_style="balanced",
    summary="Repair test",
    highlights=["Beach", "Culture"],
    outbound_journey=JourneyPlan(
        route_name="Hyderabad → Goa",
        legs=[
            TravelLeg(
                from_location="Hyderabad",
                to_location="Goa",
                mode="train",
                departure_time="06:00",
                arrival_time="10:00",
                duration_minutes=240,
                estimated_cost_per_person=1000,
            )
        ],
        total_duration_minutes=240,
        total_estimated_cost_per_person=1000,
    ),
    accommodation=AccommodationPlan(
        stay_type="hostel",
        area="Goa",
        nights=1,
        nightly_estimated_cost=800,
        total_estimated_cost=800,
    ),
    daily_itinerary=[
        DayPlan(
            day_number=1,
            title="Arrival and sights",
            focus="Test",
            activities=[
                Activity(
                    time="10:30",
                    name="Check in",
                    category="logistics",
                    description="Check in",
                    estimated_cost=0,
                    duration_minutes=60,
                ),
                Activity(
                    time="11:00",
                    name="Beach",
                    category="leisure",
                    description="Beach",
                    estimated_cost=0,
                    duration_minutes=120,
                ),
            ],
            meals=[
                Meal(
                    meal_type="lunch",
                    suggestion="Lunch",
                    estimated_cost=200,
                )
            ],
            transport=[],
            daily_estimated_cost=200,
        ),
        DayPlan(
            day_number=2,
            title="Final day",
            focus="Test",
            activities=[
                Activity(
                    time="12:00",
                    name="Market",
                    category="shopping",
                    description="Market",
                    estimated_cost=100,
                    duration_minutes=120,
                )
            ],
            meals=[],
            transport=[],
            daily_estimated_cost=100,
        ),
    ],
    return_journey=JourneyPlan(
        route_name="Goa → Hyderabad",
        legs=[
            TravelLeg(
                from_location="Goa",
                to_location="Hyderabad",
                mode="train",
                departure_time="15:00",
                arrival_time="23:00",
                duration_minutes=480,
                estimated_cost_per_person=1000,
            )
        ],
        total_duration_minutes=480,
        total_estimated_cost_per_person=1000,
    ),
    estimated_transport_cost=2000,
    estimated_food_cost=200,
    estimated_activity_cost=100,
    estimated_trip_cost=3500,
    safety_tips=[],
    packing_tips=[],
    planning_notes=[],
)

before_day = analyze_day_timeline(plan.daily_itinerary[0])
assert len(before_day["overlaps"]) == 1

result = repair_itinerary(plan)

after_plan = result["plan"]
after_day = analyze_day_timeline(after_plan.daily_itinerary[0])

assert result["changed"] is True
assert result["repair_count"] >= 1
assert len(after_day["overlaps"]) == 0

first_day_start = min(
    parse_time_minutes(a.time)
    for a in after_plan.daily_itinerary[0].activities
    if parse_time_minutes(a.time) is not None
)
assert first_day_start >= 11 * 60

print("Step 6B.4.2 automatic repair test successful.")
print("Repair count:", result["repair_count"])
print("Score before:", result["before"]["execution_score"])
print("Score after:", result["after"]["execution_score"])
print("Score delta:", result["score_delta"])
print("Overlap count after repair:", len(after_day["overlaps"]))
print("Repairs:", result["repairs"])
