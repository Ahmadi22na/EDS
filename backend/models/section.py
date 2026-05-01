"""
models/section.py
Course section (e.g. Section 1, Section 2).
"""
from __future__ import annotations
from typing import TYPE_CHECKING, List

from extensions import db

if TYPE_CHECKING:
    from .course import Course
    from .student import Student


class Section(db.Model):
    """Course section (e.g. Section 1, Section 2)."""
    __tablename__ = "sections"
    __allow_unmapped__ = True

    id             = db.Column(db.Integer, primary_key=True)
    course_id      = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False)
    section_number = db.Column(db.String(16), nullable=False)

    course: "Course" = db.relationship("Course", back_populates="sections")
    students: List["Student"] = db.relationship(
        "Student", back_populates="section"
    )

    __table_args__ = (
        db.UniqueConstraint("course_id", "section_number", name="uq_course_section"),
    )

    def __repr__(self):
        return f"<Section {self.section_number} course={self.course_id}>"

    def to_dict(self):
        return {
            "id":             self.id,
            "course_id":      self.course_id,
            "section_number": self.section_number,
        }
