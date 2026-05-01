"""
models/lab.py
Physical computer lab.
"""
from __future__ import annotations
from typing import TYPE_CHECKING, List

from extensions import db

if TYPE_CHECKING:
    from .lab_availability import LabAvailability
    from .device import Device
    from .session import Session


class Lab(db.Model):
    """Physical computer lab."""
    __tablename__ = "labs"
    __allow_unmapped__ = True

    id         = db.Column(db.Integer, primary_key=True)
    lab_name   = db.Column(db.String(128), nullable=False)
    lab_number = db.Column(db.String(32),  nullable=False, unique=True)
    capacity   = db.Column(db.Integer, nullable=False)

    availabilities: List["LabAvailability"] = db.relationship(
        "LabAvailability", back_populates="lab", cascade="all, delete-orphan"
    )
    devices: List["Device"] = db.relationship(
        "Device", back_populates="lab", cascade="all, delete-orphan"
    )
    sessions: List["Session"] = db.relationship(
        "Session", back_populates="lab"
    )

    def __repr__(self):
        return f"<Lab {self.lab_number} cap={self.capacity}>"

    def to_dict(self):
        return {
            "id":         self.id,
            "lab_name":   self.lab_name,
            "lab_number": self.lab_number,
            "capacity":   self.capacity,
        }
