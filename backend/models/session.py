"""
models/session.py
One exam sitting in one lab at one time for one course.
"""
from __future__ import annotations
from typing import TYPE_CHECKING, List

from extensions import db

if TYPE_CHECKING:
    from .course import Course
    from .lab import Lab
    from .time_slot import TimeSlot
    from .student_session import StudentSession


class Session(db.Model):
    """
    One exam session = a course sitting in a specific lab during a specific
    time slot.  Created by macro-scheduler, populated by micro-scheduler.
    
    actual_start and actual_end store the real exam window (subset of timeslot).
    """
    __tablename__ = "sessions"
    __allow_unmapped__ = True

    id                 = db.Column(db.Integer, primary_key=True)
    course_id          = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False)
    lab_id             = db.Column(db.Integer, db.ForeignKey("labs.id"),    nullable=False)
    timeslot_id        = db.Column(db.Integer, db.ForeignKey("time_slots.id"), nullable=False)
    capacity_used      = db.Column(db.Integer, default=0)
    is_micro_scheduled = db.Column(db.Boolean, default=False)

    # Actual exam window within the timeslot (Tasks 2 & 6)
    actual_start = db.Column(db.String(8), nullable=True)   # "09:10"
    actual_end   = db.Column(db.String(8), nullable=True)   # "09:50"
    session_index = db.Column(db.Integer, default=0)        # ordering within slot

    course: "Course" = db.relationship("Course", back_populates="sessions")
    lab: "Lab" = db.relationship("Lab", back_populates="sessions")
    time_slot: "TimeSlot" = db.relationship("TimeSlot", back_populates="sessions")
    student_sessions: List["StudentSession"] = db.relationship(
        "StudentSession", back_populates="session", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Session course={self.course_id} lab={self.lab_id} ts={self.timeslot_id}>"

    def to_dict(self):
        return {
            "id":                 self.id,
            "course_id":          self.course_id,
            "lab_id":             self.lab_id,
            "timeslot_id":        self.timeslot_id,
            "capacity_used":      self.capacity_used,
            "is_micro_scheduled": self.is_micro_scheduled,
            "actual_start":       self.actual_start,
            "actual_end":         self.actual_end,
            "session_index":      self.session_index,
        }
