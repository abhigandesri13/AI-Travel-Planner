"""Provider-agnostic AI gateway for the AI Travel Planner.

Primary: Groq GPT-OSS 120B
Fallback: Google Gemini 3.6 Flash
Both providers return the same Pydantic TripPlan contract.
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict

from config import Config
from core.schemas import TripPlan
from core.validators import validate_trip_plan
from planner import build_prompt


class AIProviderError(RuntimeError):
    """Raised when an AI provider cannot produce a valid result."""

    def __init__(self, provider: str, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.provider = provider
        self.retryable = retryable


class AIClient:
    """Unified gateway that hides provider-specific SDK details from the app."""

    def __init__(self) -> None:
        self.last_provider = None
        self.last_model = None

        if not Config.GROQ_API_KEY and not Config.GEMINI_API_KEY:
            raise ValueError(
                "No AI provider is configured. Set GROQ_API_KEY and/or GEMINI_API_KEY "
                "as environment variables or Streamlit secrets."
            )

    @staticmethod
    def _is_retryable_error(exc: Exception) -> bool:
        text = str(exc).lower()

        # Groq can return HTTP 413 when the requested token budget is too large
        # for the current TPM limit. Retrying the same payload cannot fix that.
        if "413" in text or "request too large" in text:
            return False

        if "json_validate_failed" in text or "does not match the expected schema" in text:
            return False

        retry_markers = (
            "429",
            "rate limit",
            "resource_exhausted",
            "timeout",
            "timed out",
            "temporarily unavailable",
            "503",
            "502",
            "500",
            "connection reset",
            "connection error",
        )
        return any(marker in text for marker in retry_markers)

    @staticmethod
    def _schema_for_groq() -> dict[str, Any]:
        """Return a compact schema for Groq to keep the request under free-tier TPM.

        The full Pydantic model remains the authoritative validation contract.
        Groq only needs the shape; field descriptions/default metadata would add
        thousands of input tokens without improving the final validation.
        """
        return {
            "type": "object",
            "properties": {
                "origin": {"type": "string"},
                "destination": {"type": "string"},
                "start_date": {"type": "string"},
                "duration_days": {"type": "integer"},
                "travelers": {"type": "integer"},
                "currency": {"type": "string"},
                "travel_style": {"type": "string"},
                "summary": {"type": "string"},
                "highlights": {"type": "array", "items": {"type": "string"}},
                "outbound_journey": {
                    "type": "object",
                    "properties": {
                        "route_name": {"type": "string"},
                        "legs": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "from_location": {"type": "string"},
                                    "to_location": {"type": "string"},
                                    "mode": {"type": "string"},
                                    "departure_time": {"type": "string"},
                                    "arrival_time": {"type": "string"},
                                    "duration_minutes": {"type": "integer"},
                                    "estimated_cost_per_person": {"type": "number"},
                                    "notes": {"type": "string"},
                                },
                            },
                        },
                        "total_duration_minutes": {"type": "integer"},
                        "total_estimated_cost_per_person": {"type": "number"},
                        "notes": {"type": "string"},
                    },
                },
                "accommodation": {
                    "type": "object",
                    "properties": {
                        "stay_type": {"type": "string"},
                        "area": {"type": "string"},
                        "check_in": {"type": "string"},
                        "check_out": {"type": "string"},
                        "nights": {"type": "integer"},
                        "nightly_estimated_cost": {"type": "number"},
                        "total_estimated_cost": {"type": "number"},
                        "notes": {"type": "string"},
                    },
                },
                "daily_itinerary": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "day_number": {"type": "integer"},
                            "title": {"type": "string"},
                            "focus": {"type": "string"},
                            "activities": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "time": {"type": "string"},
                                        "name": {"type": "string"},
                                        "category": {"type": "string"},
                                        "description": {"type": "string"},
                                        "estimated_cost": {"type": "number"},
                                        "duration_minutes": {"type": "integer"},
                                    },
                                },
                            },
                            "meals": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "meal_type": {"type": "string"},
                                        "suggestion": {"type": "string"},
                                        "estimated_cost": {"type": "number"},
                                    },
                                },
                            },
                            "transport": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "from_location": {"type": "string"},
                                        "to_location": {"type": "string"},
                                        "mode": {"type": "string"},
                                        "departure_time": {"type": "string"},
                                        "arrival_time": {"type": "string"},
                                        "estimated_cost_per_person": {"type": "number"},
                                        "duration_minutes": {"type": "integer"},
                                        "notes": {"type": "string"},
                                    },
                                    "required": [
                                        "from_location",
                                        "to_location",
                                        "mode",
                                        "departure_time",
                                        "arrival_time",
                                        "estimated_cost_per_person",
                                        "duration_minutes",
                                        "notes",
                                    ],
                                    "additionalProperties": False,
                                },
                            },
                            "daily_estimated_cost": {"type": "number"},
                            "tips": {"type": "array", "items": {"type": "string"}},
                        },
                    },
                },
                "return_journey": {
                    "type": "object",
                    "properties": {
                        "route_name": {"type": "string"},
                        "legs": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "from_location": {"type": "string"},
                                    "to_location": {"type": "string"},
                                    "mode": {"type": "string"},
                                    "departure_time": {"type": "string"},
                                    "arrival_time": {"type": "string"},
                                    "duration_minutes": {"type": "integer"},
                                    "estimated_cost_per_person": {"type": "number"},
                                    "notes": {"type": "string"},
                                },
                            },
                        },
                        "total_duration_minutes": {"type": "integer"},
                        "total_estimated_cost_per_person": {"type": "number"},
                        "notes": {"type": "string"},
                    },
                },
                "estimated_transport_cost": {"type": "number"},
                "estimated_food_cost": {"type": "number"},
                "estimated_activity_cost": {"type": "number"},
                "estimated_trip_cost": {"type": "number"},
                "safety_tips": {"type": "array", "items": {"type": "string"}},
                "packing_tips": {"type": "array", "items": {"type": "string"}},
                "planning_notes": {"type": "array", "items": {"type": "string"}},
            },
            "required": [
                "origin", "destination", "start_date", "duration_days", "travelers",
                "currency", "travel_style", "summary", "highlights",
                "outbound_journey", "accommodation", "daily_itinerary",
                "return_journey", "estimated_transport_cost",
                "estimated_food_cost", "estimated_activity_cost", "estimated_trip_cost",
                "safety_tips", "packing_tips", "planning_notes",
            ],
            "additionalProperties": False,
        }

    @staticmethod
    def _normalize_provider_payload(payload: dict[str, Any]) -> dict[str, Any]:
        """Normalize provider naming differences into the internal TripPlan schema."""
        data = dict(payload)

        # Groq can represent daily transport like a journey leg. Convert that
        # provider-facing representation into the internal TransportSegment contract.
        for day in data.get("daily_itinerary", []) or []:
            for segment in day.get("transport", []) or []:
                if "estimated_cost" not in segment and "estimated_cost_per_person" in segment:
                    segment["estimated_cost"] = segment["estimated_cost_per_person"]

                # Timing fields belong to JourneyPlan, not TransportSegment.
                segment.pop("departure_time", None)
                segment.pop("arrival_time", None)
                segment.pop("estimated_cost_per_person", None)

        return data

    def _generate_groq(self, prompt: str) -> tuple[TripPlan, str]:
        if not Config.GROQ_API_KEY:
            raise AIProviderError("groq", "GROQ_API_KEY is not configured.")

        try:
            from groq import Groq

            client = Groq(api_key=Config.GROQ_API_KEY)
            response = client.chat.completions.create(
                model=Config.GROQ_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an end-to-end travel planning engine. "
                            "Return only structured JSON matching the supplied schema. "
                            "For daily_itinerary.transport, include departure_time, arrival_time, "
                            "estimated_cost_per_person, duration_minutes and notes. "
                            "For outbound_journey and return_journey legs, use the same field names. "
                            "Do not omit return_journey. Keep descriptions concise. "
                            "Use estimates for prices/times and never claim live availability."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.55,
                max_tokens=6000,
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": "trip_plan",
                        "strict": False,
                        "schema": self._schema_for_groq(),
                    },
                },
            )

            text = (response.choices[0].message.content or "").strip()
            if not text:
                raise AIProviderError("groq", "Groq returned an empty response.")

            payload = json.loads(text)
            payload = self._normalize_provider_payload(payload)
            plan = TripPlan.model_validate(payload)
            return plan, Config.GROQ_MODEL
        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(
                "groq",
                f"Groq API request failed: {exc}",
                retryable=self._is_retryable_error(exc),
            ) from exc

    def _generate_gemini(self, prompt: str) -> tuple[TripPlan, str]:
        if not Config.GEMINI_API_KEY:
            raise AIProviderError("gemini", "GEMINI_API_KEY is not configured.")

        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=Config.GEMINI_API_KEY)
            response = client.models.generate_content(
                model=Config.GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.55,
                    max_output_tokens=9000,
                    response_mime_type="application/json",
                    response_schema=TripPlan,
                ),
            )

            text = (getattr(response, "text", "") or "").strip()
            parsed = getattr(response, "parsed", None)

            if isinstance(parsed, TripPlan):
                plan = parsed
            elif text:
                plan = TripPlan.model_validate_json(text)
            elif parsed is not None:
                plan = TripPlan.model_validate(parsed)
            else:
                raise AIProviderError("gemini", "Gemini returned an empty response.")

            return plan, Config.GEMINI_MODEL
        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(
                "gemini",
                f"Gemini API request failed: {exc}",
                retryable=self._is_retryable_error(exc),
            ) from exc

    def generate_structured_itinerary(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Generate and validate a TripPlan with automatic provider fallback."""
        prompt = build_prompt(params)
        errors: list[str] = []

        for provider in Config.provider_order():
            if provider == "groq" and not Config.GROQ_API_KEY:
                continue
            if provider == "gemini" and not Config.GEMINI_API_KEY:
                continue

            # One small retry for transient failures before trying the next provider.
            attempts = 2
            for attempt in range(attempts):
                try:
                    if provider == "groq":
                        plan, model = self._generate_groq(prompt)
                    else:
                        plan, model = self._generate_gemini(prompt)

                    validation = validate_trip_plan(
                        plan,
                        params["duration_days"],
                        params["origin"],
                        params["destination"],
                    )
                    if not validation["valid"]:
                        raise AIProviderError(
                            provider,
                            "Generated itinerary failed constraint validation: "
                            + "; ".join(validation["issues"]),
                            retryable=True,
                        )

                    self.last_provider = provider
                    self.last_model = model
                    return {
                        "itinerary": plan,
                        "itinerary_json": plan.model_dump(mode="json"),
                        "summary_text": plan.summary,
                        "provider": provider,
                        "model": model,
                        "validation": validation,
                    }

                except AIProviderError as exc:
                    errors.append(f"{provider}: {exc}")
                    if not exc.retryable or attempt == attempts - 1:
                        break
                    time.sleep(1.0)
                except Exception as exc:
                    errors.append(f"{provider}: {exc}")
                    break

        joined = "\n".join(f"- {message}" for message in errors)
        raise RuntimeError(
            "All configured AI providers failed to generate a valid itinerary.\n"
            + joined
            + "\n\nPlease check your provider quota/credentials and try again."
        )


# Backwards-compatible alias for future refactors.
AIGateway = AIClient
