# FitCoach AI

An intelligent, agentic fitness coaching platform that delivers personalized workout plans, recovery insights, and safety-validated exercise recommendations using a multi-agent LLM architecture.

## Overview

FitCoach AI leverages a sophisticated multi-agent system powered by Google's Vertex AI (Gemini) to create truly personalized fitness experiences. Unlike traditional fitness apps that rely on static templates, FitCoach AI dynamically generates workouts tailored to your goals, fitness level, available equipment, and injury history.

### Key Features

- **Personalized Workout Generation**: AI-powered workout plans adapted to your specific goals, equipment, and constraints
- **Multi-Agent Safety Validation**: Every workout passes through dedicated safety checks before being recommended
- **Injury-Aware Programming**: Automatic exercise modifications and restrictions based on your injury history
- **Recovery Intelligence**: Smart recovery recommendations to prevent overtraining
- **Progress Tracking**: Comprehensive analytics and visualization of your fitness journey
- **Adaptive Difficulty**: Workouts that evolve based on your feedback and performance

## Architecture

### Multi-Agent System

FitCoach AI employs a sequential pipeline architecture where specialized agents collaborate to produce safe, effective workouts:

```
User Request
     |
     v
+------------------+
|   Orchestrator   |  <-- Coordinates all agents
+------------------+
     |
     +---> Progress Agent    (Analyzes training history)
     |           |
     +---> Workout Agent     (Generates personalized exercises)
     |           |
     +---> Recovery Agent    (Assesses fatigue and recovery needs)
     |           |
     +---> Safety Agent      (Validates all recommendations)
                 |
                 v
         Final Workout Plan
```

#### Agent Responsibilities

| Agent | Purpose | Key Functions |
|-------|---------|---------------|
| **Workout Agent** | Generates exercise programs | Creates workouts based on goals, equipment, and preferences |
| **Safety Agent** | Validates recommendations | Rule-based filters + LLM verification for injury safety |
| **Recovery Agent** | Prevents overtraining | Analyzes fatigue, suggests rest or deload when needed |
| **Progress Agent** | Tracks improvements | Identifies plateaus, recommends progression strategies |

### Technology Stack

| Component | Technology |
|-----------|------------|
| Frontend | Streamlit |
| LLM Provider | Google Vertex AI (Gemini) |
| Database | Firebase Firestore |
| Deployment | Google Cloud Run |
| Containerization | Docker |

## Project Structure

```
FitCoach_AI/
├── fitcoach/                      # Main Python package
│   ├── agents/                    # Multi-agent system
│   │   ├── base_agent.py          # Abstract base agent class
│   │   ├── workout_agent.py       # Workout generation logic
│   │   ├── recovery_agent.py      # Recovery recommendations
│   │   ├── safety_agent.py        # Safety validation
│   │   ├── progress_agent.py      # Progress analysis
│   │   └── orchestrator.py        # Agent coordination
│   ├── core/                      # Core business logic
│   │   ├── llm_client.py          # Vertex AI Gemini wrapper
│   │   ├── safety_filters.py      # Rule-based safety checks
│   │   └── workout_validator.py   # Validation utilities
│   ├── database/                  # Data persistence layer
│   │   ├── firebase_client.py     # Firebase initialization
│   │   ├── user_repository.py     # User data operations
│   │   └── workout_repository.py  # Workout data operations
│   ├── models/                    # Pydantic data models
│   │   ├── user.py                # User profile models
│   │   ├── workout.py             # Workout and exercise models
│   │   └── feedback.py            # Feedback and progress models
│   ├── config/                    # Configuration
│   │   ├── settings.py            # Environment configuration
│   │   ├── constants.py           # Safety limits and defaults
│   │   └── prompts/               # LLM prompt templates
│   └── utils/                     # Utility functions
├── ui/                            # Streamlit frontend
│   ├── app.py                     # Main application entry
│   ├── pages/                     # Application pages
│   │   ├── profile_page.py        # User profile setup
│   │   ├── workout_page.py        # Workout generation
│   │   ├── progress_page.py       # Progress visualization
│   │   └── history_page.py        # Workout history
│   ├── components/                # Reusable UI components
│   └── styles/                    # Custom styling
├── tests/                         # Test suite
│   ├── unit/                      # Unit tests
│   ├── integration/               # Integration tests
│   └── mocks/                     # Test mocks and fixtures
├── deployment/                    # Deployment configurations
│   ├── Dockerfile                 # Container definition
│   ├── docker-compose.yaml        # Local development
│   └── cloudbuild.yaml            # CI/CD pipeline
├── scripts/                       # Utility scripts
├── config/                        # External configuration
├── pyproject.toml                 # Project metadata
├── requirements.txt               # Python dependencies
└── .env.example                   # Environment template
```

## Installation

### Prerequisites

- Python 3.11 or higher
- Google Cloud account (for Vertex AI)
- Firebase project (for data persistence)

### Local Development Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/Nithinreddyyarradla/FitCoach_AI.git
   cd FitCoach_AI
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -e .
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Run the application**
   ```bash
   streamlit run ui/app.py
   ```

   The application will be available at `http://localhost:8501`

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GOOGLE_CLOUD_PROJECT` | GCP project ID | Yes |
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to service account key | Yes (Production) |
| `VERTEX_AI_LOCATION` | Vertex AI region | No (default: us-central1) |
| `FIRESTORE_EMULATOR_HOST` | Firestore emulator address | No (Local dev) |
| `USE_MOCK_LLM` | Enable mock LLM for testing | No (default: false) |

## Usage

### Demo Mode

FitCoach AI includes a demo mode for testing without cloud dependencies:

1. Set `USE_MOCK_LLM=true` in your environment
2. Run the application normally
3. All LLM responses will be simulated with realistic demo data

### Creating Your Profile

1. Navigate to **Profile Setup** in the sidebar
2. Enter your basic information (age, weight, height)
3. Select your fitness level and primary goal
4. Choose available equipment
5. Mark any injuries or limitations
6. Save your profile

### Generating a Workout

1. Go to **Generate Workout**
2. Select workout focus (Full Body, Upper, Lower, etc.)
3. Adjust your current energy level
4. Set available time
5. Click **Generate Personalized Workout**
6. Review the AI-generated workout with safety assessments

### Tracking Progress

- View workout history in the **History** page
- Analyze trends and improvements in **Progress**
- Log feedback after each workout for better recommendations

## Safety System

FitCoach AI implements a dual-layer safety system:

### Layer 1: Rule-Based Filters

Pre-LLM checks that enforce hard limits:

- **Volume Limits**: Maximum weekly sets by fitness level
- **Intensity Caps**: RPE limits based on experience
- **Injury Restrictions**: Exercise blacklists for specific injuries
- **Age Considerations**: Appropriate modifications for different age groups

### Layer 2: LLM Safety Validation

Post-generation AI review that:

- Validates exercise selection against user profile
- Identifies potential risk factors
- Suggests safer alternatives when needed
- Assigns confidence scores to recommendations

### Safety Warning Levels

| Level | Description | Action |
|-------|-------------|--------|
| Low | Minor consideration | Informational only |
| Medium | Moderate concern | Modification suggested |
| High | Significant risk | Alternative provided |
| Critical | Serious danger | Exercise blocked |

## Data Models

### User Profile

```python
UserProfile:
  - id: str
  - email: str
  - display_name: str
  - fitness_data:
      - age: int
      - weight_kg: float
      - height_cm: int
      - fitness_level: beginner | intermediate | advanced
      - primary_goal: strength | hypertrophy | weight_loss | endurance
      - injuries: List[Injury]
  - preferences:
      - equipment_available: List[Equipment]
      - days_per_week: int
      - session_duration_minutes: int
```

### Workout

```python
Workout:
  - id: str
  - user_id: str
  - workout_name: str
  - focus_area: full_body | upper_body | lower_body | push | pull | core
  - warmup: List[WarmupExercise]
  - main_workout: List[Exercise]
  - cooldown: List[CooldownExercise]
  - estimated_duration_minutes: int
  - safety_warnings: List[SafetyWarning]
  - confidence_score: float
```

## Deployment

### Docker

Build and run locally:

```bash
docker-compose up --build
```

### Google Cloud Run

Deploy to Cloud Run:

```bash
gcloud run deploy fitcoach-ai \
  --source . \
  --region us-central1 \
  --allow-unauthenticated
```

### CI/CD

The project includes a Cloud Build configuration for automated deployments:

```bash
gcloud builds submit --config=deployment/cloudbuild.yaml
```

## API Reference

### Orchestrator Methods

| Method | Description | Returns |
|--------|-------------|---------|
| `generate_workout(user_profile, request)` | Creates personalized workout | `Workout` |
| `log_feedback(user_id, workout_id, feedback)` | Records workout feedback | `bool` |
| `get_progress(user_id, days)` | Retrieves progress data | `ProgressSnapshot` |
| `update_profile(user_profile)` | Updates user profile | `UserProfile` |

### Agent Context

All agents receive a standardized context object:

```python
AgentContext:
  - user_profile: UserProfile
  - recent_workouts: List[Workout]
  - current_feedback: Optional[Feedback]
  - request_params: Dict[str, Any]
```

## Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines

- Follow PEP 8 style guidelines
- Add type hints to all functions
- Write unit tests for new features
- Update documentation as needed

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Google Vertex AI for LLM capabilities
- Streamlit for the intuitive UI framework
- Firebase for real-time data synchronization

---

**Disclaimer**: FitCoach AI provides exercise recommendations based on AI analysis. Always consult with a healthcare professional before starting any new exercise program, especially if you have existing health conditions or injuries. The application does not provide medical advice.
