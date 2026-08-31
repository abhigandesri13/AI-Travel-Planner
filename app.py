import json
from datetime import date
from io import BytesIO
from typing import Any, Dict

import streamlit as st

from ai_client import AIClient
from core.timeline_engine import analyze_trip_timeline, build_day_timeline
from core.trip_optimizer import optimize_trip_execution, locations_match
from core.schedule_repair import repair_itinerary
from planner import evaluate_plan, validate_inputs


st.set_page_config(
    page_title="AI Travel Planner",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# -----------------------------------------------------------------------------
# Styling
# -----------------------------------------------------------------------------
st.markdown(
    """
<style>
:root {
    --tp-bg: #0b1020;
    --tp-panel: rgba(20, 28, 50, 0.72);
    --tp-panel-solid: #151d32;
    --tp-border: rgba(255,255,255,0.10);
    --tp-muted: #98a2b3;
    --tp-text: #f7f8fb;
    --tp-accent: #7c5cff;
    --tp-accent-2: #20c997;
    --tp-warm: #ffb86b;
    --tp-danger: #ff6b6b;
    --tp-shadow: 0 18px 45px rgba(0,0,0,0.28);
}

[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(circle at 8% 6%, rgba(124,92,255,0.18), transparent 30%),
        radial-gradient(circle at 93% 16%, rgba(32,201,151,0.12), transparent 25%),
        linear-gradient(180deg, #090d1a 0%, #0b1020 38%, #0a0f1b 100%);
}

[data-testid="stHeader"] {
    background: rgba(0,0,0,0);
}

.block-container {
    max-width: 1220px;
    padding-top: 1.5rem;
    padding-bottom: 4rem;
}

.tp-hero {
    padding: 2rem 2.1rem;
    border: 1px solid var(--tp-border);
    border-radius: 28px;
    background:
        linear-gradient(135deg, rgba(124,92,255,0.18), rgba(10,16,31,0.82) 55%),
        rgba(16,23,43,0.84);
    box-shadow: var(--tp-shadow);
    margin-bottom: 1.3rem;
}

.tp-kicker {
    color: #c8c1ff;
    font-size: 0.8rem;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin-bottom: 0.55rem;
}

.tp-title {
    color: var(--tp-text);
    font-size: clamp(2.1rem, 4vw, 3.8rem);
    line-height: 1.02;
    font-weight: 800;
    margin: 0;
}

.tp-subtitle {
    color: #c6cfdf;
    font-size: 1.05rem;
    margin: 0.8rem 0 0;
    max-width: 760px;
}

.tp-pill-row { margin-top: 1.2rem; }

.tp-pill {
    display: inline-block;
    padding: 0.42rem 0.75rem;
    margin-right: 0.5rem;
    margin-bottom: 0.45rem;
    border-radius: 999px;
    border: 1px solid var(--tp-border);
    color: #d7deea;
    background: rgba(255,255,255,0.04);
    font-size: 0.82rem;
}

.tp-section {
    color: #eff2f8;
    font-weight: 800;
    font-size: 1.25rem;
    margin: 1.45rem 0 0.7rem;
}

.tp-muted { color: var(--tp-muted); }

.tp-card {
    border: 1px solid var(--tp-border);
    border-radius: 22px;
    padding: 1.15rem 1.2rem;
    background: var(--tp-panel);
    box-shadow: 0 12px 28px rgba(0,0,0,0.18);
    backdrop-filter: blur(12px);
}

.tp-metric-value {
    color: var(--tp-text);
    font-size: 1.7rem;
    font-weight: 800;
    margin-top: 0.3rem;
}

.tp-metric-label {
    color: #aeb7c7;
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
}

.tp-status {
    display: inline-block;
    margin-top: 0.5rem;
    padding: 0.28rem 0.6rem;
    border-radius: 999px;
    background: rgba(32,201,151,0.13);
    color: #77e2be;
    font-size: 0.75rem;
    font-weight: 700;
}

.tp-status-warning {
    background: rgba(255,184,107,0.13);
    color: #ffd09d;
}

.tp-status-danger {
    background: rgba(255,107,107,0.13);
    color: #ffaaaa;
}

.tp-day {
    border: 1px solid var(--tp-border);
    border-radius: 24px;
    padding: 1.35rem 1.4rem;
    margin-bottom: 1rem;
    background: rgba(17,24,43,0.78);
}

.tp-day-head {
    display: flex;
    align-items: baseline;
    gap: 0.65rem;
    flex-wrap: wrap;
}

.tp-day-number {
    color: #c9c1ff;
    font-size: 0.8rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.1em;
}

.tp-day-title {
    color: #f5f7fb;
    font-size: 1.45rem;
    font-weight: 800;
}

.tp-day-focus { color: #aeb7c7; margin-top: 0.2rem; }

.tp-activity {
    border-left: 2px solid rgba(124,92,255,0.5);
    padding: 0.45rem 0 0.45rem 0.9rem;
    margin: 0.7rem 0;
}

.tp-activity-time {
    color: #c9c1ff;
    font-size: 0.78rem;
    font-weight: 800;
}

.tp-activity-name {
    color: #f4f6fb;
    font-weight: 750;
}

.tp-activity-desc {
    color: #aeb7c7;
    font-size: 0.9rem;
    line-height: 1.45;
}

.tp-mini {
    color: #c5cedd;
    font-size: 0.9rem;
}

.tp-bar {
    height: 9px;
    border-radius: 999px;
    background: rgba(255,255,255,0.08);
    overflow: hidden;
    margin: 0.45rem 0 0.8rem;
}

.tp-bar > div {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #7c5cff, #20c997);
}

.tp-score-ring {
    font-size: 2.2rem;
    font-weight: 850;
    color: #f8f9fc;
}

.tp-callout {
    border: 1px solid rgba(124,92,255,0.22);
    border-radius: 20px;
    padding: 1rem 1.1rem;
    background: rgba(124,92,255,0.07);
    color: #d9ddec;
}

.tp-timeline-row{display:flex;gap:.8rem;position:relative;padding:.55rem .25rem}
.tp-timeline-row:before{content:"";position:absolute;left:17px;top:38px;bottom:-14px;width:2px;background:rgba(255,255,255,.09)}
.tp-timeline-row:last-child:before{display:none}
.tp-timeline-dot{width:34px;height:34px;min-width:34px;border-radius:50%;display:flex;align-items:center;justify-content:center;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.10);z-index:1}
.tp-timeline-content{padding-top:.05rem;min-width:0}
.tp-timeline-activity{box-shadow:0 0 0 3px rgba(124,92,255,.07)}
.tp-timeline-transport{box-shadow:0 0 0 3px rgba(82,161,255,.07)}
.tp-timeline-meal{box-shadow:0 0 0 3px rgba(32,201,151,.07)}

.tp-small {
    font-size: 0.8rem;
    color: #909aab;
}

label, [data-testid="stWidgetLabel"] p {
    color: #dce2ec !important;
}

div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div,
textarea,
input {
    background: rgba(14,20,36,0.86) !important;
    border-color: rgba(255,255,255,0.10) !important;
    color: #f5f7fb !important;
}

.stButton > button {
    width: 100%;
    border-radius: 16px;
    border: 1px solid rgba(255,255,255,0.12);
    background: linear-gradient(135deg, #7c5cff, #5c4bd6);
    color: white;
    font-weight: 800;
    min-height: 3rem;
    box-shadow: 0 12px 24px rgba(92,75,214,0.22);
}

.stDownloadButton > button {
    width: 100%;
    border-radius: 14px;
    font-weight: 750;
}

[data-testid="stForm"] {
    border: 1px solid var(--tp-border);
    border-radius: 24px;
    padding: 1.2rem 1.25rem 0.45rem;
    background: rgba(17,24,43,0.70);
}

hr { border-color: rgba(255,255,255,0.08); }
</style>
""",
    unsafe_allow_html=True,
)


# -----------------------------------------------------------------------------
# Session state
# -----------------------------------------------------------------------------
if "trip_result" not in st.session_state:
    st.session_state.trip_result = None
if "trip_params" not in st.session_state:
    st.session_state.trip_params = None
if "generation_error" not in st.session_state:
    st.session_state.generation_error = None


def money(value: Any, currency: str = "INR") -> str:
    try:
        amount = float(value)
    except (TypeError, ValueError):
        amount = 0.0
    symbol = "₹" if currency == "INR" else f"{currency} "
    return f"{symbol}{amount:,.0f}"


def percent(value: Any) -> str:
    try:
        return f"{float(value):.1f}%"
    except (TypeError, ValueError):
        return "—"


def duration_text(minutes: Any) -> str:
    if minutes is None:
        return "—"
    try:
        total = max(0, int(minutes))
    except (TypeError, ValueError):
        return "—"
    hours, mins = divmod(total, 60)
    if hours and mins:
        return f"{hours}h {mins}m"
    if hours:
        return f"{hours}h"
    return f"{mins}m"


def html_escape(value: Any) -> str:
    """Escape dynamic values before inserting them into custom HTML."""
    import html
    return html.escape(str(value), quote=True)



def pdf_safe(value: Any) -> str:
    """Return portable ASCII-safe PDF text so unsupported glyphs become readable text."""
    replacements = {
        "₹": "INR ", "→": "->", "←": "<-", "↔": "<->",
        "·": " - ", "—": "-", "–": "-", "•": "-", "…": "...",
        "✅": "OK", "⚠️": "WARNING", "⚠": "WARNING", "🚨": "ALERT",
    }
    text = str(value)
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    # Remove remaining emoji/non-ASCII glyphs rather than producing black boxes.
    return text.encode("ascii", "ignore").decode("ascii")


def pdf_html(value: Any) -> str:
    return html_escape(pdf_safe(value))


def pdf_money(value: Any, currency: str = "INR") -> str:
    try:
        amount = float(value)
    except (TypeError, ValueError):
        amount = 0.0
    if currency == "INR":
        return f"INR {amount:,.0f}"
    return f"{currency} {amount:,.0f}"


def render_metric(label: str, value: str, caption: str = "", status: str = "", status_class: str = "") -> None:
    status_html = f'<div class="tp-status {status_class}">{status}</div>' if status else ""
    caption_html = f'<div class="tp-small">{caption}</div>' if caption else ""
    st.markdown(
        f"""
        <div class="tp-card">
            <div class="tp-metric-label">{label}</div>
            <div class="tp-metric-value">{value}</div>
            {caption_html}
            {status_html}
        </div>
        """,
        unsafe_allow_html=True,
    )



def trip_to_pdf(
    plan,
    evaluation: Dict[str, Any],
    execution: Dict[str, Any],
    timeline: Dict[str, Any],
) -> bytes:
    """Create a complete, readable PDF travel plan."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError as exc:
        raise RuntimeError(
            "PDF export requires ReportLab. Run: pip install reportlab"
        ) from exc

    budget = evaluation["budget"]
    score = evaluation["score"]

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=13 * mm,
        leftMargin=13 * mm,
        topMargin=13 * mm,
        bottomMargin=13 * mm,
        title=f"AI Travel Plan - {plan.origin} to {plan.destination}",
        author="AI Travel Planner",
    )

    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="TPTitle",
            parent=styles["Title"],
            fontSize=20,
            leading=24,
            alignment=TA_CENTER,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="TPH1",
            parent=styles["Heading1"],
            fontSize=14,
            leading=18,
            spaceBefore=10,
            spaceAfter=5,
        )
    )
    styles.add(
        ParagraphStyle(
            name="TPH2",
            parent=styles["Heading2"],
            fontSize=10.5,
            leading=14,
            spaceBefore=6,
            spaceAfter=3,
        )
    )
    styles.add(
        ParagraphStyle(
            name="TPBody",
            parent=styles["BodyText"],
            fontSize=8.8,
            leading=12,
            spaceAfter=3,
        )
    )
    styles.add(
        ParagraphStyle(
            name="TPSmall",
            parent=styles["BodyText"],
            fontSize=7.8,
            leading=10,
            textColor=colors.HexColor("#4b5563"),
        )
    )

    story = [
        Paragraph("AI Travel Planner", styles["TPTitle"]),
        Paragraph(
            f"<b>{pdf_html(plan.origin)} -> "
            f"{pdf_html(plan.destination)} -> "
            f"{pdf_html(plan.origin)}</b>",
            styles["TPBody"],
        ),
        Paragraph(
            f"{pdf_html(plan.start_date)}  -  {plan.duration_days} days  -  "
            f"{plan.travelers} traveler(s)  -  "
            f"{pdf_html(plan.travel_style.title())}",
            styles["TPBody"],
        ),
        Spacer(1, 4),
        Paragraph("Trip Overview", styles["TPH1"]),
        Paragraph(pdf_html(plan.summary), styles["TPBody"]),
    ]

    quality_table = Table(
        [
            ["Trip Quality", "Preference Match", "Budget Adherence", "Execution"],
            [
                f"{score['overall_score']}/100",
                f"{float(score['preference_match_percent']):.1f}%",
                f"{float(score['budget_adherence_percent']):.1f}%",
                f"{float(execution.get('execution_score', 0)):.1f}/100",
            ],
        ],
        colWidths=[43 * mm] * 4,
    )
    quality_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111827")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#d1d5db")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )

    story += [Paragraph("Plan Quality", styles["TPH1"]), quality_table]

    story += [
        Paragraph("End-to-End Journey", styles["TPH1"]),
        Paragraph(
            f"<b>Outbound:</b> {pdf_html(plan.outbound_journey.route_name)}  -  "
            f"{duration_text(plan.outbound_journey.total_duration_minutes)}  -  "
            f"{pdf_money(plan.outbound_journey.total_estimated_cost_per_person, plan.currency)}/person",
            styles["TPBody"],
        ),
    ]

    for leg in plan.outbound_journey.legs:
        story.append(
            Paragraph(
                f"{pdf_html(leg.departure_time)} -> {pdf_html(leg.arrival_time)}  -  "
                f"{pdf_html(leg.from_location)} -> {pdf_html(leg.to_location)}  -  "
                f"{pdf_html(leg.mode)}  -  {duration_text(leg.duration_minutes)}  -  "
                f"{pdf_money(leg.estimated_cost_per_person, plan.currency)}/person",
                styles["TPSmall"],
            )
        )

    story.append(
        Paragraph(
            f"<b>Return:</b> {pdf_html(plan.return_journey.route_name)}  -  "
            f"{duration_text(plan.return_journey.total_duration_minutes)}  -  "
            f"{pdf_money(plan.return_journey.total_estimated_cost_per_person, plan.currency)}/person",
            styles["TPBody"],
        )
    )

    for leg in plan.return_journey.legs:
        story.append(
            Paragraph(
                f"{pdf_html(leg.departure_time)} -> {pdf_html(leg.arrival_time)}  -  "
                f"{pdf_html(leg.from_location)} -> {pdf_html(leg.to_location)}  -  "
                f"{pdf_html(leg.mode)}  -  {duration_text(leg.duration_minutes)}  -  "
                f"{pdf_money(leg.estimated_cost_per_person, plan.currency)}/person",
                styles["TPSmall"],
            )
        )

    story += [
        Paragraph(
            f"<b>Total estimated travel time:</b> "
            f"{pdf_html(execution.get('total_travel_text', '-'))}",
            styles["TPBody"],
        ),
        Paragraph("Accommodation", styles["H1x"] if "H1x" in styles else styles["TPH1"]),
        Paragraph(
            f"{pdf_html(plan.accommodation.stay_type.title())}  -  "
            f"{pdf_html(plan.accommodation.area)}  -  "
            f"{plan.accommodation.nights} night(s)  -  "
            f"{pdf_money(plan.accommodation.total_estimated_cost, plan.currency)} estimated total",
            styles["TPBody"],
        ),
    ]

    budget_table = Table(
        [
            ["Category", "Estimated Cost"],
            ["Transport", pdf_money(budget["transport_cost"], plan.currency)],
            ["Accommodation", pdf_money(budget["accommodation_cost"], plan.currency)],
            ["Food", pdf_money(budget["food_cost"], plan.currency)],
            ["Activities", pdf_money(budget["activity_cost"], plan.currency)],
            ["Buffer", pdf_money(budget["buffer_cost"], plan.currency)],
            ["TOTAL", pdf_money(budget["total_cost"], plan.currency)],
        ],
        colWidths=[95 * mm, 75 * mm],
    )
    budget_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111827")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#ecfdf5")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#d1d5db")),
                ("ALIGN", (1, 1), (1, -1), "RIGHT"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story += [Paragraph("Budget", styles["TPH1"]), budget_table]

    story.append(Paragraph("Day-by-Day Timeline", styles["TPH1"]))

    for day in plan.daily_itinerary:
        story.append(
            Paragraph(
                f"Day {day.day_number} - {pdf_html(day.title)}",
                styles["TPH2"],
            )
        )
        story.append(Paragraph(pdf_html(day.focus), styles["TPBody"]))

        for event in build_day_timeline(day):
            if event["type"] == "activity":
                story.append(
                    Paragraph(
                        f"<b>{pdf_html(event['start'])}-{pdf_html(event['end'])}</b>  -  "
                        f"{pdf_html(event['title'])}  -  "
                        f"{duration_text(event['duration_minutes'])}  -  "
                        f"{pdf_money(event['cost'], plan.currency)}",
                        styles["TPBody"],
                    )
                )
            elif event["type"] == "transport":
                story.append(
                    Paragraph(
                        f"<b>Transport:</b> "
                        f"{pdf_html(event['title'])}  -  "
                        f"{pdf_html(event['start'])}-{pdf_html(event['end'])}  -  "
                        f"{duration_text(event['duration_minutes'])}  -  "
                        f"{pdf_money(event['cost'], plan.currency)}",
                        styles["TPSmall"],
                    )
                )
            else:
                story.append(
                    Paragraph(
                        f"<b>{pdf_html(str(event.get('category', '')).title())}:</b> "
                        f"{pdf_html(event['title'])}",
                        styles["TPSmall"],
                    )
                )

        story.append(
            Paragraph(
                f"<b>Estimated day cost:</b> "
                f"{pdf_money(day.daily_estimated_cost, plan.currency)}",
                styles["TPBody"],
            )
        )

    story.append(Paragraph("Practical Execution", styles["TPH1"]))
    story.append(
        Paragraph(
            f"Readiness: <b>{pdf_html(str(execution.get('execution_readiness', 'unknown')).replace('_', ' ').title())}</b>  -  "
            f"Execution score: <b>{float(execution.get('execution_score', 0)):.1f}/100</b>  -  "
            f"Timeline status: <b>{pdf_html(str(timeline.get('timeline_status', 'unknown')).replace('_', ' ').title())}</b>",
            styles["TPBody"],
        )
    )

    warnings = execution.get("warnings", [])
    if warnings:
        story.append(Paragraph("Planning Warnings", styles["TPH2"]))
        for warning in warnings[:8]:
            story.append(Paragraph(f"- {pdf_html(warning)}", styles["TPSmall"]))

    recommendations = execution.get("recommendations", [])
    if recommendations:
        story.append(Paragraph("Recommendations", styles["TPH2"]))
        for recommendation in recommendations[:8]:
            story.append(Paragraph(f"- {pdf_html(recommendation)}", styles["TPSmall"]))

    if plan.safety_tips:
        story.append(Paragraph("Safety Tips", styles["TPH1"]))
        for tip in plan.safety_tips:
            story.append(Paragraph(f"- {pdf_html(tip)}", styles["TPBody"]))

    if plan.packing_tips:
        story.append(Paragraph("Packing Tips", styles["TPH1"]))
        for tip in plan.packing_tips:
            story.append(Paragraph(f"- {pdf_html(tip)}", styles["TPBody"]))

    story.append(
        Paragraph(
            "Important: transport times, fares and availability are estimates unless verified through a live provider. "
            "Confirm tickets, schedules, accommodation and local conditions before travel.",
            styles["TPSmall"],
        )
    )

    doc.build(story)
    return buffer.getvalue()

# -----------------------------------------------------------------------------
# Hero
# -----------------------------------------------------------------------------
st.markdown(
    """
<div class="tp-hero">
    <div class="tp-kicker">AI-powered travel intelligence</div>
    <div class="tp-title">Plan smarter. Travel better. Spend wisely.</div>
    <p class="tp-subtitle">
        Build a personalized trip with Groq + Gemini fallback, deterministic budget analysis,
        schedule optimization, and itinerary quality scoring — all in one travel workspace.
    </p>
    <div class="tp-pill-row">
        <span class="tp-pill">⚡ Groq + Gemini fallback</span>
        <span class="tp-pill">💰 Budget aware</span>
        <span class="tp-pill">🎯 Preference matching</span>
        <span class="tp-pill">📊 Quality scoring</span>
    </div>
</div>
""",
    unsafe_allow_html=True,
)


# -----------------------------------------------------------------------------
# Trip builder
# -----------------------------------------------------------------------------
st.markdown('<div class="tp-section">Create your journey</div>', unsafe_allow_html=True)

with st.form("premium_trip_builder"):
    row1 = st.columns([1, 1, 1, 1])
    with row1[0]:
        origin = st.text_input("📍 Starting point", placeholder="Hyderabad, Bengaluru…")
    with row1[1]:
        destination = st.text_input("📍 Destination", placeholder="Goa, Jaipur, Ooty…")
    with row1[2]:
        start_date = st.date_input("📅 Start date", value=date.today())
    with row1[3]:
        duration_days = st.number_input("🗓️ Stay duration", min_value=1, max_value=14, value=3, step=1)

    row2 = st.columns([1, 1, 1, 1])
    with row2[0]:
        travelers = st.number_input("👥 Travelers", min_value=1, max_value=20, value=2, step=1)
    with row2[1]:
        budget_level = st.selectbox("💰 Budget level", ["tight", "moderate", "flexible"], index=1)
    with row2[2]:
        budget_amount = st.number_input("💵 Max budget (₹)", min_value=0.0, value=20000.0, step=1000.0)
    with row2[3]:
        travel_style = st.selectbox("🎒 Travel style", ["budget", "balanced", "comfort"], index=1)

    row3 = st.columns(2)
    with row3[0]:
        interests = st.text_input(
            "❤️ Interests",
            placeholder="beaches, food, culture, adventure",
        )
    with row3[1]:
        transport = st.selectbox(
            "🚆 Preferred long-distance transport",
            ["bus/train", "shared cab", "flight"],
        )

    row4 = st.columns([1, 1, 1, 1])
    with row4[0]:
        stay_type = st.selectbox(
            "🏨 Preferred stay",
            ["hostel", "homestay", "budget hotel"],
        )
    with row4[1]:
        food_preference = st.selectbox(
            "🍽️ Food preference",
            ["no preference", "vegetarian", "vegan", "local cuisine"],
        )
    with row4[2]:
        activity_pace = st.selectbox(
            "🚶 Activity pace",
            ["relaxed", "balanced", "packed"],
            index=1,
        )
    with row4[3]:
        submit = st.form_submit_button("✨ GENERATE MY TRIP")

    st.markdown(
        '<div class="tp-small" style="padding-top:0.25rem;">'
        'The planner builds an origin-to-destination-to-origin journey, validates the AI output, '
        'checks practical execution, and prepares a phone-friendly PDF.'
        '</div>',
        unsafe_allow_html=True,
    )


if submit:
    raw = {
        "origin": origin,
        "destination": destination,
        "start_date": str(start_date),
        "duration_days": duration_days,
        "travelers": travelers,
        "budget_level": budget_level,
        "budget_amount": budget_amount if budget_amount > 0 else None,
        "currency": "INR",
        "interests": interests,
        "transport": transport,
        "stay_type": stay_type,
        "travel_style": travel_style,
        "food_preference": food_preference,
        "activity_pace": activity_pace,
    }

    ok, msg, normalized = validate_inputs(raw)
    if not ok:
        st.session_state.generation_error = msg
        st.session_state.trip_result = None
    else:
        with st.spinner("🧭 Building, validating, and optimizing your trip…"):
            try:
                client = AIClient()
                result = client.generate_structured_itinerary(normalized)

                original_plan = result["itinerary"]
                repair = repair_itinerary(original_plan)

                # Use the repaired plan only when it improves deterministic
                # execution. Otherwise preserve the original AI plan.
                plan = original_plan
                if repair.get("changed") and repair.get("score_delta", 0) > 0:
                    plan = repair["plan"]
                    result["itinerary"] = plan
                    result["itinerary_json"] = plan.model_dump(mode="json")

                evaluation = evaluate_plan(plan, normalized)
                execution = optimize_trip_execution(plan)
                timeline = analyze_trip_timeline(plan)

                result["evaluation"] = evaluation
                result["execution"] = execution
                result["timeline"] = timeline
                result["schedule_repair"] = repair
                result["original_itinerary_json"] = original_plan.model_dump(mode="json")

                st.session_state.trip_result = result
                st.session_state.trip_params = normalized
                st.session_state.generation_error = None
            except Exception as exc:
                st.session_state.generation_error = str(exc)
                st.session_state.trip_result = None


if st.session_state.generation_error:
    st.error(st.session_state.generation_error)


# -----------------------------------------------------------------------------
# Results dashboard
# -----------------------------------------------------------------------------
result = st.session_state.trip_result
if result:
    plan = result["itinerary"]
    evaluation = result["evaluation"]
    budget = evaluation["budget"]
    score = evaluation["score"]

    st.markdown('<div class="tp-section">Your travel intelligence dashboard</div>', unsafe_allow_html=True)

    st.markdown(
        f"""
        <div class="tp-card" style="margin-bottom:1rem;">
            <div class="tp-kicker">{plan.destination}</div>
            <h2 style="margin:0;color:#f7f8fb;">{plan.title if hasattr(plan, 'title') else f'{plan.destination} trip plan'}</h2>
            <div class="tp-muted" style="margin-top:0.35rem;">{plan.start_date} · {plan.duration_days} days · {plan.travelers} traveler(s) · {plan.travel_style.title()} style</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # -------------------------------------------------------------------------
    # End-to-end journey
    # -------------------------------------------------------------------------
    outbound = plan.outbound_journey
    return_journey = plan.return_journey

    outbound_legs = list(outbound.legs or [])
    return_legs = list(return_journey.legs or [])

    outbound_ok = bool(
        outbound_legs
        and locations_match(outbound_legs[0].from_location, plan.origin)
        and locations_match(outbound_legs[-1].to_location, plan.destination)
    )

    return_ok = bool(
        return_legs
        and locations_match(return_legs[0].from_location, plan.destination)
        and locations_match(return_legs[-1].to_location, plan.origin)
    )

    st.markdown(
        '<div class="tp-section">🧭 End-to-end journey</div>',
        unsafe_allow_html=True,
    )

    journey_cols = st.columns(2)

    def render_journey_card(label: str, emoji: str, journey, legs, route_ok: bool) -> None:
        status_text = "✅ Route confirmed" if route_ok else "⚠️ Route needs review"
        status_class = "" if route_ok else "tp-status-warning"

        st.markdown(
            f"""
            <div class="tp-card" style="height:100%;">
                <div class="tp-kicker">{emoji} {label}</div>
                <h3 style="margin:.2rem 0 .7rem;color:#f7f8fb;">
                    {html_escape(journey.route_name)}
                </h3>
                <div class="tp-status {status_class}" style="display:inline-block;margin-bottom:.55rem;">
                    {status_text}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if not legs:
            st.warning("No journey legs were generated for this direction.")
            return

        for index, leg in enumerate(legs):
            st.markdown(
                f"""
                <div style="padding:.55rem .15rem;">
                    <div style="font-weight:750;color:#f7f8fb;">
                        {html_escape(leg.from_location)}
                        <span style="opacity:.45;"> → </span>
                        {html_escape(leg.to_location)}
                    </div>
                    <div class="tp-small">
                        {html_escape(str(leg.mode).title())}
                        · {html_escape(str(leg.departure_time))}
                        → {html_escape(str(leg.arrival_time))}
                        · {duration_text(leg.duration_minutes)}
                        · {money(leg.estimated_cost_per_person, plan.currency)}/person
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if index < len(legs) - 1:
                st.markdown(
                    '<div style="text-align:center;opacity:.3;margin:.05rem 0;">↓</div>',
                    unsafe_allow_html=True,
                )

        st.markdown(
            f"""
            <div style="border-top:1px solid rgba(255,255,255,.08);margin-top:.4rem;padding-top:.7rem;">
                <div class="tp-small">Total journey time</div>
                <div style="font-size:1.1rem;font-weight:800;color:#f7f8fb;">
                    {duration_text(journey.total_duration_minutes)}
                </div>
                <div class="tp-small" style="margin-top:.35rem;">Estimated transport cost</div>
                <div style="font-size:1.1rem;font-weight:800;color:#f7f8fb;">
                    {money(journey.total_estimated_cost_per_person, plan.currency)}/person
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with journey_cols[0]:
        render_journey_card("OUTBOUND", "📤", outbound, outbound_legs, outbound_ok)

    with journey_cols[1]:
        render_journey_card("RETURN", "📥", return_journey, return_legs, return_ok)

    route_note = (
        "✅ Starting point → destination → starting point"
        if outbound_ok and return_ok
        else "⚠️ Review the route endpoints shown above."
    )
    st.markdown(
        f"""
        <div class="tp-card" style="margin-top:.8rem;">
            <div style="font-weight:750;color:#f7f8fb;">🗺️ Complete route</div>
            <div style="font-size:1.05rem;font-weight:750;margin-top:.35rem;color:#f7f8fb;">
                {html_escape(plan.origin)}
                <span style="opacity:.45;"> → </span>
                {html_escape(plan.destination)}
                <span style="opacity:.45;"> → </span>
                {html_escape(plan.origin)}
            </div>
            <div class="tp-small" style="margin-top:.45rem;">{route_note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    metrics = st.columns(4)
    with metrics[0]:
        status = budget.get("budget_status", "unknown")
        status_text = status.replace("_", " ").title()
        status_class = ""
        if status == "near_budget":
            status_class = "tp-status-warning"
        elif status == "over_budget":
            status_class = "tp-status-danger"
        render_metric("Total estimated cost", money(budget["total_cost"], plan.currency), f"{money(budget['per_person_cost'], plan.currency)} per person", status_text, status_class)
    with metrics[1]:
        render_metric("Trip quality", f"{score['overall_score']}/100", score["overall_grade"], score["overall_grade"])
    with metrics[2]:
        render_metric("Preference match", percent(score["preference_match_percent"]), "Selected interests", "AI preference coverage")
    with metrics[3]:
        utilization = budget.get("budget_utilization_percent")
        render_metric("Budget usage", percent(utilization), "Deterministic calculation", "On track" if utilization is not None and utilization <= 100 else "Over budget", "" if utilization is not None and utilization <= 100 else "tp-status-danger")

    upper = st.columns([1.1, 1.2])
    with upper[0]:
        st.markdown('<div class="tp-section">Why this itinerary?</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="tp-callout">{plan.summary}</div>', unsafe_allow_html=True)
        if score["explanations"]:
            for explanation in score["explanations"][:4]:
                st.markdown(f"- {explanation}")

    with upper[1]:
        st.markdown('<div class="tp-section">Quality breakdown</div>', unsafe_allow_html=True)
        breakdown = [
            ("Preference match", score["preference_match_percent"]),
            ("Budget adherence", score["budget_adherence_percent"]),
            ("Completeness", score["completeness_percent"]),
            ("Duration compliance", score["duration_compliance_percent"]),
            ("Day balance", score["day_balance_percent"]),
        ]
        for label, value in breakdown:
            st.markdown(
                f"<div class='tp-mini'><b>{label}</b> · {float(value):.1f}%</div>"
                f"<div class='tp-bar'><div style='width:{min(100, max(0, float(value)))}%'></div></div>",
                unsafe_allow_html=True,
            )

    st.markdown('<div class="tp-section">Budget intelligence</div>', unsafe_allow_html=True)
    budget_cols = st.columns(5)
    budget_items = [
        ("Transport", budget["transport_cost"]),
        ("Accommodation", budget["accommodation_cost"]),
        ("Food", budget["food_cost"]),
        ("Activities", budget["activity_cost"]),
        ("Buffer", budget["buffer_cost"]),
    ]
    total = max(1.0, float(budget["total_cost"]))
    for col, (label, value) in zip(budget_cols, budget_items):
        with col:
            ratio = min(100, max(0, float(value) / total * 100))
            st.markdown(
                f"""
                <div class="tp-card">
                    <div class="tp-metric-label">{label}</div>
                    <div class="tp-metric-value" style="font-size:1.3rem;">{money(value, plan.currency)}</div>
                    <div class="tp-bar"><div style="width:{ratio:.1f}%"></div></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    execution = result.get("execution", optimize_trip_execution(plan))
    timeline = result.get("timeline", analyze_trip_timeline(plan))

    repair = result.get("schedule_repair", {})
    if repair.get("changed") and repair.get("score_delta", 0) > 0:
        before_score = float(repair.get("before", {}).get("execution_score", 0))
        after_score = float(repair.get("after", {}).get("execution_score", 0))
        score_delta = float(repair.get("score_delta", 0))

        st.markdown('<div class="tp-section">✨ Automatic schedule optimization</div>', unsafe_allow_html=True)
        st.markdown(
            f"""
            <div class="tp-card" style="margin-bottom:1rem;">
                <div class="tp-metric-label">The planner repaired clear timing issues automatically</div>
                <div class="tp-metric-value">{before_score:.1f}/100 → {after_score:.1f}/100</div>
                <div class="tp-small">
                    {repair.get('repair_count', 0)} timing adjustment(s) ·
                    execution score change: +{score_delta:.1f}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        for item in repair.get("repairs", [])[:6]:
            st.markdown(
                f"<div class='tp-callout'>✅ {html_escape(item)}</div>",
                unsafe_allow_html=True,
            )
        st.markdown(
            "<div class='tp-small' style='margin-top:.45rem;'>"
            "The optimized itinerary preserves activities and adjusts timing only when the deterministic checks show a clear scheduling benefit."
            "</div>",
            unsafe_allow_html=True,
        )

    st.markdown('<div class="tp-section">🧭 Practical execution</div>', unsafe_allow_html=True)

    execution_score = float(execution.get("execution_score", 0))
    readiness = str(execution.get("execution_readiness", "unknown")).replace("_", " ").title()
    status = "✅" if execution_score >= 90 else ("⚠️" if execution_score >= 75 else "🚨")

    st.markdown(
        f"""
        <div class="tp-card" style="margin-bottom:1rem;">
            <div class="tp-metric-label">Execution readiness</div>
            <div class="tp-metric-value">{status} {html_escape(readiness)} · {execution_score:.1f}/100</div>
            <div class="tp-small">
                Internal consistency check for journey timing, local movement,
                meal coverage, workload, and return buffers.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    ex = st.columns(4)
    with ex[0]:
        render_metric("Total travel", execution.get("total_travel_text", "—"), "Outbound + local + return")
    with ex[1]:
        render_metric("Activity time", duration_text(execution.get("total_activity_minutes", 0)), "Destination activities")
    with ex[2]:
        render_metric("Local movement", duration_text(execution.get("total_local_travel_minutes", 0)), "Within destination")
    with ex[3]:
        render_metric("Avg daily workload", execution.get("average_daily_workload_text", "—"), "Activity + local movement")

    buffers = st.columns(2)
    arrival_buffer = execution.get("arrival_buffer_minutes")
    return_buffer = execution.get("return_buffer_minutes")
    with buffers[0]:
        if arrival_buffer is None:
            arrival_status, arrival_class = "Unknown", "tp-status-warning"
        elif arrival_buffer < 60:
            arrival_status, arrival_class = "Review", "tp-status-warning"
        elif arrival_buffer < 120:
            arrival_status, arrival_class = "Acceptable", "tp-status-warning"
        else:
            arrival_status, arrival_class = "Healthy", ""

        render_metric(
            "Arrival buffer",
            duration_text(arrival_buffer) if arrival_buffer is not None else "—",
            "Estimated arrival → first activity",
            arrival_status,
            arrival_class,
        )
    with buffers[1]:
        if return_buffer is None:
            return_status, return_class = "Unknown", "tp-status-warning"
        elif return_buffer < 90:
            return_status, return_class = "Review", "tp-status-warning"
        elif return_buffer > 8 * 60:
            return_status, return_class = "Large free-time window", "tp-status-warning"
        else:
            return_status, return_class = "Healthy", ""

        render_metric(
            "Return buffer",
            duration_text(return_buffer) if return_buffer is not None else "—",
            "Final activity → return departure",
            return_status,
            return_class,
        )

    if execution.get("warnings"):
        st.markdown('<div class="tp-section">⚠️ Planner checks</div>', unsafe_allow_html=True)
        for warning in execution["warnings"][:6]:
            st.warning(warning)
    else:
        st.success("✅ The itinerary passed the current practical execution checks.")

    st.markdown('<div class="tp-section">🧭 Visual travel timeline</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="tp-callout">🟣 Activity · 🔵 Transport · 🟢 Meal · '
        'Times and fares are estimates unless verified through a live provider. Very large buffers are shown as free-time windows rather than scored as a scheduling fault.</div>',
        unsafe_allow_html=True,
    )

    for day_info in timeline.get("days", []):
        load = next(
            (item for item in execution.get("day_summaries", [])
             if item.get("day_number") == day_info.get("day_number")),
            {},
        )
        load_status = str(load.get("load_status", "balanced")).lower()
        load_icon = "🟢" if load_status in {"light", "balanced"} else ("🟡" if load_status == "busy" else "🔴")

        st.markdown(
            f"""
            <div class="tp-card" style="margin-top:.8rem;">
                <div style="display:flex;justify-content:space-between;gap:.6rem;align-items:center;">
                    <div>
                        <div class="tp-metric-label">DAY {day_info.get('day_number')}</div>
                        <div style="font-weight:800;font-size:1.15rem;color:#f5f7fb;">
                            {html_escape(day_info.get('title','Day'))}
                        </div>
                    </div>
                    <div class="tp-status">{load_icon} {html_escape(load_status.title())}</div>
                </div>
                <div class="tp-small" style="margin-top:.35rem;">
                    {html_escape(load.get('workload_text', '—'))} active workload ·
                    {load.get('transport_segment_count', 0)} local transfer(s)
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        for event in day_info.get("timeline", []):
            if event["type"] == "activity":
                icon = "🟣"
                dot_class = "tp-timeline-activity"
            elif event["type"] == "transport":
                icon = "🔵"
                dot_class = "tp-timeline-transport"
            else:
                icon = "🟢"
                dot_class = "tp-timeline-meal"

            if event.get("start") != "Flexible":
                event_time = f"{event.get('start', '')} → {event.get('end', '')}"
            else:
                event_time = "Flexible"

            meta = html_escape(str(event.get("category", "")).title())
            if event.get("duration_minutes") is not None:
                meta += f" · {html_escape(duration_text(event['duration_minutes']))}"
            if event.get("cost") is not None:
                meta += f" · {html_escape(money(event['cost'], plan.currency))}"

            st.markdown(
                f"""
                <div class="tp-timeline-row">
                    <div class="tp-timeline-dot {dot_class}">{icon}</div>
                    <div class="tp-timeline-content">
                        <div class="tp-activity-time">{html_escape(event_time)}</div>
                        <div class="tp-activity-name">{html_escape(event.get('title',''))}</div>
                        <div class="tp-small">{meta}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown('<div class="tp-section">📅 Detailed day-by-day itinerary</div>', unsafe_allow_html=True)
    for day in plan.daily_itinerary:
        activities_html = ""
        for activity in day.activities:
            activities_html += f"""
            <div class="tp-activity">
                <div class="tp-activity-time">{html_escape(activity.time)} · {html_escape(activity.category.upper())}</div>
                <div class="tp-activity-name">{html_escape(activity.name)}</div>
                <div class="tp-activity-desc">{html_escape(activity.description)}</div>
                <div class="tp-small">{activity.duration_minutes} min · {money(activity.estimated_cost, plan.currency)}</div>
            </div>
            """

        # Render the main day card first. Keeping the nested sections in
        # separate Streamlit markdown calls avoids raw HTML being displayed.
        st.markdown(
            f"""
            <div class="tp-day">
                <div class="tp-day-head">
                    <span class="tp-day-number">DAY {html_escape(day.day_number)}</span>
                    <span class="tp-day-title">{html_escape(day.title)}</span>
                </div>
                <div class="tp-day-focus">{html_escape(day.focus)}</div>
                {activities_html}
            </div>
            """,
            unsafe_allow_html=True,
        )

        if day.meals:
            st.markdown(
                '<div class="tp-card" style="margin-top:.7rem;">'
                '<div class="tp-metric-label">🍽️ MEALS</div>',
                unsafe_allow_html=True,
            )

            for meal in day.meals:
                st.markdown(
                    f"""
                    <div class="tp-mini" style="margin-top:.55rem;">
                        <b>{html_escape(meal.meal_type.title())}:</b>
                        {html_escape(meal.suggestion)}
                        · {money(meal.estimated_cost, plan.currency)}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown("</div>", unsafe_allow_html=True)

        if day.transport:
            st.markdown(
                '<div class="tp-card" style="margin-top:.7rem;">'
                '<div class="tp-metric-label">🚆 TRANSPORT</div>',
                unsafe_allow_html=True,
            )

            for seg in day.transport:
                st.markdown(
                    f"""
                    <div class="tp-mini" style="margin-top:.55rem;">
                        <b>{html_escape(seg.from_location)} → {html_escape(seg.to_location)}</b>
                        · {html_escape(seg.mode)}
                        · {seg.duration_minutes} min
                        · {money(seg.estimated_cost, plan.currency)}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown("</div>", unsafe_allow_html=True)

        st.markdown(
            f"""
            <div class="tp-mini" style="margin-top:.7rem;">
                <b style="color:#e8ebf2;">Estimated day cost:</b>
                <span>{money(day.daily_estimated_cost, plan.currency)}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if day.tips:
            st.markdown(
                '<div class="tp-card" style="margin-top:.7rem;">'
                '<div class="tp-metric-label">💡 TRAVEL TIPS</div>',
                unsafe_allow_html=True,
            )

            for tip in day.tips:
                st.markdown(
                    f"""
                    <div class="tp-small" style="margin-top:.55rem;">
                        💡 {html_escape(tip)}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown("</div>", unsafe_allow_html=True)

    lower = st.columns(2)
    with lower[0]:
        st.markdown('<div class="tp-section">⭐ Trip highlights</div>', unsafe_allow_html=True)
        st.markdown("\n".join(f"- {highlight}" for highlight in plan.highlights))
    with lower[1]:
        st.markdown('<div class="tp-section">🛡️ Safety & packing</div>', unsafe_allow_html=True)
        if plan.safety_tips:
            st.markdown("**Safety**")
            st.markdown("\n".join(f"- {html_escape(tip)}" for tip in plan.safety_tips))
        if plan.packing_tips:
            st.markdown("**Packing**")
            st.markdown("\n".join(f"- {html_escape(tip)}" for tip in plan.packing_tips))

    st.markdown('<div class="tp-section">📄 Export your complete trip</div>', unsafe_allow_html=True)
    try:
        pdf_bytes = trip_to_pdf(plan, evaluation, execution, timeline)
        st.download_button(
            "⬇ Download Complete Travel Plan (PDF)",
            data=pdf_bytes,
            file_name=f"{plan.origin.lower().replace(' ', '-')}-to-{plan.destination.lower().replace(' ', '-')}-travel-plan.pdf",
            mime="application/pdf",
        )
    except RuntimeError as exc:
        st.warning(str(exc))

