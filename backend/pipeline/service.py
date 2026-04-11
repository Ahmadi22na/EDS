"""
service.py - Entry point for the data preparation pipeline.

Orchestrates loaders and transformers to produce a unified data structure
ready for consumption by the Macro and Micro scheduling algorithms.
"""

from pipeline.loaders import load_students, load_courses, load_labs
from pipeline.transformers import group_students_by_course


def prepare_data() -> dict:
    """
    Load all data from the database, apply transformations,
    and return a unified structure for the scheduling algorithms.

    Returns:
        {
            "students": [...],          # flat list of all students
            "courses": [...],           # flat list of all courses
            "labs": [...],              # flat list of all labs
            "course_students": {        # students grouped by course_id
                "CS101": [student1, ...],
                ...
            }
        }
    """
    # --- Load ---
    students = load_students()
    courses = load_courses()
    labs = load_labs()

    # --- Transform ---
    course_students = group_students_by_course(students)

    # --- Assemble ---
    return {
        "students": students,
        "courses": courses,
        "labs": labs,
        "course_students": course_students,
    }


if __name__ == "__main__":
    data = prepare_data()

    print(f"Loaded {len(data['students'])} students")
    print(f"Loaded {len(data['courses'])} courses")
    print(f"Loaded {len(data['labs'])} labs")
    print(f"Course groupings: {list(data['course_students'].keys())}")
    print()
    print("Full data structure:")
    print(data)
