"""Application constants and safety limits."""

from fitcoach.models.user import FitnessLevel

# Volume limits by fitness level (sets per muscle group per week)
WEEKLY_VOLUME_LIMITS = {
    FitnessLevel.BEGINNER: {"min": 10, "max": 15},
    FitnessLevel.INTERMEDIATE: {"min": 15, "max": 20},
    FitnessLevel.ADVANCED: {"min": 20, "max": 25},
}

# Maximum RPE by fitness level
MAX_RPE_BY_LEVEL = {
    FitnessLevel.BEGINNER: 7,
    FitnessLevel.INTERMEDIATE: 8,
    FitnessLevel.ADVANCED: 9,
}

# Rest day requirements
MAX_CONSECUTIVE_TRAINING_DAYS = {
    FitnessLevel.BEGINNER: 3,
    FitnessLevel.INTERMEDIATE: 5,
    FitnessLevel.ADVANCED: 6,
}

# Age-related adjustments
AGE_INTENSITY_MODIFIERS = {
    "under_30": 1.0,
    "30_to_50": 0.95,
    "50_to_60": 0.85,
    "over_60": 0.75,
}

AGE_WARMUP_DURATION_MULTIPLIERS = {
    "under_30": 1.0,
    "30_to_50": 1.1,
    "50_to_60": 1.25,
    "over_60": 1.5,
}

# Injury-restricted exercises
INJURY_EXERCISE_RESTRICTIONS = {
    "shoulder": [
        "overhead_press",
        "military_press",
        "behind_neck_press",
        "upright_row",
        "arnold_press",
    ],
    "lower_back": [
        "deadlift",
        "conventional_deadlift",
        "good_morning",
        "bent_over_row",
        "t_bar_row",
    ],
    "knee": [
        "deep_squat",
        "jump_squat",
        "box_jump",
        "lunge_jump",
        "pistol_squat",
        "leg_extension",
    ],
    "wrist": [
        "front_squat",
        "clean",
        "snatch",
        "wrist_curl",
    ],
    "elbow": [
        "skull_crusher",
        "close_grip_bench",
        "preacher_curl",
    ],
    "hip": [
        "deep_squat",
        "sumo_deadlift",
        "hip_thrust",
        "bulgarian_split_squat",
    ],
    "neck": [
        "behind_neck_press",
        "behind_neck_pulldown",
        "neck_curl",
    ],
}

# Exercise database - common exercises with metadata
EXERCISE_DATABASE = {
    # Compound movements - Chest
    "bench_press": {
        "primary_muscles": ["chest"],
        "secondary_muscles": ["triceps", "shoulders"],
        "equipment": ["barbell", "bench"],
        "difficulty": "intermediate",
        "category": "compound",
    },
    "incline_bench_press": {
        "primary_muscles": ["chest"],
        "secondary_muscles": ["triceps", "shoulders"],
        "equipment": ["barbell", "bench"],
        "difficulty": "intermediate",
        "category": "compound",
    },
    "dumbbell_press": {
        "primary_muscles": ["chest"],
        "secondary_muscles": ["triceps", "shoulders"],
        "equipment": ["dumbbells", "bench"],
        "difficulty": "beginner",
        "category": "compound",
    },
    "push_up": {
        "primary_muscles": ["chest"],
        "secondary_muscles": ["triceps", "shoulders", "core"],
        "equipment": ["bodyweight"],
        "difficulty": "beginner",
        "category": "compound",
    },
    # Compound movements - Back
    "pull_up": {
        "primary_muscles": ["back"],
        "secondary_muscles": ["biceps", "core"],
        "equipment": ["pull_up_bar"],
        "difficulty": "intermediate",
        "category": "compound",
    },
    "lat_pulldown": {
        "primary_muscles": ["back"],
        "secondary_muscles": ["biceps"],
        "equipment": ["cable_machine"],
        "difficulty": "beginner",
        "category": "compound",
    },
    "barbell_row": {
        "primary_muscles": ["back"],
        "secondary_muscles": ["biceps", "core"],
        "equipment": ["barbell"],
        "difficulty": "intermediate",
        "category": "compound",
    },
    "dumbbell_row": {
        "primary_muscles": ["back"],
        "secondary_muscles": ["biceps"],
        "equipment": ["dumbbells"],
        "difficulty": "beginner",
        "category": "compound",
    },
    # Compound movements - Legs
    "squat": {
        "primary_muscles": ["quadriceps", "glutes"],
        "secondary_muscles": ["hamstrings", "core"],
        "equipment": ["barbell"],
        "difficulty": "intermediate",
        "category": "compound",
    },
    "goblet_squat": {
        "primary_muscles": ["quadriceps", "glutes"],
        "secondary_muscles": ["core"],
        "equipment": ["dumbbells", "kettlebells"],
        "difficulty": "beginner",
        "category": "compound",
    },
    "leg_press": {
        "primary_muscles": ["quadriceps", "glutes"],
        "secondary_muscles": ["hamstrings"],
        "equipment": ["full_gym"],
        "difficulty": "beginner",
        "category": "compound",
    },
    "deadlift": {
        "primary_muscles": ["hamstrings", "glutes", "back"],
        "secondary_muscles": ["core", "forearms"],
        "equipment": ["barbell"],
        "difficulty": "advanced",
        "category": "compound",
    },
    "romanian_deadlift": {
        "primary_muscles": ["hamstrings", "glutes"],
        "secondary_muscles": ["back", "core"],
        "equipment": ["barbell", "dumbbells"],
        "difficulty": "intermediate",
        "category": "compound",
    },
    "lunge": {
        "primary_muscles": ["quadriceps", "glutes"],
        "secondary_muscles": ["hamstrings", "core"],
        "equipment": ["bodyweight", "dumbbells"],
        "difficulty": "beginner",
        "category": "compound",
    },
    # Compound movements - Shoulders
    "overhead_press": {
        "primary_muscles": ["shoulders"],
        "secondary_muscles": ["triceps", "core"],
        "equipment": ["barbell", "dumbbells"],
        "difficulty": "intermediate",
        "category": "compound",
    },
    "dumbbell_shoulder_press": {
        "primary_muscles": ["shoulders"],
        "secondary_muscles": ["triceps"],
        "equipment": ["dumbbells"],
        "difficulty": "beginner",
        "category": "compound",
    },
    # Isolation movements
    "bicep_curl": {
        "primary_muscles": ["biceps"],
        "secondary_muscles": [],
        "equipment": ["dumbbells", "barbell"],
        "difficulty": "beginner",
        "category": "isolation",
    },
    "tricep_pushdown": {
        "primary_muscles": ["triceps"],
        "secondary_muscles": [],
        "equipment": ["cable_machine"],
        "difficulty": "beginner",
        "category": "isolation",
    },
    "lateral_raise": {
        "primary_muscles": ["shoulders"],
        "secondary_muscles": [],
        "equipment": ["dumbbells"],
        "difficulty": "beginner",
        "category": "isolation",
    },
    "face_pull": {
        "primary_muscles": ["shoulders", "back"],
        "secondary_muscles": [],
        "equipment": ["cable_machine", "resistance_bands"],
        "difficulty": "beginner",
        "category": "isolation",
    },
    "leg_curl": {
        "primary_muscles": ["hamstrings"],
        "secondary_muscles": [],
        "equipment": ["full_gym"],
        "difficulty": "beginner",
        "category": "isolation",
    },
    "calf_raise": {
        "primary_muscles": ["calves"],
        "secondary_muscles": [],
        "equipment": ["bodyweight", "dumbbells"],
        "difficulty": "beginner",
        "category": "isolation",
    },
    # Core
    "plank": {
        "primary_muscles": ["core"],
        "secondary_muscles": ["shoulders"],
        "equipment": ["bodyweight"],
        "difficulty": "beginner",
        "category": "isolation",
    },
    "crunch": {
        "primary_muscles": ["core"],
        "secondary_muscles": [],
        "equipment": ["bodyweight"],
        "difficulty": "beginner",
        "category": "isolation",
    },
    "russian_twist": {
        "primary_muscles": ["core"],
        "secondary_muscles": [],
        "equipment": ["bodyweight", "dumbbells"],
        "difficulty": "beginner",
        "category": "isolation",
    },
    "hanging_leg_raise": {
        "primary_muscles": ["core"],
        "secondary_muscles": ["hip_flexors"],
        "equipment": ["pull_up_bar"],
        "difficulty": "intermediate",
        "category": "isolation",
    },
}

# Warmup exercises
WARMUP_EXERCISES = [
    {"name": "Jumping Jacks", "duration_seconds": 60, "type": "cardio"},
    {"name": "Arm Circles", "duration_seconds": 30, "type": "dynamic"},
    {"name": "Leg Swings", "duration_seconds": 30, "type": "dynamic"},
    {"name": "Hip Circles", "duration_seconds": 30, "type": "dynamic"},
    {"name": "Bodyweight Squats", "duration_seconds": 45, "type": "activation"},
    {"name": "Push-up to Downward Dog", "duration_seconds": 45, "type": "dynamic"},
    {"name": "Walking Lunges", "duration_seconds": 45, "type": "activation"},
    {"name": "Cat-Cow Stretch", "duration_seconds": 30, "type": "mobility"},
    {"name": "Thoracic Rotation", "duration_seconds": 30, "type": "mobility"},
    {"name": "Band Pull-Aparts", "duration_seconds": 30, "type": "activation"},
]

# Cooldown/stretching exercises
COOLDOWN_EXERCISES = [
    {"name": "Standing Quad Stretch", "duration_seconds": 30},
    {"name": "Standing Hamstring Stretch", "duration_seconds": 30},
    {"name": "Chest Doorway Stretch", "duration_seconds": 30},
    {"name": "Lat Stretch", "duration_seconds": 30},
    {"name": "Hip Flexor Stretch", "duration_seconds": 30},
    {"name": "Pigeon Pose", "duration_seconds": 45},
    {"name": "Child's Pose", "duration_seconds": 45},
    {"name": "Seated Forward Fold", "duration_seconds": 30},
    {"name": "Supine Spinal Twist", "duration_seconds": 30},
    {"name": "Deep Breathing", "duration_seconds": 60},
]

# Confidence thresholds
CONFIDENCE_THRESHOLDS = {
    "high": 0.85,
    "medium": 0.70,
    "low": 0.50,
}

# Recovery recommendations
RECOVERY_ACTIVITIES = [
    {"name": "Light Walking", "duration_minutes": 20, "benefit": "Active blood flow"},
    {"name": "Foam Rolling", "duration_minutes": 15, "benefit": "Muscle tension release"},
    {"name": "Yoga/Stretching", "duration_minutes": 30, "benefit": "Flexibility and relaxation"},
    {"name": "Swimming", "duration_minutes": 30, "benefit": "Low-impact movement"},
    {"name": "Meditation", "duration_minutes": 10, "benefit": "Mental recovery"},
]
