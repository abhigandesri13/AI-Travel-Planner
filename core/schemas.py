"""Pydantic schemas for the end-to-end AI Travel Planner."""

from typing import List
from pydantic import BaseModel, Field, field_validator


class Activity(BaseModel):
    time: str = Field(description="Suggested local time, e.g. 09:30")
    name: str = Field(description="Activity or attraction name")
    category: str = Field(description="Category such as nature, food, culture, adventure")
    description: str = Field(description="Short practical description")
    estimated_cost: float = Field(default=0, ge=0, description="Estimated cost per traveler")
    duration_minutes: int = Field(default=60, ge=15, le=1440)


class Meal(BaseModel):
    meal_type: str = Field(description="Breakfast, lunch, snack, or dinner")
    suggestion: str = Field(description="Practical food suggestion")
    estimated_cost: float = Field(default=0, ge=0, description="Estimated cost per traveler")


class TransportSegment(BaseModel):
    from_location: str
    to_location: str
    mode: str
    estimated_cost: float = Field(default=0, ge=0, description="Estimated cost per traveler")
    duration_minutes: int = Field(default=30, ge=0, le=2880)
    notes: str = ""


class TravelLeg(BaseModel):
    from_location: str
    to_location: str
    mode: str
    departure_time: str = "Suggested departure"
    arrival_time: str = "Suggested arrival"
    duration_minutes: int = Field(default=60, ge=0, le=2880)
    estimated_cost_per_person: float = Field(default=0, ge=0)
    notes: str = "Estimated time and fare; verify before booking."


class JourneyPlan(BaseModel):
    route_name: str
    legs: List[TravelLeg] = Field(min_length=1)
    total_duration_minutes: int = Field(default=0, ge=0)
    total_estimated_cost_per_person: float = Field(default=0, ge=0)
    notes: str = "Estimated journey details; verify before booking."


class DayPlan(BaseModel):
    day_number: int = Field(ge=1)
    title: str
    focus: str
    activities: List[Activity] = Field(min_length=1)
    meals: List[Meal] = Field(default_factory=list)
    transport: List[TransportSegment] = Field(default_factory=list)
    daily_estimated_cost: float = Field(default=0, ge=0)
    tips: List[str] = Field(default_factory=list)


class AccommodationPlan(BaseModel):
    stay_type: str
    area: str
    check_in: str = ""
    check_out: str = ""
    nights: int = Field(default=1, ge=0, le=30)
    nightly_estimated_cost: float = Field(default=0, ge=0, description="Estimated room/stay cost per night for the group")
    total_estimated_cost: float = Field(default=0, ge=0, description="Estimated accommodation cost for the whole group")
    notes: str = "Estimated accommodation cost; verify live prices before booking."


class TripPlan(BaseModel):
    origin: str
    destination: str
    start_date: str
    duration_days: int = Field(ge=1, le=14)
    travelers: int = Field(default=1, ge=1, le=20)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    travel_style: str
    summary: str
    highlights: List[str] = Field(default_factory=list, min_length=1)

    outbound_journey: JourneyPlan
    accommodation: AccommodationPlan
    daily_itinerary: List[DayPlan] = Field(min_length=1)
    return_journey: JourneyPlan

    estimated_transport_cost: float = Field(default=0, ge=0)
    estimated_food_cost: float = Field(default=0, ge=0)
    estimated_activity_cost: float = Field(default=0, ge=0)
    estimated_trip_cost: float = Field(default=0, ge=0)
    safety_tips: List[str] = Field(default_factory=list)
    packing_tips: List[str] = Field(default_factory=list)
    planning_notes: List[str] = Field(default_factory=list)

    @field_validator("daily_itinerary")
    @classmethod
    def validate_day_sequence(cls, value: List[DayPlan]) -> List[DayPlan]:
        numbers = [day.day_number for day in value]
        if numbers != list(range(1, len(numbers) + 1)):
            raise ValueError("daily_itinerary day_number values must be sequential starting at 1")
        return value
