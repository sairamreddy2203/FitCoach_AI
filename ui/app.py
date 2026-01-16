"""Main Streamlit application for FitCoach AI."""

import streamlit as st
from datetime import datetime

# Page config must be first Streamlit command
st.set_page_config(
    page_title="FitCoach AI",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1rem;
        color: #666;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        border-radius: 10px;
        padding: 1rem;
        margin: 0.5rem 0;
    }
    .safety-badge-safe {
        background-color: #28a745;
        color: white;
        padding: 0.25rem 0.5rem;
        border-radius: 4px;
        font-size: 0.8rem;
    }
    .safety-badge-warning {
        background-color: #ffc107;
        color: black;
        padding: 0.25rem 0.5rem;
        border-radius: 4px;
        font-size: 0.8rem;
    }
    .safety-badge-danger {
        background-color: #dc3545;
        color: white;
        padding: 0.25rem 0.5rem;
        border-radius: 4px;
        font-size: 0.8rem;
    }
    .stButton > button {
        width: 100%;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initialize session state variables."""
    defaults = {
        "user_profile": None,
        "current_workout": None,
        "workout_history": [],
        "page": "home",
        "demo_mode": True,  # For hackathon demo
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def render_sidebar():
    """Render the sidebar navigation."""
    with st.sidebar:
        st.markdown("### FitCoach AI")
        st.markdown("---")

        # User info
        if st.session_state.user_profile:
            user = st.session_state.user_profile
            st.markdown(f"**{user.get('display_name', 'User')}**")
            st.markdown(f"Goal: {user.get('fitness_data', {}).get('primary_goal', 'Not set')}")
            st.markdown("---")

        # Navigation
        st.markdown("### Navigation")

        if st.button("Home", use_container_width=True):
            st.session_state.page = "home"
            st.rerun()

        if st.button("Profile Setup", use_container_width=True):
            st.session_state.page = "profile"
            st.rerun()

        if st.button("Generate Workout", use_container_width=True):
            st.session_state.page = "workout"
            st.rerun()

        if st.button("Progress", use_container_width=True):
            st.session_state.page = "progress"
            st.rerun()

        if st.button("History", use_container_width=True):
            st.session_state.page = "history"
            st.rerun()

        st.markdown("---")

        # Demo mode toggle
        st.markdown("### Settings")
        demo_mode = st.checkbox("Demo Mode", value=st.session_state.demo_mode)
        if demo_mode != st.session_state.demo_mode:
            st.session_state.demo_mode = demo_mode

        # Info
        st.markdown("---")
        st.markdown("""
        <small>
        FitCoach AI uses advanced AI agents to create personalized,
        safe workout plans tailored to your goals and fitness level.
        </small>
        """, unsafe_allow_html=True)


def render_home():
    """Render the home page."""
    st.markdown('<p class="main-header">Welcome to FitCoach AI</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sub-header">Your AI-powered personal fitness coach</p>',
        unsafe_allow_html=True
    )

    # Quick stats
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Workouts This Week", "3", "+1")
    with col2:
        st.metric("Current Streak", "5 days", "+2")
    with col3:
        st.metric("Safety Score", "95%", "+5%")
    with col4:
        st.metric("Goal Progress", "68%", "+12%")

    st.markdown("---")

    # Quick actions
    st.markdown("### Quick Actions")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("#### Generate Workout")
        st.markdown("Get a personalized workout based on your goals and recovery status.")
        if st.button("Generate Now", key="home_generate"):
            st.session_state.page = "workout"
            st.rerun()

    with col2:
        st.markdown("#### View Progress")
        st.markdown("Track your improvements and see detailed analytics.")
        if st.button("View Progress", key="home_progress"):
            st.session_state.page = "progress"
            st.rerun()

    with col3:
        st.markdown("#### Update Profile")
        st.markdown("Keep your profile updated for better recommendations.")
        if st.button("Update Profile", key="home_profile"):
            st.session_state.page = "profile"
            st.rerun()

    # Recent activity
    st.markdown("---")
    st.markdown("### Recent Activity")

    if st.session_state.workout_history:
        for workout in st.session_state.workout_history[-3:]:
            with st.expander(f"{workout.get('name', 'Workout')} - {workout.get('date', 'Today')}"):
                st.write(f"Duration: {workout.get('duration', 45)} minutes")
                st.write(f"Exercises: {workout.get('exercises', 5)}")
    else:
        st.info("No recent workouts. Generate your first workout to get started!")

    # Feature highlights
    st.markdown("---")
    st.markdown("### What Makes FitCoach AI Special")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        #### Multi-Agent System
        - **Workout Agent**: Creates personalized plans
        - **Safety Agent**: Validates every recommendation
        - **Recovery Agent**: Prevents overtraining
        - **Progress Agent**: Tracks your improvements
        """)

    with col2:
        st.markdown("""
        #### Safety First
        - Rule-based safety filters
        - AI-powered risk assessment
        - Injury-aware recommendations
        - Age-appropriate modifications
        """)


def main():
    """Main application entry point."""
    init_session_state()
    render_sidebar()

    # Route to appropriate page
    page = st.session_state.page

    if page == "home":
        render_home()
    elif page == "profile":
        from ui.pages.profile_page import render_profile_page
        render_profile_page()
    elif page == "workout":
        from ui.pages.workout_page import render_workout_page
        render_workout_page()
    elif page == "progress":
        from ui.pages.progress_page import render_progress_page
        render_progress_page()
    elif page == "history":
        from ui.pages.history_page import render_history_page
        render_history_page()
    else:
        render_home()


if __name__ == "__main__":
    main()
