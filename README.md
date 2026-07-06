# CivicPulse - Community Voice AI ◆

Community Voice AI is a smart civic grievance triage system that uses Gemini AI with Structured Outputs (Function Calling) to automatically categorize, prioritize, and route community complaints to correct departments, draft responses, and estimate resolution times.

The system features:
- **FastAPI Backend**: Handles complaint ingestion (`POST /complaints`), custom priority-based queue retrieval (`GET /complaints`), and status updates (`PATCH /complaints/{id}/status`).
- **Streamlit Frontend Dashboard**: Interactive Light/Dark themed dashboard showing KPI counts, grievance submission forms, category distribution (Matplotlib donut chart), and a priority queue with status selectors.
- **Resilient AI Pipeline**: Implements exponential backoff retry logic for Gemini API calls, with a robust rule-based keyword classifier fallback if the API is offline.
- **Mock Database Seeding**: Pre-populates the database with 15 realistic community complaints on first launch.

---

## Technical Stack
- **Backend**: FastAPI + SQLite
- **Frontend**: Streamlit + Matplotlib
- **AI/ML**: Google GenAI SDK (`google-genai` using `gemini-2.5-flash`)
- **Testing**: PyTest

---

## Getting Started

### 1. Prerequisites
- **Python 3.10+** (tested on Python 3.14.5)
- A **Gemini API Key** (optional, fallback keyword classifier is used if not provided)

### 2. Installation & Setup
Clone or navigate to the project directory:
```bash
cd community-voice-ai
```

Initialize a virtual environment and install the dependencies:
```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# On Windows (Command Prompt):
.\.venv\Scripts\activate.bat
# On macOS/Linux:
source .venv/bin/activate

# Install requirements
pip install -r requirements.txt
```

### 3. Environment Variables
Create a `.env` file from the example:
```bash
copy .env.example .env
```
Open `.env` and configure your API key:
```env
GEMINI_API_KEY=AIzaSy...your_actual_key_here
API_URL=http://localhost:8000
```

---

## Running the Application

To run the application, you will need two terminal sessions (both with the virtual environment activated).

### Step A: Start the FastAPI Backend
```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```
On startup, FastAPI will automatically initialize the database (`complaints.db`) and seed it with 15 diverse sample complaints if it is empty.

### Step B: Start the Streamlit Dashboard
In another terminal session:
```bash
streamlit run app.py
```
This will open the dashboard in your default browser (usually at `http://localhost:8501`).

---

## Running Unit Tests

The test suite validates database sorting, patch updates, and the fallback keyword classifier with over 5 distinct test scenarios. It mocks all external Gemini API calls.

To run tests:
```bash
python -m pytest test_app.py -v
```
