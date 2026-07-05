function CourseList({ courses }) {
    if (!courses || courses.length === 0) {
        return (
        <div>
            <h2>Recommended Courses</h2>
            <p>No matching course found in the dataset.</p>
        </div>
        );
    }

    return (
        <div>
        <h2>Recommended Courses</h2>

        {courses.map((course, index) => (
            <div key={index}>
            <h3>{course.course_title}</h3>
            <p>Platform: {course.platform}</p>
            <p>Rating: {course.rating}</p>
            <p>Duration: {course.duration_hours} hours</p>
            <p>Free: {String(course.is_free)}</p>
            </div>
        ))}
        </div>
    );
}

export default CourseList;