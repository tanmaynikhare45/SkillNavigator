import os
import json
import joblib
import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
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

_models = None
_course_catalog = None
_metadata = None


def normalize(text):
    return str(text).strip().lower()


def load_models():
    global _models, _course_catalog, _metadata

    if _models is not None:
        return _models, _course_catalog, _metadata

    model_files = {
        "role": "role_model.pkl",
        "next_skill": "next_skill_model.pkl",
        "roadmap": "roadmap_skill_model.pkl",
        "prerequisite": "prerequisite_model.pkl",
        "course": "course_model.pkl",
    }

    loaded = {}
    for key, filename in model_files.items():
        path = os.path.join(MODELS_DIR, filename)
        if os.path.exists(path):
            loaded[key] = joblib.load(path)

    catalog_path = os.path.join(MODELS_DIR, "course_catalog.pkl")
    if os.path.exists(catalog_path):
        _course_catalog = joblib.load(catalog_path)
    else:
        _course_catalog = []

    metadata_path = os.path.join(MODELS_DIR, "metadata.json")
    if os.path.exists(metadata_path):
        with open(metadata_path, "r", encoding="utf-8") as f:
            _metadata = json.load(f)
    else:
        _metadata = {}

    _models = loaded
    return _models, _course_catalog, _metadata


def _student_row(student_data):
    return {feature: student_data[feature] for feature in STUDENT_FEATURES}


def predict_role(student_data):
    models, _, _ = load_models()
    if "role" not in models:
        return student_data.get("target_role")

    row = pd.DataFrame([_student_row(student_data)])
    return models["role"].predict(row)[0]


def predict_next_skill(student_data):
    models, _, _ = load_models()
    if "next_skill" not in models:
        return None

    row = pd.DataFrame(
        [{**_student_row(student_data), "target_role": student_data["target_role"]}]
    )
    return models["next_skill"].predict(row)[0]


def predict_roadmap_skill(student_data, completed_skills):
    models, _, _ = load_models()
    if "roadmap" not in models:
        return None

    completed_str = ", ".join(completed_skills) if completed_skills else "None"
    row = pd.DataFrame(
        [
            {
                "target_role": student_data["target_role"],
                "completed_skills_count": len(completed_skills),
                "completed_skills": completed_str,
            }
        ]
    )
    return models["roadmap"].predict(row)[0]


def predict_skill_unlocked(target_role, skill_name, completed_skills, prerequisites):
    models, _, _ = load_models()
    if "prerequisite" not in models:
        return None

    completed_lower = [normalize(skill) for skill in completed_skills]
    required = prerequisites[
        prerequisites["skill_name"].apply(normalize) == normalize(skill_name)
    ]

    if required.empty:
        return True

    for _, prereq_row in required.iterrows():
        prerequisite_name = prereq_row.get("prerequisite_skill_name", "")
        prerequisite_completed = (
            1 if normalize(prerequisite_name) in completed_lower else 0
        )

        row = pd.DataFrame(
            [
                {
                    "target_role": target_role,
                    "skill_name": skill_name,
                    "prerequisite_skill": prerequisite_name,
                    "prerequisite_completed": prerequisite_completed,
                }
            ]
        )

        prediction = models["prerequisite"].predict(row)[0]
        if str(prediction) == "0":
            return False

    return True


def _course_records_by_ids(course_ids):
    _, catalog, _ = load_models()
    catalog_df = pd.DataFrame(catalog)

    if catalog_df.empty:
        return []

    results = []
    for course_id in course_ids:
        matched = catalog_df[catalog_df["course_id"] == course_id]
        if not matched.empty:
            results.append(matched.iloc[0].to_dict())

    return results


def predict_courses(student_data, next_skill, top_n=3):
    models, catalog, _ = load_models()

    if "course" not in models:
        return []

    row = pd.DataFrame(
        [
            {
                **_student_row(student_data),
                "target_role": student_data["target_role"],
                "next_skill": next_skill,
            }
        ]
    )

    pipeline = models["course"]
    model = pipeline.named_steps["model"]

    course_ids = []
    if hasattr(model, "predict_proba"):
        probabilities = pipeline.predict_proba(row)[0]
        classes = model.classes_
        top_indices = np.argsort(probabilities)[::-1][: top_n * 5]
        course_ids = [classes[i] for i in top_indices]
    else:
        course_ids = [pipeline.predict(row)[0]]

    courses = _course_records_by_ids(course_ids)

    filtered = []
    for course in courses:
        skills_taught = str(course.get("skills_taught", ""))
        if (
            normalize(next_skill) in normalize(skills_taught)
            or any(
                word in normalize(skills_taught)
                for word in normalize(next_skill).split()
                if len(word) > 3
            )
        ):
            filtered.append(course)

        if len(filtered) >= top_n:
            break

    if not filtered:
        filtered = courses[:top_n]

    output_columns = [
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

    return [
        {col: course.get(col) for col in output_columns if col in course}
        for course in filtered[:top_n]
    ]


def _roadmap_skill_names(roadmap_items):
    return [item["skill_name"] for item in roadmap_items]


def _resolve_next_skill(
    student_data,
    completed_skills,
    roadmap_items,
    roadmap_skill_prediction,
    next_skill_prediction,
):
    roadmap_skills = _roadmap_skill_names(roadmap_items)
    unlocked_skills = [
        item["skill_name"]
        for item in roadmap_items
        if item["status"] == "unlocked"
    ]

    if not completed_skills and roadmap_skills:
        return roadmap_skills[0]

    candidates = [
        roadmap_skill_prediction,
        next_skill_prediction,
    ]

    for candidate in candidates:
        if candidate and candidate in roadmap_skills:
            if candidate in unlocked_skills or not unlocked_skills:
                return candidate

    if unlocked_skills:
        return unlocked_skills[0]

    for candidate in candidates:
        if candidate:
            return candidate

    return roadmap_skills[0] if roadmap_skills else None


def get_ml_recommendation(student_data, completed_skills, roadmap_items, prerequisites_df):
    role_prediction = predict_role(student_data)
    next_skill_prediction = predict_next_skill(student_data)
    roadmap_skill_prediction = predict_roadmap_skill(student_data, completed_skills)

    next_skill = _resolve_next_skill(
        student_data,
        completed_skills,
        roadmap_items,
        roadmap_skill_prediction,
        next_skill_prediction,
    )

    recommended_courses = predict_courses(student_data, next_skill)

    return {
        "ml_predicted_role": role_prediction,
        "ml_predicted_next_skill": next_skill_prediction,
        "ml_predicted_roadmap_skill": roadmap_skill_prediction,
        "recommended_next_skill": next_skill,
        "recommended_courses": recommended_courses,
        "recommendation_source": "ml",
    }
