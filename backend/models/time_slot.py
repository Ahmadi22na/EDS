"""
models/time_slot.py
Represents one available time block for an exam.
"""
from __future__ import annotations
from typing import TYPE_CHECKING, List

from extensions import db

if TYPE_CHECKING:
    from .lab_availability import LabAvailability
    from .session import Session


class TimeSlot(db.Model):
    """
    Represents one available time block for an exam.
    Labs declare which TimeSlots they are available for.
    Courses are assigned to one TimeSlot after macro-scheduling.
    """
    __tablename__ = "time_slots"
    __allow_unmapped__ = True

    id         = db.Column(db.Integer, primary_key=True)
    date       = db.Column(db.Date,    nullable=False)
    day_name   = db.Column(db.String(16), nullable=False)   # e.g. "Monday"
    start_time = db.Column(db.String(8),  nullable=False)   # "09:00"
    end_time   = db.Column(db.String(8),  nullable=False)   # "11:00"
    duration_h = db.Column(db.Float,  nullable=False)       # derived hours

    __table_args__ = (
        db.UniqueConstraint("date", "start_time", "end_time", name="uq_timeslot"),
    )

    # relationships (back-populated below)
    lab_availabilities: List["LabAvailability"] = db.relationship(
        "LabAvailability", back_populates="time_slot", cascade="all, delete-orphan"
    )
    sessions: List["Session"] = db.relationship(
        "Session", back_populates="time_slot"
    )

    def __repr__(self):
        return f"<TimeSlot {self.date} {self.start_time}-{self.end_time}>"

    def to_dict(self):
        return {
            "id":         self.id,
            "date":       str(self.date),
            "day_name":   self.day_name,
            "start_time": self.start_time,
            "end_time":   self.end_time,
            "duration_h": self.duration_h,
        }
