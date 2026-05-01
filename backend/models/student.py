"""
models/student.py
Enrolled student.
"""
from __future__ import annotations
from typing import TYPE_CHECKING, List

from extensions import db

if TYPE_CHECKING:
    from .section import Section
    from .student_session import StudentSession


class Student(db.Model):
    """Enrolled student."""
    __tablename__ = "students"
    __allow_unmapped__ = True

    id           = db.Column(db.Integer, primary_key=True)
    student_id   = db.Column(db.String(64), nullable=False, unique=True)
    student_name = db.Column(db.String(256), nullable=False)
    section_id   = db.Column(db.Integer, db.ForeignKey("sections.id"), nullable=True)

    section: "Section" = db.relationship("Section", back_populates="students")
    student_sessions: List["StudentSession"] = db.relationship(
        "StudentSession", back_populates="student"
    )

    def __repr__(self):
        return f"<Student {self.student_id}>"

    def to_dict(self):
        return {
            "id":           self.id,
            "student_id":   self.student_id,
            "student_name": self.student_name,
            "section_id":   self.section_id,
        }
