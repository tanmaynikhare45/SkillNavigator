function Roadmap({ roadmap }) {
    if (!roadmap || roadmap.length === 0) {
        return null;
    }

    return (
        <div>
        <h2>Personalized Learning Roadmap</h2>

        {roadmap.map((item, index) => (
            <div key={index}>
            <h3>
                {item.sequence_no}. {item.skill_name}
            </h3>

            <p>Phase: {item.phase_name}</p>
            <p>Status: {item.status}</p>
            <p>Estimated Weeks: {item.estimated_weeks}</p>

            {item.status === "locked" && (
                <p>
                Missing Prerequisites:{" "}
                {item.missing_prerequisites.join(", ")}
                </p>
            )}
            </div>
        ))}
        </div>
    );
}

export default Roadmap;