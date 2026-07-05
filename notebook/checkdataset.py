import pandas as pd

files = [
    "career_roadmaps.csv",
    "courses.csv",
    "skill_prerequisites.csv",
    "student_performance.csv"
]

for file in files:
    df = pd.read_csv(f"../data/{file}")

    print("\n" + "=" * 60)
    print(file)
    print("Rows, Columns:", df.shape)
    print("\nColumn Names:")
    print(df.columns.tolist())
    print("\nFirst 5 rows:")
    print(df.head())
    print("\nMissing Values:")
    print(df.isnull().sum())