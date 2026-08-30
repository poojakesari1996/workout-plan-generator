# Workout Plan Generator

A single-page Streamlit app that generates a personalized weekly workout plan using an LLM via the Groq API.

## Features

- Structured inputs: fitness goal, experience level, days/week, equipment access, optional injuries/limitations
- Prompt engineered to respect constraints (equipment, days, injuries), return a day-by-day structured plan, and stay within a safe fitness-coaching scope (no medical claims, disclaimer when injuries are reported)
- Friendly error handling for invalid inputs, API failures, and empty/malformed responses
- Regenerate button for a new variation
- Plan persisted in `st.session_state` across reruns
- Download the plan as `.md`

## Setup

1. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and add your [Groq API key](https://console.groq.com/keys):
   ```
   cp .env.example .env
   ```
3. Run the app:
   ```
   streamlit run app.py
   ```

## Project structure

- `app.py` — Streamlit UI
- `workout_planner.py` — input validation, prompt construction, and the Groq API call (`generate_workout_plan`)
