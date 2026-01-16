"""Progress tracking page for FitCoach AI."""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import random


def generate_demo_progress_data():
    """Generate demo progress data for visualization."""
    # Generate 30 days of sample data
    dates = [(datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(30, 0, -1)]

    # Workout data
    workouts_data = []
    for i, date in enumerate(dates):
        if random.random() > 0.3:  # 70% chance of workout
            workouts_data.append({
                "date": date,
                "duration": random.randint(30, 60),
                "exercises": random.randint(4, 8),
                "total_sets": random.randint(15, 25),
                "avg_rpe": round(random.uniform(6, 8.5), 1),
                "rating": random.randint(3, 5),
            })

    # Weekly aggregates
    weeks = []
    for week in range(4):
        weeks.append({
            "week": f"Week {week + 1}",
            "workouts": random.randint(3, 5),
            "total_duration": random.randint(120, 240),
            "avg_rating": round(random.uniform(3.5, 4.8), 1),
        })

    # Exercise progression
    exercises = [
        {"name": "Squat", "week1": 60, "week2": 65, "week3": 67.5, "week4": 70},
        {"name": "Bench Press", "week1": 50, "week2": 52.5, "week3": 55, "week4": 55},
        {"name": "Deadlift", "week1": 80, "week2": 85, "week3": 90, "week4": 95},
        {"name": "Rows", "week1": 40, "week2": 42.5, "week3": 45, "week4": 47.5},
    ]

    return {
        "workouts": workouts_data,
        "weekly": weeks,
        "exercises": exercises,
    }


def render_progress_page():
    """Render the progress tracking page."""
    st.markdown("## Progress Tracking")
    st.markdown("Track your fitness journey and see your improvements over time.")
    st.markdown("---")

    # Check for profile
    if not st.session_state.get("user_profile"):
        st.warning("Please set up your profile first to track progress.")
        if st.button("Go to Profile Setup"):
            st.session_state.page = "profile"
            st.rerun()
        return

    # Generate demo data
    data = generate_demo_progress_data()

    # Summary metrics
    st.markdown("### This Week's Summary")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Workouts Completed",
            f"{data['weekly'][-1]['workouts']}/5",
            delta="+1 from last week"
        )
    with col2:
        st.metric(
            "Total Training Time",
            f"{data['weekly'][-1]['total_duration']} min",
            delta="+30 min"
        )
    with col3:
        st.metric(
            "Average Rating",
            f"{data['weekly'][-1]['avg_rating']}/5",
            delta="+0.3"
        )
    with col4:
        adherence = (data['weekly'][-1]['workouts'] / 5) * 100
        st.metric(
            "Adherence Rate",
            f"{adherence:.0f}%",
            delta="+10%"
        )

    st.markdown("---")

    # Charts
    tab1, tab2, tab3 = st.tabs(["Weekly Overview", "Exercise Progress", "Detailed Stats"])

    with tab1:
        st.markdown("### Weekly Training Volume")

        # Weekly workouts chart
        df_weekly = pd.DataFrame(data["weekly"])
        fig = px.bar(
            df_weekly,
            x="week",
            y="workouts",
            title="Workouts per Week",
            color_discrete_sequence=["#1f77b4"]
        )
        fig.update_layout(
            xaxis_title="Week",
            yaxis_title="Number of Workouts",
            showlegend=False
        )
        st.plotly_chart(fig, use_container_width=True)

        # Training duration trend
        st.markdown("### Training Duration Trend")
        df_workouts = pd.DataFrame(data["workouts"])
        if not df_workouts.empty:
            fig2 = px.line(
                df_workouts,
                x="date",
                y="duration",
                title="Session Duration Over Time",
                markers=True
            )
            fig2.update_layout(
                xaxis_title="Date",
                yaxis_title="Duration (minutes)"
            )
            st.plotly_chart(fig2, use_container_width=True)

    with tab2:
        st.markdown("### Exercise Progression")
        st.markdown("Track your strength gains on key exercises.")

        # Exercise selection
        exercise_names = [ex["name"] for ex in data["exercises"]]
        selected_exercise = st.selectbox("Select Exercise", exercise_names)

        # Get data for selected exercise
        exercise_data = next(
            (ex for ex in data["exercises"] if ex["name"] == selected_exercise),
            data["exercises"][0]
        )

        # Create progression chart
        weeks = ["Week 1", "Week 2", "Week 3", "Week 4"]
        weights = [
            exercise_data["week1"],
            exercise_data["week2"],
            exercise_data["week3"],
            exercise_data["week4"],
        ]

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=weeks,
            y=weights,
            mode="lines+markers",
            name=selected_exercise,
            line=dict(width=3),
            marker=dict(size=10)
        ))
        fig.update_layout(
            title=f"{selected_exercise} Weight Progression",
            xaxis_title="Week",
            yaxis_title="Weight (kg)",
        )
        st.plotly_chart(fig, use_container_width=True)

        # Progress summary
        start_weight = exercise_data["week1"]
        end_weight = exercise_data["week4"]
        increase = end_weight - start_weight
        percent_increase = (increase / start_weight) * 100

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Starting Weight", f"{start_weight} kg")
        with col2:
            st.metric("Current Weight", f"{end_weight} kg")
        with col3:
            st.metric(
                "Total Increase",
                f"+{increase} kg",
                delta=f"+{percent_increase:.1f}%"
            )

        # All exercises comparison
        st.markdown("### All Exercises - 4-Week Progress")

        df_exercises = pd.DataFrame(data["exercises"])
        df_long = df_exercises.melt(
            id_vars=["name"],
            value_vars=["week1", "week2", "week3", "week4"],
            var_name="week",
            value_name="weight"
        )
        df_long["week"] = df_long["week"].str.replace("week", "Week ")

        fig = px.line(
            df_long,
            x="week",
            y="weight",
            color="name",
            title="Exercise Progression Comparison",
            markers=True
        )
        fig.update_layout(
            xaxis_title="Week",
            yaxis_title="Weight (kg)",
            legend_title="Exercise"
        )
        st.plotly_chart(fig, use_container_width=True)

    with tab3:
        st.markdown("### Detailed Statistics")

        if data["workouts"]:
            df = pd.DataFrame(data["workouts"])

            col1, col2 = st.columns(2)

            with col1:
                st.markdown("#### Training Metrics")
                st.write(f"**Total Workouts:** {len(df)}")
                st.write(f"**Total Duration:** {df['duration'].sum()} minutes")
                st.write(f"**Average Duration:** {df['duration'].mean():.0f} minutes")
                st.write(f"**Total Sets:** {df['total_sets'].sum()}")
                st.write(f"**Average Sets/Workout:** {df['total_sets'].mean():.0f}")

            with col2:
                st.markdown("#### Performance Metrics")
                st.write(f"**Average RPE:** {df['avg_rpe'].mean():.1f}/10")
                st.write(f"**Average Rating:** {df['rating'].mean():.1f}/5")
                st.write(f"**Highest RPE Session:** {df['avg_rpe'].max()}")
                st.write(f"**Longest Session:** {df['duration'].max()} min")

            # Rating distribution
            st.markdown("#### Workout Rating Distribution")
            fig = px.histogram(
                df,
                x="rating",
                nbins=5,
                title="How You Rated Your Workouts"
            )
            fig.update_layout(
                xaxis_title="Rating",
                yaxis_title="Count",
                bargap=0.1
            )
            st.plotly_chart(fig, use_container_width=True)

            # RPE trend
            st.markdown("#### RPE (Perceived Effort) Trend")
            fig = px.scatter(
                df,
                x="date",
                y="avg_rpe",
                title="Workout Intensity Over Time",
                trendline="lowess"
            )
            fig.update_layout(
                xaxis_title="Date",
                yaxis_title="Average RPE"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Complete more workouts to see detailed statistics!")

    # Achievements
    st.markdown("---")
    st.markdown("### Achievements")

    achievement_cols = st.columns(4)

    achievements = [
        ("5-Day Streak", "Completed 5 workouts in a row"),
        ("Getting Stronger", "Increased weight on 3+ exercises"),
        ("Time Warrior", "Logged 200+ minutes this month"),
        ("Consistency King", "80%+ adherence rate"),
    ]

    for i, (title, desc) in enumerate(achievements):
        with achievement_cols[i]:
            st.markdown(f"""
            <div style="text-align: center; padding: 1rem; background-color: #f0f2f6; border-radius: 10px;">
                <div style="font-weight: bold;">{title}</div>
                <div style="font-size: 0.8rem; color: #666;">{desc}</div>
            </div>
            """, unsafe_allow_html=True)

    # Recommendations
    st.markdown("---")
    st.markdown("### AI Recommendations")

    recommendations = [
        "Your squat is progressing well! Consider adding pause squats for additional stimulus.",
        "Bench press has stalled slightly - try adding volume or variation exercises.",
        "Great consistency this week! Consider a light deload next week for recovery.",
        "Your RPE has been consistently high - make sure you're getting enough rest.",
    ]

    for rec in recommendations:
        st.info(f"Tip: {rec}")
