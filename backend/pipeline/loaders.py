"""
loaders.py - Responsible for reading data from the database via SQLAlchemy.
All operations are strictly read-only.
"""

from core.database import get_session
from models.student import Student
from models.course import Course
from models.lab import Lab


def load_students() -> list[dict]:
    """
    Load all students from the database and return as a list of dicts.
    """
    with get_session() as session:
        students = session.query(Student).all()
        return [
            {
                "id": s.id,
                "name": s.name,
                "course_id": s.course_id,
                "section": s.section,
            }
            for s in students
        ]


def load_courses() -> list[dict]:

    """
    Load all courses from the database and return as a list of dicts.
    """
    
    with get_session() as session:
        courses = session.query(Course).all()
        return [
            {
                "id": c.id,
                "name": c.name,
            }
            for c in courses
        ]


def load_labs() -> list[dict]:

    """
    Load all labs from the database and return as a list of dicts.
    """

    with get_session() as session:
        labs = session.query(Lab).all()
        return [
            {
                "id": l.id,
                "capacity": l.capacity,
            }
            for l in labs
        ]