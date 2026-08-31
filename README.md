# ✈️ AI Travel Planner

## 🌐 Live Demo

**App:** https://advance-ai-travel-planner.streamlit.app/

**Repository:** https://github.com/abhigandesri13/AI-Travel-Planner

> **Plan smarter. Travel better. Spend wisely.**

An AI-powered travel planning application built with Streamlit that converts a traveller's requirements into a complete, structured and practical trip plan — from **starting point to destination and back again**.

The project combines a **multi-provider AI gateway** with deterministic Python modules for validation, budgeting, quality evaluation, timeline analysis, and automatic schedule repair.

---

## 🌍 Project Overview

The traveller provides:

- Starting point
- Destination
- Travel date
- Trip duration
- Number of travellers
- Budget level and maximum budget
- Interests
- Preferred transport
- Accommodation type
- Travel style
- Food preference
- Activity pace

The application generates an end-to-end itinerary and then independently checks whether the proposed plan is practical.

```text
User Requirements
       ↓
AI Provider Gateway
       ↓
Groq Primary / Gemini Fallback
       ↓
Structured TripPlan
       ↓
Pydantic Validation
       ↓
Budget Evaluation
       ↓
Quality Evaluation
       ↓
Timeline Analysis
       ↓
Automatic Schedule Repair
       ↓
Practical Execution Check
       ↓
Premium Streamlit Dashboard
       ↓
Complete PDF Travel Plan
```

---

## ✨ Key Features

### 🤖 Multi-Provider AI Gateway

The project uses a provider-fallback architecture:

```text
🥇 Groq
   Primary provider
        ↓
   if unavailable
        ↓
🥈 Gemini
   Fallback provider
```

Current development configuration:

```text
Groq model:   openai/gpt-oss-120b
Gemini model: gemini-3.6-flash
```

The provider layer is isolated from the application logic, so the rest of the planning system works with one common `TripPlan` contract.

---

### 🧩 Structured AI Output

The AI does not return only free-form text.

It generates a structured travel plan containing:

- Origin and destination
- Outbound journey
- Accommodation
- Daily itinerary
- Activities
- Meals
- Local transport
- Return journey
- Estimated costs
- Safety tips
- Packing tips
- Planning notes

The result is validated with Pydantic before it is accepted by the application.

---

### ✅ Deterministic Validation

AI-generated content is treated as a proposed plan rather than blindly trusted output.

The validation layer checks important constraints such as:

- Starting point is present
- Destination is present
- Requested duration is respected
- Required trip fields exist
- Outbound journey reaches the destination
- Return journey reaches the starting point
- Structured AI response is valid

---

### 💰 Budget Intelligence

The budget engine calculates estimated:

- Outbound transport
- Return transport
- Local transport
- Accommodation
- Food
- Activities
- Contingency/buffer

It also calculates:

- Total estimated trip cost
- Per-person cost
- Budget utilization
- Budget status

Example:

```text
Transport       ₹6,800
Accommodation   ₹4,800
Food            ₹3,600
Activities      ₹1,600
Buffer            ₹840
----------------------
Total          ₹17,640
```

> Prices are estimates generated from the itinerary unless verified with a live external provider.

---

### 📊 Trip Quality Evaluation

This is not a conventional supervised machine-learning problem, so the project does not claim a model "accuracy" percentage.

Instead, the planner evaluates itinerary quality using multiple dimensions:

| Metric | What it measures |
|---|---|
| Preference Match | Coverage of requested interests and preferences |
| Budget Adherence | Whether estimated spending fits the supplied budget |
| Completeness | Whether required planning components are present |
| Duration Compliance | Whether requested trip duration is respected |
| Day Balance | Distribution of activity workload across days |
| Overall Quality Score | Aggregate itinerary quality indicator |

Scores vary depending on the generated itinerary and user requirements.

---

### 🧭 Practical Execution Optimizer

The generated trip is checked independently for real-world practicality.

The optimizer analyzes:

- Total travel time
- Activity time
- Local movement time
- Average daily workload
- Arrival buffer
- Return buffer
- Route continuity
- Meal coverage
- Schedule conflicts

Daily workload is classified as:

```text
Light
Balanced
Busy
Overloaded
```

---

### 🕒 Calendar-Aware Timeline Engine

The timeline layer models the trip as an execution sequence:

```text
Outbound arrival
      ↓
First destination activity
      ↓
Activity sequence
      ↓
Local movement
      ↓
Meals / breaks
      ↓
Final activity
      ↓
Return departure
```

It detects:

- Overlapping activities
- Schedule gaps
- Arrival-buffer problems
- Return-buffer problems
- Timeline conflicts

The implementation supports date-aware journey calculations so overnight journeys are not treated as simple same-day clock subtraction.

---

### ✨ Automatic Schedule Repair

When the planner identifies a clear timing problem, the application can attempt a conservative deterministic repair.

Examples:

```text
Overlapping activities
        ↓
Shift later activity forward

Insufficient arrival buffer
        ↓
Move Day 1 activities later

Insufficient return buffer
        ↓
Move final-day activities earlier
```

The repaired plan is evaluated again.

The application uses the repaired itinerary only when it improves the deterministic execution score.

A development test demonstrated:

```text
Before execution score: 57.5
After execution score:  92.5

Improvement: +35.0
Overlaps after repair: 0
```

This is a verified test example, not a universal performance guarantee.

---

## 🖥️ Premium Streamlit Dashboard

The frontend is designed as a travel workspace rather than a basic form.

It includes:

- Premium dark interface
- Starting point and destination inputs
- Trip overview
- Budget intelligence
- Quality breakdown
- Practical execution score
- Arrival and return buffers
- Visual travel timeline
- Daily workload
- Planner warnings
- Automatic optimization information
- Safety and packing guidance
- PDF export

---

## 📄 Complete PDF Export

The application produces a readable PDF containing:

- Trip overview
- Origin → destination → origin journey
- Outbound transport
- Return transport
- Accommodation
- Budget breakdown
- Day-by-day timeline
- Practical execution status
- Warnings
- Recommendations
- Safety tips
- Packing tips

The user-facing export is intended to be a **PDF travel document**, rather than raw JSON or Markdown downloads.

---

## 🏗️ System Architecture

```text
                           ┌─────────────────────┐
                           │        USER         │
                           │ Trip Requirements   │
                           └──────────┬──────────┘
                                      │
                                      ▼
                           ┌─────────────────────┐
                           │   AI Provider       │
                           │      Gateway        │
                           └──────────┬──────────┘
                                      │
                         ┌────────────┴────────────┐
                         │                         │
                         ▼                         ▼
                  ┌──────────────┐          ┌──────────────┐
                  │     GROQ     │          │    GEMINI    │
                  │   PRIMARY    │          │   FALLBACK   │
                  └──────┬───────┘          └──────┬───────┘
                         └────────────┬─────────────┘
                                      ▼
                           ┌─────────────────────┐
                           │ Structured TripPlan │
                           └──────────┬──────────┘
                                      ▼
                           ┌─────────────────────┐
                           │ Pydantic Validation │
                           └──────────┬──────────┘
                                      ▼
        ┌─────────────────────────────┼─────────────────────────────┐
        │                             │                             │
        ▼                             ▼                             ▼
┌───────────────┐             ┌───────────────┐             ┌───────────────┐
│ Budget Engine │             │ Scoring Engine │             │ Timeline Engine│
└───────┬───────┘             └───────┬───────┘             └──────┬────────┘
        └─────────────────────────────┼─────────────────────────────┘
                                      ▼
                           ┌──────────────────────┐
                           │ Schedule Repair       │
                           │ + Execution Analysis  │
                           └──────────┬───────────┘
                                      ▼
                           ┌──────────────────────┐
                           │ Streamlit Dashboard  │
                           └──────────┬───────────┘
                                      ▼
                           ┌──────────────────────┐
                           │ Complete PDF Export  │
                           └──────────────────────┘
```

---

## 🧰 Technology Stack

### Frontend
- Streamlit
- HTML/CSS styling inside Streamlit

### Backend / Application Logic
- Python 3
- Pydantic
- Deterministic validation
- Budget calculation
- Itinerary evaluation
- Timeline analysis
- Schedule optimization

### AI
- Groq API
- Google Gemini API

### Document Generation
- ReportLab

### Development
- Git
- GitHub
- PowerShell
- Python virtual environment

---

## 📁 Project Structure

```text
AI-Travel-Planner/
│
├── app.py
├── ai_client.py
├── config.py
├── planner.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── core/
│   ├── __init__.py
│   ├── schemas.py
│   ├── validators.py
│   ├── budget_engine.py
│   ├── scoring_engine.py
│   ├── trip_optimizer.py
│   ├── timeline_engine.py
│   └── schedule_repair.py
│
└── tests/
    ├── __init__.py
    ├── test_ai_gateway.py
    ├── test_backend.py
    ├── test_e2e_backend.py
    ├── test_evaluation.py
    ├── test_groq_structured.py
    ├── test_journey_schedule.py
    ├── test_schedule_repair.py
    ├── test_timeline_engine.py
    └── test_trip_optimizer.py
```

### Module responsibilities

| File | Responsibility |
|---|---|
| `app.py` | Streamlit UI, dashboard, user workflow, PDF export |
| `ai_client.py` | Multi-provider AI gateway and structured generation |
| `config.py` | Provider configuration and secret handling |
| `planner.py` | Prompt construction, input normalization and planning evaluation |
| `core/schemas.py` | Pydantic travel-plan models |
| `core/validators.py` | Structural and trip-constraint validation |
| `core/budget_engine.py` | Deterministic budget calculations |
| `core/scoring_engine.py` | Itinerary quality metrics |
| `core/trip_optimizer.py` | Practical execution analysis |
| `core/timeline_engine.py` | Calendar-aware timeline analysis |
| `core/schedule_repair.py` | Deterministic automatic timing repair |
| `tests/` | Regression and component tests |

---

## 🚀 Installation

### 1. Clone the repository

```bash
git clone https://github.com/abhigandesri13/AI-Travel-Planner.git
cd AI-Travel-Planner
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure API providers

Recommended environment configuration:

```text
AI_PROVIDER=groq

GROQ_API_KEY=your_groq_key
GROQ_MODEL=openai/gpt-oss-120b

GEMINI_API_KEY=your_gemini_key
GEMINI_MODEL=gemini-3.6-flash
```

`AI_PROVIDER` can be configured as:

```text
groq
gemini
auto
```

The intended production configuration is Groq-first with Gemini fallback.

### 5. Run the application

```powershell
streamlit run app.py
```

---

## ☁️ Streamlit Deployment

The project is designed to run on Streamlit.

Configure secrets in Streamlit Cloud rather than committing API keys to GitHub.

Example secrets:

```toml
AI_PROVIDER = "groq"

GROQ_API_KEY = "your_groq_key"
GROQ_MODEL = "openai/gpt-oss-120b"

GEMINI_API_KEY = "your_gemini_key"
GEMINI_MODEL = "gemini-3.6-flash"
```

The repository excludes:

```text
.env
.env.*
.streamlit/secrets.toml
```

through `.gitignore`.

---

## 🧪 Testing

Run tests from the project root:

```powershell
python -m tests.test_trip_optimizer
python -m tests.test_timeline_engine
python -m tests.test_schedule_repair
python -m tests.test_journey_schedule
python -m tests.test_evaluation
```

Backend tests that require a real AI provider:

```powershell
python -m tests.test_backend
python -m tests.test_e2e_backend
python -m tests.test_groq_structured
```

These provider-backed tests can consume API quota, so they should be run selectively.

### Full syntax check

```powershell
python -m compileall app.py ai_client.py config.py planner.py core tests
```

---

## 📈 Evaluation Metrics

This is an itinerary-generation and deterministic planning system, not a conventional image/text classifier.

Therefore, a single model "accuracy" value is not the appropriate primary metric.

### Preference Match

Measures how well user-selected interests and preferences are represented in the itinerary.

### Budget Adherence

Measures whether estimated spending remains within the supplied budget.

### Completeness

Checks whether required travel-planning components are present.

### Duration Compliance

Measures adherence to the requested trip duration.

### Day Balance

Measures how evenly itinerary workload is distributed across destination days.

### Overall Quality Score

Aggregates the itinerary-quality metrics into a single score used for comparison and reporting.

### Execution Score

Measures practical executability using deterministic checks including:

- Journey coverage
- Activity conflicts
- Arrival buffer
- Return buffer
- Daily workload
- Local movement
- Meal planning

---

## 🔐 API and Security Notes

Never commit API keys to GitHub.

Use:

- Environment variables locally
- Streamlit secrets in Streamlit Cloud

Free/on-demand API limits can change over time. A valid key does not imply unlimited or permanently free access.

This project does not claim that AI-generated travel prices, schedules or availability are live data.

---

## ⚠️ Current Limitations

The current version is an AI-assisted planning application, not a live booking platform.

It does not guarantee:

- Real-time train/bus/flight schedules
- Live traffic conditions
- Live hotel availability
- Live hotel prices
- Real-time attraction availability
- Live weather
- Live ticket inventory

Generated transport times, prices and availability-related information should therefore be treated as estimates until independently verified.

---

## 🔮 Future Enhancements

Potential future versions can add:

- Live map and routing APIs
- Weather integration
- Live transport schedules
- Hotel and flight availability
- Real-time price comparison
- Interactive destination maps
- Booking deep links
- Saved user trips
- Trip history
- Disruption-aware re-planning
- Mobile/PWA experience

These should be introduced as a dedicated live-data layer so AI-generated estimates remain distinguishable from externally verified information.

---

## 🎯 Example Workflow

```text
1. Enter starting point
2. Enter destination
3. Select travel date
4. Select trip duration
5. Enter travelers and budget
6. Select interests and preferences
7. Generate itinerary
8. AI gateway selects Groq or fallback Gemini
9. Structured TripPlan is validated
10. Budget is calculated
11. Quality is evaluated
12. Timeline is analyzed
13. Clear timing conflicts are repaired automatically
14. Execution score is recalculated
15. Optimized itinerary is displayed
16. Complete travel PDF is generated
```

---

## 💡 What Makes This Project Different

The application is not simply:

```text
User → LLM → Text response
```

Instead:

```text
User
 ↓
Generative AI
 ↓
Structured TripPlan
 ↓
Validation
 ↓
Deterministic Budgeting
 ↓
Quality Evaluation
 ↓
Timeline Analysis
 ↓
Automatic Repair
 ↓
Practical Execution Check
 ↓
Dashboard + PDF
```

The AI handles **personalized itinerary generation**, while deterministic Python modules provide the **control layer** for validation, budgeting, scoring and schedule optimization.

This separation improves transparency, testability and maintainability.

---

## 🧑‍💻 Interview Explanation

A concise technical explanation:

> **The AI Travel Planner is a Streamlit application that uses a multi-provider AI gateway to generate a structured travel plan from origin to destination and back. The LLM handles personalization and itinerary generation, while deterministic Python modules validate the generated plan, calculate the budget, score itinerary quality, analyze timeline feasibility, and automatically repair clear scheduling conflicts. The final optimized plan is presented through a premium dashboard and exported as a PDF travel document.**

---

## 👤 Author

**Abhilash Gandesri**

GitHub: https://github.com/abhigandesri13

Live App: https://advance-ai-travel-planner.streamlit.app/

---

## 📄 License

Add the license you intend to use for the repository.
