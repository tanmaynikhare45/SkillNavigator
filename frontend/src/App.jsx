import { useState } from "react";
import StudentForm from "./components/StudentForm";
import Roadmap from "./components/Roadmap";
import CourseList from "./components/CourseList";
import ProgressCard from "./components/ProgressCard";

function App() {
  const [recommendation, setRecommendation] = useState(null);

  return (
    <div>
      <h1>Personalized Learning System</h1>
      <p>Adaptive Learning Recommendation Platform</p>

      <StudentForm setRecommendation={setRecommendation} />

      {recommendation && (
        <>
          <ProgressCard recommendation={recommendation} />

          <CourseList
            courses={recommendation.recommended_courses}
          />

          <Roadmap roadmap={recommendation.roadmap} />
        </>
      )}
    </div>
  );
}

export default App;