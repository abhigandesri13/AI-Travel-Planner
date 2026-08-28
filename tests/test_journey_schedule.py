from core.trip_optimizer import optimize_trip_execution
from core.schemas import (
    AccommodationPlan,
    Activity,
    DayPlan,
    JourneyPlan,
    Meal,
    TravelLeg,
    TransportSegment,
    TripPlan,
)


plan = TripPlan(
    origin="Hyderabad",
    destination="Goa",
    start_date="2026-09-10",
    duration_days=3,
    travelers=2,
    currency="INR",
    travel_style="balanced",
    summary="Test itinerary",
    highlights=["Beach", "Culture"],
    outbound_journey=JourneyPlan(
        route_name="Hyderabad to Goa",
        legs=[
            TravelLeg(
                from_location="Hyderabad",
                to_location="Goa",
                mode="train",
                departure_time="06:00",
                arrival_time="18:00",
                duration_minutes=720,
                estimated_cost_per_person=1000,
                notes="Estimated.",
            )
        ],
        total_duration_minutes=720,
        total_estimated_cost_per_person=1000,
        notes="Estimated.",
    ),
    accommodation=AccommodationPlan(
        stay_type="hostel",
        area="Calangute",
        nights=3,
        nightly_estimated_cost=800,
        total_estimated_cost=2400,
    ),
    daily_itinerary=[
        DayPlan(
            day_number=1,
            title="Arrival",
            focus="Check in and relax",
            activities=[
                Activity(
                    time="20:00",
                    name="Hostel check-in",
                    category="logistics",
                    description="Check in after arrival.",
                    estimated_cost=0,
                    duration_minutes=30,
                )
            ],
            meals=[
                Meal(meal_type="dinner", suggestion="Local meal", estimated_cost=200)
            ],
            transport=[],
            daily_estimated_cost=200,
            tips=[],
        ),
        DayPlan(
            day_number=2,
            title="Beach and culture",
            focus="Explore",
            activities=[
                Activity(
                    time="09:00",
                    name="Beach",
                    category="leisure",
                    description="Beach time.",
                    estimated_cost=0,
                    duration_minutes=120,
                ),
                Activity(
                    time="13:00",
                    name="Museum",
                    category="culture",
                    description="Culture stop.",
                    estimated_cost=100,
                    duration_minutes=90,
                ),
            ],
            meals=[
                Meal(meal_type="breakfast", suggestion="Breakfast", estimated_cost=100),
                Meal(meal_type="lunch", suggestion="Lunch", estimated_cost=150),
                Meal(meal_type="dinner", suggestion="Dinner", estimated_cost=200),
            ],
            transport=[
                TransportSegment(
                    from_location="Beach",
                    to_location="Museum",
                    mode="local bus",
                    estimated_cost=50,
                    duration_minutes=30,
                )
            ],
            daily_estimated_cost=600,
            tips=[],
        ),
        DayPlan(
            day_number=3,
            title="Final day",
            focus="Leisure before departure",
            activities=[
                Activity(
                    time="09:00",
                    name="Market",
                    category="shopping",
                    description="Short market visit.",
                    estimated_cost=100,
                    duration_minutes=90,
                )
            ],
            meals=[
                Meal(meal_type="breakfast", suggestion="Breakfast", estimated_cost=100),
                Meal(meal_type="lunch", suggestion="Lunch", estimated_cost=150),
                Meal(meal_type="dinner", suggestion="Dinner", estimated_cost=200),
            ],
            transport=[],
            daily_estimated_cost=450,
            tips=[],
        ),
    ],
    return_journey=JourneyPlan(
        route_name="Goa to Hyderabad",
        legs=[
            TravelLeg(
                from_location="Goa",
                to_location="Hyderabad",
                mode="train",
                departure_time="20:00",
                arrival_time="08:00",
                duration_minutes=720,
                estimated_cost_per_person=1000,
                notes="Estimated.",
            )
        ],
        total_duration_minutes=720,
        total_estimated_cost_per_person=1000,
        notes="Estimated.",
    ),
    estimated_transport_cost=2000,
    estimated_food_cost=1500,
    estimated_activity_cost=1000,
    estimated_trip_cost=9000,
    safety_tips=["Carry ID"],
    packing_tips=["Comfortable shoes"],
    planning_notes=[],
)

result = optimize_trip_execution(plan)

assert result["route_coverage_ok"] is True
assert result["total_travel_minutes"] > 0
assert len(result["day_summaries"]) == 3
assert "execution_score" in result
assert result["day_summaries"][1]["load_status"] in {
    "light",
    "balanced",
    "busy",
    "overloaded",
}

print("Journey & schedule optimizer test successful.")
print("Execution readiness:", result["execution_readiness"])
print("Execution score:", result["execution_score"])
print("Total travel:", result["total_travel_text"])
print("Arrival buffer:", result["arrival_buffer_minutes"])
print("Return buffer:", result["return_buffer_minutes"])
print("Warnings:", result["warnings"])
