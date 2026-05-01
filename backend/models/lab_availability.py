"""
models/lab_availability.py
Many-to-many between Lab and TimeSlot with extra metadata.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

from extensions import db

if TYPE_CHECKING:
    from .lab import Lab
    from .time_slot import TimeSlot


class LabAvailability(db.Model):
    """Many-to-many between Lab and TimeSlot with extra metadata."""
    __tablename__ = "lab_availabilities"

    id          = db.Column(db.Integer, primary_key=True)
    lab_id      = db.Column(db.Integer, db.ForeignKey("labs.id"),       nullable=False)
    timeslot_id = db.Column(db.Integer, db.ForeignKey("time_slots.id"), nullable=False)

    lab       = db.relationship("Lab",      back_populates="availabilities")
    time_slot = db.relationship("TimeSlot", back_populates="lab_availabilities")

    __table_args__ = (
        db.UniqueConstraint("lab_id", "timeslot_id", name="uq_lab_timeslot"),
    )
