function ProgressCard({ recommendation }) {
    if (!recommendation) {
        return null;
    }

    return (
        <div>
        <h2>Learning Progress</h2>

        <p>Career Goal: {recommendation.target_role}</p>

        <p>
            Completed Skills: {recommendation.completed_skills_count} /{" "}
            {recommendation.total_skills_count}
        </p>

        <p>Progress: {recommendation.progress_percentage}%</p>

        <p>
            ML Predicted Skill: {recommendation.ml_predicted_next_skill}
        </p>

        <h3>
            Recommended Next Skill:{" "}
            {recommendation.recommended_next_skill}
        </h3>
        </div>
    );
}

export default ProgressCard;