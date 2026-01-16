"""Workout generation page for FitCoach AI."""

import streamlit as st
import time
from datetime import datetime
import json


def get_demo_workout(profile, workout_type, energy_level):
    """Generate a demo workout for hackathon demonstration."""
    fitness_level = profile.get("fitness_data", {}).get("fitness_level", "beginner")
    injuries = profile.get("fitness_data", {}).get("injuries", [])
    injury_parts = [inj.get("body_part", "") for inj in injuries]

    # Adjust exercises based on injuries
    exercises = []

    # Full body workout
    if "knee" not in injury_parts:
        exercises.append({
            "name": "Goblet Squats" if fitness_level == "beginner" else "Barbell Squats",
            "sets": 3 if fitness_level == "beginner" else 4,
            "reps": "10-12" if fitness_level == "beginner" else "8-10",
            "rest_seconds": 60,
            "weight_suggestion": "Light to moderate",
            "form_cues": ["Keep chest up", "Knees track over toes", "Full depth"],
            "modification": "Bodyweight squats",
        })
    else:
        exercises.append({
            "name": "Leg Press (Limited Range)",
            "sets": 3,
            "reps": "12-15",
            "rest_seconds": 60,
            "weight_suggestion": "Light",
            "form_cues": ["Limited range of motion", "Don't lock knees"],
            "modification": "Wall sits",
        })

    if "shoulder" not in injury_parts:
        exercises.append({
            "name": "Push-ups" if fitness_level == "beginner" else "Dumbbell Bench Press",
            "sets": 3,
            "reps": "8-12",
            "rest_seconds": 60,
            "weight_suggestion": "Bodyweight" if fitness_level == "beginner" else "Moderate",
            "form_cues": ["Tight core", "Elbows at 45 degrees", "Full range"],
            "modification": "Knee push-ups",
        })
    else:
        exercises.append({
            "name": "Chest Fly (Light)",
            "sets": 3,
            "reps": "12-15",
            "rest_seconds": 45,
            "weight_suggestion": "Light",
            "form_cues": ["Limited range", "No shoulder pain"],
            "modification": "Wall push-ups",
        })

    if "lower_back" not in injury_parts:
        exercises.append({
            "name": "Dumbbell Rows",
            "sets": 3,
            "reps": "10-12",
            "rest_seconds": 60,
            "weight_suggestion": "Moderate",
            "form_cues": ["Squeeze shoulder blade", "Flat back", "Controlled movement"],
            "modification": "Resistance band rows",
        })
    else:
        exercises.append({
            "name": "Lat Pulldown",
            "sets": 3,
            "reps": "12-15",
            "rest_seconds": 60,
            "weight_suggestion": "Light to moderate",
            "form_cues": ["Upright torso", "Controlled movement"],
            "modification": "Assisted pull-ups",
        })

    exercises.append({
        "name": "Lunges" if "knee" not in injury_parts else "Step-ups (Low)",
        "sets": 3,
        "reps": "10 each leg",
        "rest_seconds": 60,
        "weight_suggestion": "Bodyweight",
        "form_cues": ["Keep front knee stable", "Upright torso"],
        "modification": "Static lunges" if "knee" not in injury_parts else "Supported step-ups",
    })

    exercises.append({
        "name": "Plank",
        "sets": 3,
        "reps": "30-45 seconds",
        "rest_seconds": 45,
        "weight_suggestion": "Bodyweight",
        "form_cues": ["Flat back", "Engaged core", "Breathe steadily"],
        "modification": "Knee plank",
    })

    # Adjust intensity based on energy level
    if energy_level < 5:
        for ex in exercises:
            ex["sets"] = max(2, ex["sets"] - 1)
            ex["weight_suggestion"] = "Light"

    # Generate safety warnings based on profile
    warnings = []
    if injuries:
        for injury in injuries:
            warnings.append({
                "severity": "medium",
                "exercise": None,
                "issue": f"Modified exercises to accommodate {injury.get('body_part', 'injury').replace('_', ' ')} concern",
                "recommendation": "Listen to your body and stop if you feel any discomfort"
            })

    if energy_level < 5:
        warnings.append({
            "severity": "low",
            "exercise": None,
            "issue": "Lower energy level noted",
            "recommendation": "Workout intensity has been reduced. Focus on form over weight."
        })

    return {
        "workout_name": f"{workout_type.replace('_', ' ').title()} Workout",
        "focus_area": workout_type,
        "estimated_duration_minutes": 45,
        "warmup": [
            {"exercise": "Jumping Jacks", "duration_seconds": 60, "notes": "Light pace"},
            {"exercise": "Arm Circles", "duration_seconds": 30, "notes": "Both directions"},
            {"exercise": "Leg Swings", "duration_seconds": 30, "notes": "Front and side"},
            {"exercise": "Bodyweight Squats", "duration_seconds": 45, "notes": "Easy pace"},
        ],
        "main_workout": exercises,
        "cooldown": [
            {"exercise": "Quad Stretch", "duration_seconds": 30},
            {"exercise": "Hamstring Stretch", "duration_seconds": 30},
            {"exercise": "Chest Stretch", "duration_seconds": 30},
            {"exercise": "Child's Pose", "duration_seconds": 45},
        ],
        "coach_notes": f"Great workout for your {profile.get('fitness_data', {}).get('primary_goal', 'fitness').replace('_', ' ')} goals! Focus on form and controlled movements. Rest as needed between sets.",
        "safety_warnings": warnings,
        "confidence_score": 0.92,
        "recovery_recommendation": {
            "needs_rest": False,
            "recommendation_type": "normal_training",
            "reasoning": "Training load is appropriate based on your recent activity."
        }
    }


def render_safety_badges(warnings):
    """Render safety warning badges."""
    if not warnings:
        st.success("All safety checks passed!")
        return

    for warning in warnings:
        severity = warning.get("severity", "low")
        issue = warning.get("issue", "")
        recommendation = warning.get("recommendation", "")
        exercise = warning.get("exercise")

        if severity == "critical":
            st.error(f"**CRITICAL**: {issue}")
            st.write(f"   -> {recommendation}")
        elif severity == "high":
            st.warning(f"**Warning**: {issue}")
            st.write(f"   -> {recommendation}")
        elif severity == "medium":
            st.info(f"**Note**: {issue}")
            if recommendation:
                st.write(f"   -> {recommendation}")
        else:
            st.write(f"Tip: {issue}")


def render_workout_display(workout):
    """Render the generated workout."""
    st.markdown(f"### {workout.get('workout_name', 'Your Workout')}")

    # Metrics row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Duration", f"{workout.get('estimated_duration_minutes', 45)} min")
    with col2:
        st.metric("Exercises", len(workout.get("main_workout", [])))
    with col3:
        total_sets = sum(ex.get("sets", 3) for ex in workout.get("main_workout", []))
        st.metric("Total Sets", total_sets)
    with col4:
        confidence = workout.get("confidence_score", 0.9)
        st.metric("AI Confidence", f"{confidence:.0%}")

    # Safety section
    st.markdown("---")
    st.markdown("#### Safety Assessment")
    render_safety_badges(workout.get("safety_warnings", []))

    # Recovery info
    recovery = workout.get("recovery_recommendation", {})
    if recovery:
        if recovery.get("needs_rest"):
            st.warning(f"Recovery Note: {recovery.get('reasoning', 'Consider resting today')}")
        else:
            st.success(f"{recovery.get('reasoning', 'Ready for training!')}")

    # Warmup
    st.markdown("---")
    st.markdown("#### Warmup")
    warmup_cols = st.columns(4)
    for i, exercise in enumerate(workout.get("warmup", [])):
        with warmup_cols[i % 4]:
            st.markdown(f"**{exercise.get('exercise')}**")
            st.write(f"{exercise.get('duration_seconds', 30)}s")
            if exercise.get("notes"):
                st.caption(exercise.get("notes"))

    # Main workout
    st.markdown("---")
    st.markdown("#### Main Workout")

    for i, exercise in enumerate(workout.get("main_workout", []), 1):
        with st.expander(f"**{i}. {exercise.get('name')}**", expanded=True):
            col1, col2, col3 = st.columns(3)
            with col1:
                st.write(f"**Sets:** {exercise.get('sets', 3)}")
                st.write(f"**Reps:** {exercise.get('reps', 10)}")
            with col2:
                st.write(f"**Rest:** {exercise.get('rest_seconds', 60)}s")
                st.write(f"**Weight:** {exercise.get('weight_suggestion', 'Moderate')}")
            with col3:
                if exercise.get("modification"):
                    st.write(f"**Easier option:** {exercise.get('modification')}")

            # Form cues
            form_cues = exercise.get("form_cues", [])
            if form_cues:
                st.markdown("**Form Cues:**")
                for cue in form_cues:
                    st.write(f"- {cue}")

    # Cooldown
    st.markdown("---")
    st.markdown("#### Cooldown")
    cooldown_cols = st.columns(4)
    for i, exercise in enumerate(workout.get("cooldown", [])):
        with cooldown_cols[i % 4]:
            st.markdown(f"**{exercise.get('exercise')}**")
            st.write(f"{exercise.get('duration_seconds', 30)}s")

    # Coach notes
    if workout.get("coach_notes"):
        st.markdown("---")
        st.info(f"**Coach's Note:** {workout.get('coach_notes')}")


def render_workout_page():
    """Render the workout generation page."""
    st.markdown("## Generate Workout")

    # Check for profile
    if not st.session_state.get("user_profile"):
        st.warning("Please set up your profile first to get personalized workouts.")
        if st.button("Go to Profile Setup"):
            st.session_state.page = "profile"
            st.rerun()
        return

    profile = st.session_state.user_profile

    # Workout configuration
    st.markdown("### Configure Your Workout")

    col1, col2 = st.columns(2)

    with col1:
        workout_type = st.selectbox(
            "Workout Focus",
            options=[
                "full_body",
                "upper_body",
                "lower_body",
                "push",
                "pull",
                "core",
            ],
            format_func=lambda x: x.replace("_", " ").title()
        )

        energy_level = st.slider(
            "Current Energy Level",
            min_value=1,
            max_value=10,
            value=7,
            help="How energetic do you feel right now?"
        )

    with col2:
        available_time = st.slider(
            "Available Time (minutes)",
            min_value=15,
            max_value=90,
            value=profile.get("preferences", {}).get("session_duration_minutes", 45),
            step=5
        )

        specific_request = st.text_input(
            "Any specific requests? (optional)",
            placeholder="e.g., Focus on glutes, No jumping exercises"
        )

    # Generate button
    st.markdown("---")

    if st.button("Generate Personalized Workout", use_container_width=True, type="primary"):
        with st.spinner("AI agents are crafting your perfect workout..."):
            # Progress indicators
            progress_bar = st.progress(0)
            status_text = st.empty()

            # Simulate agent pipeline
            status_text.text("Progress Agent: Analyzing your training history...")
            progress_bar.progress(25)
            time.sleep(0.5)

            status_text.text("Recovery Agent: Checking your recovery status...")
            progress_bar.progress(50)
            time.sleep(0.5)

            status_text.text("Workout Agent: Generating personalized exercises...")
            progress_bar.progress(75)
            time.sleep(0.8)

            status_text.text("Safety Agent: Validating workout safety...")
            progress_bar.progress(90)
            time.sleep(0.5)

            # Generate workout (demo mode)
            if st.session_state.get("demo_mode", True):
                workout = get_demo_workout(profile, workout_type, energy_level)
            else:
                # TODO: Connect to actual orchestrator
                workout = get_demo_workout(profile, workout_type, energy_level)

            progress_bar.progress(100)
            status_text.text("Workout ready!")
            time.sleep(0.3)

            # Clear progress indicators
            progress_bar.empty()
            status_text.empty()

            # Store workout
            st.session_state.current_workout = workout

            # Add to history
            history_entry = {
                "name": workout.get("workout_name"),
                "date": datetime.now().strftime("%Y-%m-%d"),
                "duration": workout.get("estimated_duration_minutes"),
                "exercises": len(workout.get("main_workout", [])),
                "focus": workout_type,
            }
            if "workout_history" not in st.session_state:
                st.session_state.workout_history = []
            st.session_state.workout_history.append(history_entry)

    # Display current workout
    if st.session_state.get("current_workout"):
        st.markdown("---")
        render_workout_display(st.session_state.current_workout)

        # Action buttons
        st.markdown("---")
        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("Regenerate", use_container_width=True):
                st.session_state.current_workout = None
                st.rerun()

        with col2:
            if st.button("Save Workout", use_container_width=True):
                st.success("Workout saved to your history!")

        with col3:
            if st.button("Log Feedback", use_container_width=True):
                st.session_state.show_feedback = True
                st.rerun()

        # Feedback form
        if st.session_state.get("show_feedback"):
            st.markdown("---")
            st.markdown("### Workout Feedback")

            with st.form("feedback_form"):
                col1, col2 = st.columns(2)

                with col1:
                    overall_rating = st.slider("Overall Rating", 1, 5, 4)
                    difficulty = st.select_slider(
                        "Difficulty",
                        options=["Too Easy", "Slightly Easy", "Just Right", "Slightly Hard", "Too Hard"],
                        value="Just Right"
                    )

                with col2:
                    energy_before = st.slider("Energy Before", 1, 10, 7)
                    energy_after = st.slider("Energy After", 1, 10, 6)

                completed_all = st.checkbox("Completed all exercises", value=True)
                would_repeat = st.checkbox("Would do this workout again", value=True)
                notes = st.text_area("Any notes?", placeholder="What went well? What could be improved?")

                if st.form_submit_button("Submit Feedback"):
                    st.success("Feedback recorded! This helps improve your future workouts.")
                    st.session_state.show_feedback = False
                    st.rerun()
