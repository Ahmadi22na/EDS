"""
models/course.py
University course that needs exam scheduling.
"""
from __future__ import annotations
from datetime import datetime
from typing import TYPE_CHECKING, List

from extensions import db

if TYPE_CHECKING:
    from .section import Section
    from .session import Session


class Course(db.Model):
    """University course that needs exam scheduling."""
    __tablename__ = "courses"
    __allow_unmapped__ = True

    id                 = db.Column(db.Integer, primary_key=True)
    course_name        = db.Column(db.String(256), nullable=False)
    course_code        = db.Column(db.String(32),  nullable=False, unique=True)
    number_of_students = db.Column(db.Integer, nullable=False)
    exam_duration      = db.Column(db.Float,   nullable=False)   # hours
    is_scheduled       = db.Column(db.Boolean, default=False)
    created_at         = db.Column(db.DateTime, default=datetime.utcnow)

    sections: List["Section"] = db.relationship(
        "Section", back_populates="course", cascade="all, delete-orphan"
    )
    sessions: List["Session"] = db.relationship(
        "Session", back_populates="course"
    )

    def __repr__(self):
        return f"<Course {self.course_code}>"

    def to_dict(self):
        return {
            "id":                  self.id,
            "course_name":         self.course_name,
            "course_code":         self.course_code,
            "number_of_students":  self.number_of_students,
            "exam_duration":       self.exam_duration,
            "is_scheduled":        self.is_scheduled,
        }
