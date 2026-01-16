"""Workout history page for FitCoach AI."""

import streamlit as st
from datetime import datetime, timedelta
import random


def generate_demo_history():
    """Generate demo workout history."""
    workout_types = ["Full Body", "Upper Body", "Lower Body", "Push", "Pull", "Core"]
    history = []

    for i in range(14):
        if random.random() > 0.35:  # 65% chance of workout
            date = datetime.now() - timedelta(days=i)
            workout_type = random.choice(workout_types)
            duration = random.randint(30, 60)
            exercises = random.randint(4, 8)

            history.append({
                "id": f"workout_{i}",
                "date": date.strftime("%Y-%m-%d"),
                "day": date.strftime("%A"),
                "name": f"{workout_type} Workout",
                "focus": workout_type.lower().replace(" ", "_"),
                "duration": duration,
                "exercises": exercises,
                "sets": exercises * random.randint(3, 4),
                "status": "completed" if random.random() > 0.1 else "skipped",
                "rating": random.randint(3, 5),
                "difficulty": random.choice(["Just Right", "Slightly Hard", "Slightly Easy"]),
                "safety_score": round(random.uniform(0.85, 0.98), 2),
                "exercise_list": [
                    {"name": "Squats", "sets": 3, "reps": 10, "completed": True},
                    {"name": "Push-ups", "sets": 3, "reps": 12, "completed": True},
                    {"name": "Rows", "sets": 3, "reps": 10, "completed": True},
                    {"name": "Lunges", "sets": 3, "reps": 10, "completed": random.random() > 0.2},
                    {"name": "Plank", "sets": 3, "reps": "30s", "completed": True},
                ],
            })

    return history


def render_history_page():
    """Render the workout history page."""
    st.markdown("## Workout History")
    st.markdown("Review your past workouts and track your journey.")
    st.markdown("---")

    # Check for profile
    if not st.session_state.get("user_profile"):
        st.warning("Please set up your profile first.")
        if st.button("Go to Profile Setup"):
            st.session_state.page = "profile"
            st.rerun()
        return

    # Generate demo history
    history = generate_demo_history()

    # Filters
    col1, col2, col3 = st.columns(3)

    with col1:
        date_range = st.selectbox(
            "Time Period",
            ["Last 7 days", "Last 14 days", "Last 30 days", "All time"]
        )

    with col2:
        focus_filter = st.selectbox(
            "Workout Focus",
            ["All", "Full Body", "Upper Body", "Lower Body", "Push", "Pull", "Core"]
        )

    with col3:
        status_filter = st.selectbox(
            "Status",
            ["All", "Completed", "Skipped"]
        )

    # Filter history
    filtered_history = history

    if focus_filter != "All":
        filtered_history = [
            w for w in filtered_history
            if w["focus"] == focus_filter.lower().replace(" ", "_")
        ]

    if status_filter != "All":
        filtered_history = [
            w for w in filtered_history
            if w["status"] == status_filter.lower()
        ]

    # Summary stats
    st.markdown("---")
    col1, col2, col3, col4 = st.columns(4)

    completed_workouts = [w for w in filtered_history if w["status"] == "completed"]

    with col1:
        st.metric("Total Workouts", len(filtered_history))
    with col2:
        st.metric("Completed", len(completed_workouts))
    with col3:
        total_duration = sum(w["duration"] for w in completed_workouts)
        st.metric("Total Time", f"{total_duration} min")
    with col4:
        avg_rating = (
            sum(w["rating"] for w in completed_workouts) / len(completed_workouts)
            if completed_workouts else 0
        )
        st.metric("Avg Rating", f"{avg_rating:.1f}/5")

    # Workout list
    st.markdown("---")
    st.markdown("### Workout Sessions")

    if not filtered_history:
        st.info("No workouts found matching your filters.")
        return

    for workout in filtered_history:
        status_icon = "[Done]" if workout["status"] == "completed" else "[Skipped]"

        with st.expander(
            f"{status_icon} **{workout['name']}** - {workout['date']} ({workout['day']})",
            expanded=False
        ):
            col1, col2, col3 = st.columns(3)

            with col1:
                st.markdown("**Overview**")
                st.write(f"Duration: {workout['duration']} minutes")
                st.write(f"Exercises: {workout['exercises']}")
                st.write(f"Total Sets: {workout['sets']}")

            with col2:
                st.markdown("**Performance**")
                st.write(f"Status: {workout['status'].title()}")
                if workout["status"] == "completed":
                    stars = "*" * workout["rating"]
                    st.write(f"Rating: {stars} ({workout['rating']}/5)")
                    st.write(f"Difficulty: {workout['difficulty']}")

            with col3:
                st.markdown("**Safety**")
                safety_score = workout["safety_score"]
                if safety_score >= 0.9:
                    st.success(f"Safety Score: {safety_score:.0%}")
                elif safety_score >= 0.8:
                    st.warning(f"Safety Score: {safety_score:.0%}")
                else:
                    st.error(f"Safety Score: {safety_score:.0%}")

            # Exercise breakdown
            if workout["status"] == "completed":
                st.markdown("---")
                st.markdown("**Exercise Breakdown:**")

                for ex in workout["exercise_list"]:
                    ex_status = "[x]" if ex["completed"] else "[ ]"
                    st.write(f"{ex_status} {ex['name']}: {ex['sets']} sets x {ex['reps']} reps")

                # Action buttons
                col1, col2, col3 = st.columns(3)
                with col1:
                    if st.button("Repeat Workout", key=f"repeat_{workout['id']}"):
                        st.info("Workout will be regenerated with your current profile!")
                with col2:
                    if st.button("View Feedback", key=f"feedback_{workout['id']}"):
                        st.info(f"Rating: {workout['rating']}/5, Difficulty: {workout['difficulty']}")
                with col3:
                    if st.button("Delete", key=f"delete_{workout['id']}"):
                        st.warning("Workout deleted (demo mode)")

    # Calendar view toggle
    st.markdown("---")
    if st.checkbox("Show Calendar View"):
        st.markdown("### Calendar View")

        # Simple calendar representation
        st.markdown("**Last 2 Weeks:**")

        # Create a simple grid
        dates_with_workouts = {w["date"] for w in history if w["status"] == "completed"}

        calendar_html = "<div style='display: grid; grid-template-columns: repeat(7, 1fr); gap: 5px; text-align: center;'>"

        # Day headers
        for day in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]:
            calendar_html += f"<div style='font-weight: bold; padding: 5px;'>{day}</div>"

        # Last 14 days
        for i in range(13, -1, -1):
            date = datetime.now() - timedelta(days=i)
            date_str = date.strftime("%Y-%m-%d")
            day_num = date.day

            if date_str in dates_with_workouts:
                bg_color = "#28a745"
                text_color = "white"
            else:
                bg_color = "#f0f2f6"
                text_color = "black"

            calendar_html += f"""
            <div style='
                background-color: {bg_color};
                color: {text_color};
                padding: 10px;
                border-radius: 5px;
            '>{day_num}</div>
            """

        calendar_html += "</div>"

        st.markdown(calendar_html, unsafe_allow_html=True)

        st.markdown("*Green = Workout completed*")

    # Export option
    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        if st.button("Export History (CSV)", use_container_width=True):
            st.info("Export functionality - Coming soon!")

    with col2:
        if st.button("Generate Report", use_container_width=True):
            st.info("Report generation - Coming soon!")
