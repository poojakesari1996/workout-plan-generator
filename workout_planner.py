"""Core logic for generating workout plans via the Groq API."""

import os
from dataclasses import dataclass

from groq import Groq

GROQ_MODEL = "openai/gpt-oss-120b"

VALID_GOALS = {"Build muscle", "Lose fat", "General fitness", "Improve endurance"}
VALID_LEVELS = {"Beginner", "Intermediate", "Advanced"}
VALID_EQUIPMENT = {"No equipment", "Home dumbbells", "Full gym"}


@dataclass
class WorkoutInputs:
    """Structured inputs collected from the Streamlit form."""

    goal: str
    experience_level: str
    days_per_week: int
    equipment: str
    limitations: str = ""


class WorkoutPlanError(Exception):
    """Raised when inputs are invalid or the plan cannot be generated."""


def validate_inputs(inputs: WorkoutInputs) -> None:
    """Validate structured inputs, raising WorkoutPlanError with a friendly message."""
    if inputs.goal not in VALID_GOALS:
        raise WorkoutPlanError("Please select a valid fitness goal.")
    if inputs.experience_level not in VALID_LEVELS:
        raise WorkoutPlanError("Please select a valid experience level.")
    if inputs.equipment not in VALID_EQUIPMENT:
        raise WorkoutPlanError("Please select a valid equipment option.")
    if not isinstance(inputs.days_per_week, int) or not (1 <= inputs.days_per_week <= 7):
        raise WorkoutPlanError("Days available per week must be between 1 and 7.")


def build_prompt(inputs: WorkoutInputs) -> str:
    """Construct a detailed, constraint-aware prompt for the LLM."""
    limitations = inputs.limitations.strip()
    limitations_block = (
        f'The user has reported the following injuries/limitations: "{limitations}". '
        "You MUST design around these — avoid or modify any exercise that could aggravate them, "
        "and suggest safer alternatives where relevant."
        if limitations
        else "The user has not reported any injuries or limitations."
    )

    return f"""You are an experienced, certified personal trainer creating a personalized weekly workout plan.

USER PROFILE
- Fitness goal: {inputs.goal}
- Experience level: {inputs.experience_level}
- Days available per week: {inputs.days_per_week}
- Equipment access: {inputs.equipment}
- Injuries/limitations: {limitations_block}

INSTRUCTIONS
1. Create a plan covering exactly {inputs.days_per_week} training day(s) per week — do not add extra days
   and do not merge days together. If {inputs.days_per_week} is low, prioritize the most effective
   compound/full-body work rather than cramming in isolation exercises.
2. Only prescribe exercises that are actually doable with the stated equipment ("{inputs.equipment}").
   Never assume access to equipment the user doesn't have.
3. If limitations were reported, actively avoid movements that conflict with them and swap in safe
   alternatives. Briefly note the substitution reasoning inline where relevant.
4. Tailor volume and intensity to the experience level ({inputs.experience_level}) and goal
   ({inputs.goal}) — e.g. rep ranges, rest periods, and exercise complexity should differ between a
   beginner and an advanced lifter, and between a fat-loss and a muscle-building focus.
5. Format the output in clean Markdown, structured strictly as:
   ## Day 1: <focus area>
   - Exercise — sets x reps (rest, brief form/intensity cue)
   ... repeat for each exercise, then each day.
   Add a short "Warm-up" and "Cool-down" line per day.
6. After all days, add a one-paragraph "Notes" section with general progression guidance
   (e.g. when to increase weight/reps).
7. Stay strictly within a fitness-coaching scope: no medical claims, no diagnosing, no nutrition/
   supplement prescriptions. Do not present yourself as a medical professional.
8. {"Since the user reported an injury/limitation, end the plan with a short disclaimer recommending they consult a doctor or physical therapist before starting, especially for the affected area." if limitations else "End with a brief one-line general safety reminder (e.g. proper form over heavy weight, stop if sharp pain occurs)."}

Produce only the plan itself — no preamble, no restating the instructions.
"""


def generate_workout_plan(inputs: WorkoutInputs, api_key: str | None = None) -> str:
    """
    Validate inputs, build a prompt, and call the Groq API to generate a workout plan.

    Args:
        inputs: Structured user inputs (goal, level, days, equipment, limitations).
        api_key: Optional Groq API key; falls back to the GROQ_API_KEY env var.

    Returns:
        The generated workout plan as a Markdown-formatted string.

    Raises:
        WorkoutPlanError: On invalid input, API failure, or an empty/malformed response.
    """
    validate_inputs(inputs)

    key = api_key or os.environ.get("GROQ_API_KEY")
    if not key:
        raise WorkoutPlanError(
            "No Groq API key found. Set GROQ_API_KEY in your environment or .env file."
        )

    prompt = build_prompt(inputs)

    try:
        client = Groq(api_key=key)
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a certified personal trainer who writes clear, safe, "
                        "well-structured workout plans and strictly follows the user's constraints."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            max_tokens=2000,
        )
    except Exception as exc:
        raise WorkoutPlanError(
            f"Couldn't reach the Groq API right now. Please check your API key, network "
            f"connection, or rate limits, and try again. (Details: {exc})"
        ) from exc

    try:
        plan = response.choices[0].message.content
    except (AttributeError, IndexError, KeyError) as exc:
        raise WorkoutPlanError(
            "The API returned an unexpected response format. Please try again."
        ) from exc

    if not plan or not plan.strip():
        raise WorkoutPlanError("The model returned an empty plan. Please try again.")

    return plan.strip()
