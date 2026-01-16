"""Profile setup page for FitCoach AI."""

import streamlit as st
from datetime import datetime


def render_profile_page():
    """Render the profile setup page."""
    st.markdown("## Profile Setup")
    st.markdown("Tell us about yourself so we can create personalized workouts.")
    st.markdown("---")

    # Get existing profile or create new
    existing_profile = st.session_state.get("user_profile") or {}

    with st.form("profile_form"):
        # Basic Info
        st.markdown("### Basic Information")
        col1, col2 = st.columns(2)

        with col1:
            display_name = st.text_input(
                "Name",
                value=existing_profile.get("display_name", ""),
                placeholder="Enter your name"
            )
            age = st.number_input(
                "Age",
                min_value=13,
                max_value=100,
                value=existing_profile.get("fitness_data", {}).get("age", 30)
            )
            email = st.text_input(
                "Email",
                value=existing_profile.get("email", ""),
                placeholder="your@email.com"
            )

        with col2:
            weight = st.number_input(
                "Weight (kg)",
                min_value=30.0,
                max_value=250.0,
                value=float(existing_profile.get("fitness_data", {}).get("weight_kg", 70.0)),
                step=0.5
            )
            height = st.number_input(
                "Height (cm)",
                min_value=100,
                max_value=250,
                value=existing_profile.get("fitness_data", {}).get("height_cm", 170)
            )

        # Fitness Info
        st.markdown("### Fitness Information")
        col1, col2 = st.columns(2)

        with col1:
            fitness_level = st.selectbox(
                "Fitness Level",
                options=["beginner", "intermediate", "advanced"],
                index=["beginner", "intermediate", "advanced"].index(
                    existing_profile.get("fitness_data", {}).get("fitness_level", "beginner")
                )
            )
            primary_goal = st.selectbox(
                "Primary Goal",
                options=[
                    "strength",
                    "hypertrophy",
                    "weight_loss",
                    "endurance",
                    "general_fitness",
                    "athletic_performance"
                ],
                format_func=lambda x: x.replace("_", " ").title()
            )

        with col2:
            days_per_week = st.slider(
                "Training Days per Week",
                min_value=1,
                max_value=7,
                value=existing_profile.get("preferences", {}).get("days_per_week", 3)
            )
            session_duration = st.slider(
                "Session Duration (minutes)",
                min_value=15,
                max_value=120,
                value=existing_profile.get("preferences", {}).get("session_duration_minutes", 45),
                step=5
            )

        # Equipment
        st.markdown("### Available Equipment")
        equipment_options = [
            ("bodyweight", "Bodyweight Only"),
            ("dumbbells", "Dumbbells"),
            ("barbell", "Barbell"),
            ("kettlebells", "Kettlebells"),
            ("resistance_bands", "Resistance Bands"),
            ("pull_up_bar", "Pull-up Bar"),
            ("bench", "Bench"),
            ("cable_machine", "Cable Machine"),
            ("full_gym", "Full Gym Access"),
        ]

        existing_equipment = existing_profile.get("preferences", {}).get(
            "equipment_available", ["bodyweight"]
        )

        equipment_cols = st.columns(3)
        selected_equipment = []

        for i, (value, label) in enumerate(equipment_options):
            col_idx = i % 3
            with equipment_cols[col_idx]:
                if st.checkbox(label, value=value in existing_equipment, key=f"equip_{value}"):
                    selected_equipment.append(value)

        # Injuries and Limitations
        st.markdown("### Injuries & Limitations")
        st.markdown("*Help us keep you safe by noting any injuries or areas of concern.*")

        injury_areas = [
            "shoulder", "lower_back", "knee", "wrist", "elbow", "hip", "neck", "ankle"
        ]

        existing_injuries = existing_profile.get("fitness_data", {}).get("injuries", [])
        existing_injury_parts = [inj.get("body_part", "") for inj in existing_injuries]

        injury_cols = st.columns(4)
        selected_injuries = []

        for i, area in enumerate(injury_areas):
            col_idx = i % 4
            with injury_cols[col_idx]:
                if st.checkbox(
                    area.replace("_", " ").title(),
                    value=area in existing_injury_parts,
                    key=f"injury_{area}"
                ):
                    selected_injuries.append(area)

        injury_notes = st.text_area(
            "Additional notes about injuries (optional)",
            value="",
            placeholder="Any specific details about your injuries or limitations..."
        )

        # Medical conditions note
        st.markdown("### Medical Notes")
        st.warning(
            "FitCoach AI does not provide medical advice. "
            "Always consult a healthcare professional before starting a new exercise program."
        )
        medical_notes = st.text_area(
            "Any conditions we should be aware of? (optional)",
            value="",
            placeholder="General notes only - no diagnosis or medical advice will be provided"
        )

        # Submit
        st.markdown("---")
        submitted = st.form_submit_button("Save Profile", use_container_width=True)

        if submitted:
            if not display_name:
                st.error("Please enter your name.")
            elif not email:
                st.error("Please enter your email.")
            elif not selected_equipment:
                st.error("Please select at least one equipment option.")
            else:
                # Build profile
                profile = {
                    "id": existing_profile.get("id", f"user_{datetime.now().timestamp()}"),
                    "email": email,
                    "display_name": display_name,
                    "fitness_data": {
                        "age": age,
                        "weight_kg": weight,
                        "height_cm": height,
                        "fitness_level": fitness_level,
                        "primary_goal": primary_goal,
                        "secondary_goals": [],
                        "injuries": [
                            {"body_part": area, "severity": "moderate", "notes": injury_notes}
                            for area in selected_injuries
                        ],
                        "medical_conditions": [medical_notes] if medical_notes else [],
                    },
                    "preferences": {
                        "equipment_available": selected_equipment,
                        "days_per_week": days_per_week,
                        "session_duration_minutes": session_duration,
                        "excluded_exercises": [],
                    },
                    "created_at": existing_profile.get("created_at", datetime.now().isoformat()),
                    "updated_at": datetime.now().isoformat(),
                }

                st.session_state.user_profile = profile
                st.success("Profile saved successfully!")
                st.balloons()

    # Profile summary
    if st.session_state.user_profile:
        st.markdown("---")
        st.markdown("### Current Profile Summary")

        profile = st.session_state.user_profile
        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("**Basic Info**")
            st.write(f"Name: {profile.get('display_name')}")
            st.write(f"Age: {profile.get('fitness_data', {}).get('age')}")
            st.write(f"Weight: {profile.get('fitness_data', {}).get('weight_kg')} kg")

        with col2:
            st.markdown("**Fitness Goals**")
            st.write(f"Level: {profile.get('fitness_data', {}).get('fitness_level', '').title()}")
            st.write(f"Goal: {profile.get('fitness_data', {}).get('primary_goal', '').replace('_', ' ').title()}")
            st.write(f"Days/week: {profile.get('preferences', {}).get('days_per_week')}")

        with col3:
            st.markdown("**Equipment**")
            equipment = profile.get("preferences", {}).get("equipment_available", [])
            for equip in equipment[:4]:
                st.write(f"- {equip.replace('_', ' ').title()}")
            if len(equipment) > 4:
                st.write(f"- +{len(equipment) - 4} more")

        injuries = profile.get("fitness_data", {}).get("injuries", [])
        if injuries:
            st.markdown("**Noted Injuries:**")
            injury_list = [inj.get("body_part", "").replace("_", " ").title() for inj in injuries]
            st.write(", ".join(injury_list))
