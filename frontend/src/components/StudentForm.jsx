import { useEffect, useState } from "react";
import { getRoles, getRecommendation } from "../services/api";

function StudentForm({ setRecommendation }) {
    const [roles, setRoles] = useState([]);
    const [loading, setLoading] = useState(false);

    const [formData, setFormData] = useState({
        branch: "CSE",
        year: 1,
        semester: 1,
        cgpa: 7.5,
        programming_score: 55,
        math_score: 60,
        logical_reasoning_score: 58,
        study_hours_per_week: 10,
        learning_style: "Video",
        learning_pace: "Medium",
        skill_level: "Beginner",
        interest_area: "Artificial Intelligence",
        target_role: "",
        assessment_score: 60,
        completion_rate: 20,
        completed_skills: ""
    });

    useEffect(() => {
        getRoles()
        .then((response) => {
            setRoles(response.data.roles);

            if (response.data.roles.length > 0) {
            setFormData((oldData) => ({
                ...oldData,
                target_role: response.data.roles[0]
            }));
            }
        })
        .catch((error) => {
            console.error("Unable to load roles:", error);
        });
    }, []);

    function handleChange(event) {
        const { name, value } = event.target;

        setFormData({
        ...formData,
        [name]: value
        });
    }

    async function handleSubmit(event) {
        event.preventDefault();

        setLoading(true);

        try {
        const requestData = {
            ...formData,
            year: Number(formData.year),
            semester: Number(formData.semester),
            cgpa: Number(formData.cgpa),
            programming_score: Number(formData.programming_score),
            math_score: Number(formData.math_score),
            logical_reasoning_score: Number(formData.logical_reasoning_score),
            study_hours_per_week: Number(formData.study_hours_per_week),
            assessment_score: Number(formData.assessment_score),
            completion_rate: Number(formData.completion_rate),
            completed_skills: formData.completed_skills
            .split(",")
            .map((skill) => skill.trim())
            .filter((skill) => skill !== "")
        };

        const response = await getRecommendation(requestData);

        setRecommendation(response.data);
        } catch (error) {
        alert(
            error.response?.data?.error ||
            "Unable to generate recommendation."
        );
        } finally {
        setLoading(false);
        }
    }

    return (
        <form onSubmit={handleSubmit}>
        <h2>Student Profile</h2>

        <label>Branch</label>
        <input
            name="branch"
            value={formData.branch}
            onChange={handleChange}
        />

        <label>Year</label>
        <input
            type="number"
            name="year"
            value={formData.year}
            onChange={handleChange}
        />

        <label>Semester</label>
        <input
            type="number"
            name="semester"
            value={formData.semester}
            onChange={handleChange}
        />

        <label>CGPA</label>
        <input
            type="number"
            step="0.1"
            name="cgpa"
            value={formData.cgpa}
            onChange={handleChange}
        />

        <label>Programming Score</label>
        <input
            type="number"
            name="programming_score"
            value={formData.programming_score}
            onChange={handleChange}
        />

        <label>Math Score</label>
        <input
            type="number"
            name="math_score"
            value={formData.math_score}
            onChange={handleChange}
        />

        <label>Logical Reasoning Score</label>
        <input
            type="number"
            name="logical_reasoning_score"
            value={formData.logical_reasoning_score}
            onChange={handleChange}
        />

        <label>Study Hours Per Week</label>
        <input
            type="number"
            name="study_hours_per_week"
            value={formData.study_hours_per_week}
            onChange={handleChange}
        />

        <label>Learning Style</label>
        <select
            name="learning_style"
            value={formData.learning_style}
            onChange={handleChange}
        >
            <option>Video</option>
            <option>Reading</option>
            <option>Hands-on</option>
        </select>

        <label>Learning Pace</label>
        <select
            name="learning_pace"
            value={formData.learning_pace}
            onChange={handleChange}
        >
            <option>Slow</option>
            <option>Medium</option>
            <option>Fast</option>
        </select>

        <label>Skill Level</label>
        <select
            name="skill_level"
            value={formData.skill_level}
            onChange={handleChange}
        >
            <option>Beginner</option>
            <option>Intermediate</option>
            <option>Advanced</option>
        </select>

        <label>Interest Area</label>
        <input
            name="interest_area"
            value={formData.interest_area}
            onChange={handleChange}
        />

        <label>Target Role</label>
        <select
            name="target_role"
            value={formData.target_role}
            onChange={handleChange}
        >
            {roles.map((role) => (
            <option key={role} value={role}>
                {role}
            </option>
            ))}
        </select>

        <label>Assessment Score</label>
        <input
            type="number"
            name="assessment_score"
            value={formData.assessment_score}
            onChange={handleChange}
        />

        <label>Completion Rate</label>
        <input
            type="number"
            name="completion_rate"
            value={formData.completion_rate}
            onChange={handleChange}
        />

        <label>Completed Skills (comma separated)</label>
        <input
            name="completed_skills"
            placeholder="Example: Basic C, Git"
            value={formData.completed_skills}
            onChange={handleChange}
        />

        <button type="submit" disabled={loading}>
            {loading ? "Generating..." : "Generate Roadmap"}
        </button>
        </form>
    );
}

export default StudentForm;