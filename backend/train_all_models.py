"""
Train ML models on all four datasets:
  - student_performance.csv  -> role + next skill models
  - career_roadmaps.csv      -> roadmap progression model
  - skill_prerequisites.csv  -> prerequisite unlock model
  - courses.csv              -> course recommendation model
"""

import os
import json
import joblib
import pandas as pd
import numpy as np

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "..", "data", "processed")
MODELS_DIR = os.path.join(BASE_DIR, "..", "models")

STUDENT_FEATURES = [
    "branch",
    "year",
    "semester",
    "cgpa",
    "programming_score",
    "math_score",
    "logical_reasoning_score",
    "study_hours_per_week",
    "learning_style",
    "learning_pace",
    "skill_level",
    "interest_area",
    "assessment_score",
    "completion_rate",
]

CATEGORICAL_FEATURES = [
    "branch",
    "learning_style",
    "learning_pace",
    "skill_level",
    "interest_area",
]

NUMERIC_FEATURES = [
    "year",
    "semester",
    "cgpa",
    "programming_score",
    "math_score",
    "logical_reasoning_score",
    "study_hours_per_week",
    "assessment_score",
    "completion_rate",
]


def normalize(text):
    return str(text).strip().lower()


def build_preprocessor(categorical_cols, numeric_cols):
    return ColumnTransformer(
        transformers=[
            (
                "categorical",
                OneHotEncoder(handle_unknown="ignore"),
                categorical_cols,
            ),
            ("numeric", "passthrough", numeric_cols),
        ]
    )


def train_classifier(X, y, categorical_cols, numeric_cols, model_name):
    X = X.copy()
    y = y.astype(str)

    valid_mask = y.notna() & (y != "nan") & (y != "Unknown")
    X = X[valid_mask]
    y = y[valid_mask]

    if len(y.unique()) < 2:
        print(f"Skipping {model_name}: not enough classes")
        return None

    preprocessor = build_preprocessor(categorical_cols, numeric_cols)
    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "model",
                RandomForestClassifier(
                    n_estimators=200,
                    random_state=42,
                    class_weight="balanced",
                ),
            ),
        ]
    )

    stratify = y if y.value_counts().min() >= 2 else None
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=stratify,
    )

    pipeline.fit(X_train, y_train)
    predictions = pipeline.predict(X_test)

    print(f"\n=== {model_name} ===")
    print(classification_report(y_test, predictions, zero_division=0))

    return pipeline


def load_datasets():
    students = pd.read_csv(
        os.path.join(DATA_DIR, "student_performance_processed.csv")
    )
    roadmaps = pd.read_csv(
        os.path.join(DATA_DIR, "career_roadmaps_processed.csv")
    )
    prerequisites = pd.read_csv(
        os.path.join(DATA_DIR, "skill_prerequisites_processed.csv")
    )
    courses = pd.read_csv(
        os.path.join(DATA_DIR, "courses_processed.csv")
    )
    return students, roadmaps, prerequisites, courses


def find_matching_courses(skill_name, skill_level, courses_df):
    matched = courses_df[
        courses_df["skills_taught"]
        .astype(str)
        .str.contains(skill_name, case=False, na=False)
    ].copy()

    if matched.empty:
        words = [w for w in normalize(skill_name).split() if len(w) > 3]
        for word in words:
            partial = courses_df[
                courses_df["skills_taught"]
                .astype(str)
                .str.contains(word, case=False, na=False)
            ]
            if not partial.empty:
                matched = partial.copy()
                break

    if matched.empty:
        return matched

    if "difficulty_level" in matched.columns:
        same_level = matched[
            matched["difficulty_level"].apply(normalize)
            == normalize(skill_level)
        ]
        if not same_level.empty:
            matched = same_level

    if "is_free" in matched.columns:
        matched["free_rank"] = matched["is_free"].astype(str).apply(
            lambda x: 0 if normalize(x) in ["true", "yes", "1"] else 1
        )
        matched = matched.sort_values(
            by=["free_rank", "rating"] if "rating" in matched.columns else ["free_rank"],
            ascending=[True, False] if "rating" in matched.columns else [True],
        )
    elif "rating" in matched.columns:
        matched = matched.sort_values("rating", ascending=False)

    return matched


def build_role_training_data(students):
    features = STUDENT_FEATURES.copy()
    X = students[features]
    y = students["target_role"]
    return X, y, features, NUMERIC_FEATURES


def build_next_skill_training_data(students):
    features = STUDENT_FEATURES + ["target_role"]
    categorical = CATEGORICAL_FEATURES + ["target_role"]
    numeric = NUMERIC_FEATURES

    X = students[features]
    y = students["recommended_next_skill"]
    return X, y, categorical, numeric


def build_roadmap_training_data(students, roadmaps):
    rows = []

    for role in roadmaps["target_role"].dropna().unique():
        role_roadmap = roadmaps[
            roadmaps["target_role"].apply(normalize) == normalize(role)
        ].sort_values(["phase_no", "sequence_no"])

        skills = role_roadmap["skill_name"].tolist()

        for index, skill in enumerate(skills):
            completed = skills[:index]
            rows.append(
                {
                    "target_role": role,
                    "completed_skills_count": len(completed),
                    "completed_skills": ", ".join(completed) if completed else "None",
                    "next_skill": skill,
                }
            )

    roadmap_df = pd.DataFrame(rows)

    role_students = students[
        students["target_role"].isin(roadmaps["target_role"].unique())
    ].copy()

    if not role_students.empty:
        student_rows = []
        for _, student in role_students.iterrows():
            current_skills = str(student.get("current_skills", "None"))
            completed_list = [
                s.strip()
                for s in current_skills.split(",")
                if s.strip() and s.strip().lower() != "unknown"
            ]
            student_rows.append(
                {
                    "target_role": student["target_role"],
                    "completed_skills_count": len(completed_list),
                    "completed_skills": ", ".join(completed_list)
                    if completed_list
                    else "None",
                    "next_skill": student["recommended_next_skill"],
                }
            )
        roadmap_df = pd.concat(
            [roadmap_df, pd.DataFrame(student_rows)],
            ignore_index=True,
        )

    roadmap_df = roadmap_df.drop_duplicates()

    features = ["target_role", "completed_skills_count", "completed_skills"]
    categorical = features
    numeric = ["completed_skills_count"]

    X = roadmap_df[features]
    y = roadmap_df["next_skill"]
    return X, y, categorical, numeric


def build_prerequisite_training_data(prerequisites, roadmaps):
    rows = []

    skill_col = "skill_name"
    prereq_col = "prerequisite_skill_name"

    all_skills = sorted(
        set(roadmaps["skill_name"].dropna().unique())
        | set(prerequisites[skill_col].dropna().unique())
    )

    for _, row in prerequisites.iterrows():
        skill = row[skill_col]
        prerequisite = row[prereq_col]
        applicable_roles = str(row.get("applicable_roles", ""))

        for role in applicable_roles.split(","):
            role = role.strip()
            if not role:
                continue

            rows.append(
                {
                    "target_role": role,
                    "skill_name": skill,
                    "prerequisite_skill": prerequisite,
                    "prerequisite_completed": 1,
                    "is_unlocked": 1,
                }
            )
            rows.append(
                {
                    "target_role": role,
                    "skill_name": skill,
                    "prerequisite_skill": prerequisite,
                    "prerequisite_completed": 0,
                    "is_unlocked": 0,
                }
            )

    for role in roadmaps["target_role"].dropna().unique():
        role_skills = roadmaps[
            roadmaps["target_role"].apply(normalize) == normalize(role)
        ]["skill_name"].tolist()

        for skill in role_skills[:5]:
            rows.append(
                {
                    "target_role": role,
                    "skill_name": skill,
                    "prerequisite_skill": "None",
                    "prerequisite_completed": 1,
                    "is_unlocked": 1,
                }
            )

    prereq_df = pd.DataFrame(rows).drop_duplicates()

    features = [
        "target_role",
        "skill_name",
        "prerequisite_skill",
        "prerequisite_completed",
    ]
    categorical = [
        "target_role",
        "skill_name",
        "prerequisite_skill",
    ]
    numeric = ["prerequisite_completed"]

    X = prereq_df[features]
    y = prereq_df["is_unlocked"].astype(str)
    return X, y, categorical, numeric


def build_course_training_data(students, courses):
    rows = []

    for _, student in students.iterrows():
        next_skill = student.get("recommended_next_skill")
        if pd.isna(next_skill):
            continue

        matched = find_matching_courses(
            next_skill,
            student.get("skill_level", "beginner"),
            courses,
        )

        if matched.empty:
            continue

        best_course = matched.iloc[0]

        rows.append(
            {
                **{feature: student[feature] for feature in STUDENT_FEATURES},
                "target_role": student["target_role"],
                "next_skill": next_skill,
                "course_id": best_course["course_id"],
            }
        )

    for _, course in courses.iterrows():
        skills = str(course.get("skills_taught", "")).split(",")
        primary_skill = skills[0].strip() if skills else "Unknown"

        rows.append(
            {
                "branch": "CSE",
                "year": 2,
                "semester": 3,
                "cgpa": 7.0,
                "programming_score": 60,
                "math_score": 60,
                "logical_reasoning_score": 60,
                "study_hours_per_week": 10,
                "learning_style": "video",
                "learning_pace": "medium",
                "skill_level": course.get("difficulty_level", "beginner"),
                "interest_area": course.get("category", "Unknown"),
                "assessment_score": 60,
                "completion_rate": 0.5,
                "target_role": "ML Engineer",
                "next_skill": primary_skill,
                "course_id": course["course_id"],
            }
        )

    course_df = pd.DataFrame(rows).drop_duplicates()

    features = STUDENT_FEATURES + ["target_role", "next_skill"]
    categorical = CATEGORICAL_FEATURES + ["target_role", "next_skill"]
    numeric = NUMERIC_FEATURES

    X = course_df[features]
    y = course_df["course_id"]
    return X, y, categorical, numeric, course_df


def save_model(pipeline, filename):
    path = os.path.join(MODELS_DIR, filename)
    joblib.dump(pipeline, path)
    print(f"Saved: {path}")


def main():
    os.makedirs(MODELS_DIR, exist_ok=True)

    students, roadmaps, prerequisites, courses = load_datasets()

    print("Training role recommendation model (student_performance)...")
    X, y, cat, num = build_role_training_data(students)
    role_model = train_classifier(X, y, cat, num, "Role Model")
    if role_model:
        save_model(role_model, "role_model.pkl")

    print("\nTraining next skill model (student_performance)...")
    X, y, cat, num = build_next_skill_training_data(students)
    next_skill_model = train_classifier(X, y, cat, num, "Next Skill Model")
    if next_skill_model:
        save_model(next_skill_model, "next_skill_model.pkl")

    print("\nTraining roadmap progression model (career_roadmaps + students)...")
    X, y, cat, num = build_roadmap_training_data(students, roadmaps)
    roadmap_model = train_classifier(X, y, cat, num, "Roadmap Progression Model")
    if roadmap_model:
        save_model(roadmap_model, "roadmap_skill_model.pkl")

    print("\nTraining prerequisite unlock model (skill_prerequisites)...")
    X, y, cat, num = build_prerequisite_training_data(prerequisites, roadmaps)
    prereq_model = train_classifier(X, y, cat, num, "Prerequisite Unlock Model")
    if prereq_model:
        save_model(prereq_model, "prerequisite_model.pkl")

    print("\nTraining course recommendation model (courses + students)...")
    X, y, cat, num, course_training_df = build_course_training_data(
        students, courses
    )
    course_model = train_classifier(X, y, cat, num, "Course Model")
    if course_model:
        save_model(course_model, "course_model.pkl")

    course_catalog = courses[
        [
            col
            for col in [
                "course_id",
                "course_title",
                "platform",
                "skills_taught",
                "difficulty_level",
                "duration_hours",
                "rating",
                "is_free",
                "certificate_available",
                "course_url",
            ]
            if col in courses.columns
        ]
    ].to_dict(orient="records")

    metadata = {
        "student_features": STUDENT_FEATURES,
        "roles": sorted(roadmaps["target_role"].dropna().unique().tolist()),
        "course_count": len(course_catalog),
        "training_samples": {
            "students": len(students),
            "roadmap_rows": len(roadmaps),
            "prerequisites": len(prerequisites),
            "courses": len(courses),
            "course_training_rows": len(course_training_df),
        },
    }

    joblib.dump(course_catalog, os.path.join(MODELS_DIR, "course_catalog.pkl"))
    with open(os.path.join(MODELS_DIR, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print("\nAll models trained and saved successfully.")
    print(f"Models directory: {MODELS_DIR}")


if __name__ == "__main__":
    main()
