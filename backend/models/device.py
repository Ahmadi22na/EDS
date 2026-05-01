"""
models/device.py
Individual workstation inside a lab.
"""
from __future__ import annotations
from typing import TYPE_CHECKING, List

from extensions import db

if TYPE_CHECKING:
    from .lab import Lab
    from .student_session import StudentSession


class Device(db.Model):
    """Individual workstation inside a lab."""
    __tablename__ = "devices"
    __allow_unmapped__ = True

    id            = db.Column(db.Integer, primary_key=True)
    lab_id        = db.Column(db.Integer, db.ForeignKey("labs.id"), nullable=False)
    device_number = db.Column(db.Integer, nullable=False)   # seat number within lab
    is_active     = db.Column(db.Boolean, default=True)

    lab = db.relationship("Lab", back_populates="devices")
    student_sessions: List["StudentSession"] = db.relationship(
        "StudentSession", back_populates="device"
    )

    __table_args__ = (
        db.UniqueConstraint("lab_id", "device_number", name="uq_lab_device"),
    )

    def __repr__(self):
        return f"<Device lab={self.lab_id} #{self.device_number}>"

    def to_dict(self):
        return {
            "id":            self.id,
            "lab_id":        self.lab_id,
            "device_number": self.device_number,
            "is_active":     self.is_active,
        }
