"""Streamlit UI for the Workout Plan Generator."""

import os

import streamlit as st
from dotenv import load_dotenv

from workout_planner import (
    VALID_EQUIPMENT,
    VALID_GOALS,
    VALID_LEVELS,
    WorkoutInputs,
    WorkoutPlanError,
    generate_workout_plan,
)

load_dotenv()

st.set_page_config(page_title="Workout Plan Generator", page_icon="🏋️", layout="centered")

if "plan" not in st.session_state:
    st.session_state.plan = None
if "last_inputs" not in st.session_state:
    st.session_state.last_inputs = None

st.title("🏋️ Workout Plan Generator")
st.caption("Tell it about yourself, get a personalized weekly plan — powered by Groq.")

with st.form("inputs_form"):
    col1, col2 = st.columns(2)
    with col1:
        goal = st.selectbox("Fitness goal", options=sorted(VALID_GOALS))
        experience_level = st.selectbox("Experience level", options=["Beginner", "Intermediate", "Advanced"])
    with col2:
        days_per_week = st.slider("Days available per week", min_value=1, max_value=7, value=3)
        equipment = st.selectbox("Equipment access", options=["No equipment", "Home dumbbells", "Full gym"])

    limitations = st.text_area(
        "Injuries or limitations (optional)",
        placeholder='e.g. "bad knees", "no overhead pressing", "lower back pain"',
    )

    submitted = st.form_submit_button("Generate Plan", use_container_width=True)

if submitted:
    api_key = os.environ.get("GROQ_API_KEY")
    inputs = WorkoutInputs(
        goal=goal,
        experience_level=experience_level,
        days_per_week=days_per_week,
        equipment=equipment,
        limitations=limitations,
    )
    with st.spinner("Building your plan..."):
        try:
            plan = generate_workout_plan(inputs, api_key=api_key)
            st.session_state.plan = plan
            st.session_state.last_inputs = inputs
        except WorkoutPlanError as e:
            st.session_state.plan = None
            st.error(str(e))
        except Exception:
            st.session_state.plan = None
            st.error("Something unexpected went wrong. Please try again.")

if st.session_state.plan:
    st.divider()
    st.subheader("Your Weekly Plan")
    st.markdown(st.session_state.plan)

    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔁 Regenerate", use_container_width=True):
            with st.spinner("Generating a new variation..."):
                try:
                    api_key = os.environ.get("GROQ_API_KEY")
                    new_plan = generate_workout_plan(st.session_state.last_inputs, api_key=api_key)
                    st.session_state.plan = new_plan
                    st.rerun()
                except WorkoutPlanError as e:
                    st.error(str(e))
                except Exception:
                    st.error("Something unexpected went wrong. Please try again.")
    with col2:
        st.download_button(
            "⬇️ Download as .md",
            data=st.session_state.plan,
            file_name="workout_plan.md",
            mime="text/markdown",
            use_container_width=True,
        )
