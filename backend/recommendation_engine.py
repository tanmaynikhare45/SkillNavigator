import pandas as pd
import os

from ml_models import (
    load_models,
    predict_skill_unlocked,
    get_ml_recommendation,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "..", "data", "processed")

roadmaps = pd.read_csv(
    os.path.join(DATA_DIR, "career_roadmaps_processed.csv")
)

prerequisites = pd.read_csv(
    os.path.join(DATA_DIR, "skill_prerequisites_processed.csv")
)

courses = pd.read_csv(
    os.path.join(DATA_DIR, "courses_processed.csv")
)


def normalize(text):
    return str(text).strip().lower()


def get_available_roles():
    return sorted(roadmaps["target_role"].dropna().unique().tolist())


def get_roadmap(target_role):
    roadmap = roadmaps[
        roadmaps["target_role"].apply(normalize) == normalize(target_role)
    ].copy()

    if roadmap.empty:
        return roadmap

    sort_columns = []

    if "phase_no" in roadmap.columns:
        sort_columns.append("phase_no")

    if "sequence_no" in roadmap.columns:
        sort_columns.append("sequence_no")

    if sort_columns:
        roadmap = roadmap.sort_values(sort_columns)

    return roadmap


def get_prerequisites(skill_name):
    possible_skill_columns = [
        "skill_name",
        "skill",
        "target_skill"
    ]

    possible_prerequisite_columns = [
        "prerequisite_skill",
        "prerequisite",
        "required_skill"
    ]

    skill_column = None
    prerequisite_column = None

    for col in possible_skill_columns:
        if col in prerequisites.columns:
            skill_column = col
            break

    for col in possible_prerequisite_columns:
        if col in prerequisites.columns:
            prerequisite_column = col
            break

    if skill_column is None or prerequisite_column is None:
        return []

    matched = prerequisites[
        prerequisites[skill_column].apply(normalize) == normalize(skill_name)
    ]

    return matched[prerequisite_column].dropna().tolist()


def is_skill_unlocked(skill_name, completed_skills):
    completed_lower = [normalize(skill) for skill in completed_skills]

    required_skills = get_prerequisites(skill_name)

    missing_prerequisites = [
        skill for skill in required_skills
        if normalize(skill) not in completed_lower
    ]

    return len(missing_prerequisites) == 0, missing_prerequisites


def _skill_status(skill_name, completed_skills, target_role, use_ml=True):
    completed_lower = [normalize(skill) for skill in completed_skills]

    if normalize(skill_name) in completed_lower:
        return "completed", []

    if use_ml:
        models, _, _ = load_models()
        if "prerequisite" in models:
            ml_unlocked = predict_skill_unlocked(
                target_role,
                skill_name,
                completed_skills,
                prerequisites,
            )
            if ml_unlocked is not None:
                if ml_unlocked:
                    return "unlocked", []
                _, missing_prerequisites = is_skill_unlocked(
                    skill_name,
                    completed_skills,
                )
                return "locked", missing_prerequisites

    unlocked, missing_prerequisites = is_skill_unlocked(
        skill_name,
        completed_skills,
    )

    if unlocked:
        return "unlocked", missing_prerequisites

    return "locked", missing_prerequisites


def get_personalized_roadmap(target_role, completed_skills, use_ml=True):
    roadmap = get_roadmap(target_role)

    if roadmap.empty:
        return []

    result = []

    for _, row in roadmap.iterrows():
        skill_name = row["skill_name"]

        status, missing_prerequisites = _skill_status(
            skill_name,
            completed_skills,
            target_role,
            use_ml=use_ml,
        )

        result.append({
            "phase_no": int(row["phase_no"]) if "phase_no" in row and pd.notna(row["phase_no"]) else None,
            "phase_name": row["phase_name"] if "phase_name" in row else "Unknown",
            "sequence_no": int(row["sequence_no"]) if "sequence_no" in row and pd.notna(row["sequence_no"]) else None,
            "skill_name": skill_name,
            "level": row["level"] if "level" in row else "Unknown",
            "estimated_weeks": float(row["estimated_weeks"]) if "estimated_weeks" in row and pd.notna(row["estimated_weeks"]) else None,
            "priority": row["priority"] if "priority" in row else "Normal",
            "status": status,
            "missing_prerequisites": missing_prerequisites
        })

    return result


def get_next_unlocked_skill(target_role, completed_skills):
    roadmap = get_personalized_roadmap(target_role, completed_skills)

    for item in roadmap:
        if item["status"] == "unlocked":
            return item

    return None


def recommend_courses(skill_name, skill_level="Beginner"):
    if "skills_taught" not in courses.columns:
        return []

    matched_courses = courses[
        courses["skills_taught"].astype(str).str.contains(
            skill_name,
            case=False,
            na=False
        )
    ].copy()

    if matched_courses.empty:
        return []

    if "difficulty_level" in matched_courses.columns:
        same_level = matched_courses[
            matched_courses["difficulty_level"].apply(normalize)
            == normalize(skill_level)
        ]

        if not same_level.empty:
            matched_courses = same_level

    sort_columns = []

    if "is_free" in matched_courses.columns:
        matched_courses["free_rank"] = matched_courses["is_free"].astype(str).apply(
            lambda x: 0 if normalize(x) in ["true", "yes", "1"] else 1
        )
        sort_columns.append("free_rank")

    if "rating" in matched_courses.columns:
        sort_columns.append("rating")

    if sort_columns:
        ascending = [True] + [False] * (len(sort_columns) - 1)
        matched_courses = matched_courses.sort_values(
            by=sort_columns,
            ascending=ascending
        )

    output_columns = [
        col for col in [
            "course_title",
            "platform",
            "skills_taught",
            "difficulty_level",
            "duration_hours",
            "rating",
            "is_free",
            "certificate_available",
            "course_url"
        ]
        if col in matched_courses.columns
    ]

    return matched_courses.head(3)[output_columns].to_dict(orient="records")


def get_full_recommendation(student_data, completed_skills):
    models, _, _ = load_models()

    roadmap = get_personalized_roadmap(
        student_data["target_role"],
        completed_skills,
        use_ml=bool(models),
    )

    if not roadmap:
        return None

    if models:
        ml_result = get_ml_recommendation(
            student_data,
            completed_skills,
            roadmap,
            prerequisites,
        )
        next_skill = ml_result["recommended_next_skill"]
        recommended_courses = ml_result["recommended_courses"]

        if not recommended_courses:
            recommended_courses = recommend_courses(
                next_skill,
                student_data["skill_level"],
            )
    else:
        rule_based_next_skill = get_next_unlocked_skill(
            student_data["target_role"],
            completed_skills,
        )
        next_skill = (
            rule_based_next_skill["skill_name"]
            if rule_based_next_skill
            else None
        )
        recommended_courses = recommend_courses(
            next_skill,
            student_data["skill_level"],
        ) if next_skill else []
        ml_result = {
            "ml_predicted_role": student_data["target_role"],
            "ml_predicted_next_skill": next_skill,
            "ml_predicted_roadmap_skill": next_skill,
            "recommendation_source": "rules",
        }

    total_skills = len(roadmap)
    completed_count = len([
        item for item in roadmap
        if item["status"] == "completed"
    ])

    progress_percentage = round(
        (completed_count / total_skills) * 100,
        2,
    ) if total_skills > 0 else 0

    return {
        "target_role": student_data["target_role"],
        "ml_predicted_role": ml_result.get("ml_predicted_role"),
        "ml_predicted_next_skill": ml_result.get("ml_predicted_next_skill"),
        "ml_predicted_roadmap_skill": ml_result.get("ml_predicted_roadmap_skill"),
        "recommended_next_skill": next_skill,
        "recommended_courses": recommended_courses,
        "progress_percentage": progress_percentage,
        "completed_skills_count": completed_count,
        "total_skills_count": total_skills,
        "roadmap": roadmap,
        "recommendation_source": ml_result.get("recommendation_source", "ml"),
    }