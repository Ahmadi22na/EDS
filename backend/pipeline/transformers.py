"""
transformers.py - Pure transformation functions.
No database access. Input: raw dicts. Output: structured data.
"""

from collections import defaultdict


def group_students_by_course(students: list[dict]) -> dict[str, list[dict]]:
    """
    Group students by their course_id.

    Input:
        students: list of student dicts (each with a 'course_id' key)

    Output:
        {
            "CS101": [student1, student2],
            "MATH201": [student3],
            ...
        }
    """
    grouped = defaultdict(list)

    for student in students:
        course_id = student.get("course_id")
        if course_id is not None:
            grouped[str(course_id)].append(student)

    return dict(grouped)


def index_by_id(items: list[dict]) -> dict:
    """
    Helper: convert a list of dicts into a dict keyed by 'id'.
    Useful for quick lookups.

    Example:
        [{"id": 1, "name": "Lab A", "capacity": 30}]
        → {1: {"id": 1, "name": "Lab A", "capacity": 30}}
    """
    return {item["id"]: item for item in items}
