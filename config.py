import os
import streamlit as st


class Config:
    """Central application configuration with env/secrets support."""

    # Provider selection:
    # auto = Groq first, then Gemini
    # groq = Groq first, Gemini fallback
    # gemini = Gemini first, Groq fallback
    AI_PROVIDER = os.getenv("AI_PROVIDER", "groq").strip().lower()

    # -----------------------------
    # Groq
    # -----------------------------
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
    if not GROQ_API_KEY:
        try:
            GROQ_API_KEY = st.secrets.get("GROQ_API_KEY", "")
        except Exception:
            GROQ_API_KEY = ""

    GROQ_MODEL = os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-120b",
    )

    # -----------------------------
    # Gemini
    # -----------------------------
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    if not GEMINI_API_KEY:
        try:
            GEMINI_API_KEY = st.secrets.get("GEMINI_API_KEY", "")
        except Exception:
            GEMINI_API_KEY = ""

    GEMINI_MODEL = os.getenv(
        "GEMINI_MODEL",
        "gemini-3.6-flash",
    )

    # -----------------------------
    # Application defaults
    # -----------------------------
    DEFAULT_CURRENCY = "INR"
    MAX_DAYS = 14
    MIN_DAYS = 1

    @classmethod
    def provider_order(cls) -> list[str]:
        """Return providers in preferred order with automatic fallback."""
        configured = cls.AI_PROVIDER

        if configured == "gemini":
            return ["gemini", "groq"]

        if configured == "auto":
            return ["groq", "gemini"]

        # Default and explicit groq mode.
        return ["groq", "gemini"]
