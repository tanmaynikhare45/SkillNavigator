import pandas as pd
import os

DATA_PATH = "../data"
OUTPUT_PATH = "../data/processed"

os.makedirs(OUTPUT_PATH, exist_ok=True)

def clean_text_column(df, column):
    if column in df.columns:
        df[column] = (
            df[column]
            .astype(str)
            .str.strip()
            .str.replace(r"\s+", " ", regex=True)
        )
    return df

def preprocess_student_performance():
    df = pd.read_csv(f"{DATA_PATH}/student_performance.csv")

    df = df.drop_duplicates()

    numeric_columns = [
        "cgpa",
        "programming_score",
        "math_score",
        "logical_reasoning_score",
        "study_hours_per_week",
        "assessment_score",
        "completion_rate",
        "readiness_score"
    ]

    for col in numeric_columns:
        if col in df.columns:
            df[col] = df[col].fillna(df[col].median())

    text_columns = [
        "branch",
        "learning_style",
        "learning_pace",
        "skill_level",
        "interest_area",
        "target_role",
        "recommended_next_skill"
    ]

    for col in text_columns:
        df = clean_text_column(df, col)
        if col in df.columns:
            df[col] = df[col].fillna("Unknown")

    df.to_csv(f"{OUTPUT_PATH}/student_performance_processed.csv", index=False)

def preprocess_roadmaps():
    df = pd.read_csv(f"{DATA_PATH}/career_roadmaps.csv")

    df = df.drop_duplicates()

    for col in df.select_dtypes(include="object").columns:
        df = clean_text_column(df, col)
        df[col] = df[col].fillna("Unknown")

    df.to_csv(f"{OUTPUT_PATH}/career_roadmaps_processed.csv", index=False)

def preprocess_courses():
    df = pd.read_csv(f"{DATA_PATH}/courses.csv")

    df = df.drop_duplicates()

    for col in df.select_dtypes(include="object").columns:
        df = clean_text_column(df, col)
        df[col] = df[col].fillna("Unknown")

    df.to_csv(f"{OUTPUT_PATH}/courses_processed.csv", index=False)

def preprocess_prerequisites():
    df = pd.read_csv(f"{DATA_PATH}/skill_prerequisites.csv")

    df = df.drop_duplicates()

    for col in df.select_dtypes(include="object").columns:
        df = clean_text_column(df, col)
        df[col] = df[col].fillna("Unknown")

    df.to_csv(f"{OUTPUT_PATH}/skill_prerequisites_processed.csv", index=False)

if __name__ == "__main__":
    preprocess_student_performance()
    preprocess_roadmaps()
    preprocess_courses()
    preprocess_prerequisites()

    print("All datasets preprocessed successfully.")