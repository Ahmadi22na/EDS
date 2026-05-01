"""
models/student_session.py
Final micro-assignment: one student seated at one device inside one session.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

from extensions import db

if TYPE_CHECKING:
    from .student import Student
    from .session import Session
    from .device import Device


class StudentSession(db.Model):
    """
    The final micro-assignment: one student is seated at one device
    inside one session.
    """
    __tablename__ = "student_sessions"
    __allow_unmapped__ = True

    id            = db.Column(db.Integer, primary_key=True)
    student_id_fk = db.Column("student_id", db.Integer, db.ForeignKey("students.id"), nullable=False)
    session_id    = db.Column(db.Integer, db.ForeignKey("sessions.id"),  nullable=False)
    device_id     = db.Column(db.Integer, db.ForeignKey("devices.id"),   nullable=False)

    student: "Student" = db.relationship("Student", back_populates="student_sessions")
    session: "Session" = db.relationship("Session", back_populates="student_sessions")
    device: "Device"   = db.relationship("Device",  back_populates="student_sessions")

    __table_args__ = (
        db.UniqueConstraint("session_id", "device_id", name="uq_session_device"),
        db.UniqueConstraint("student_id", "session_id", name="uq_student_session"),
    )

    def __repr__(self):
        return f"<StudentSession stu={self.student_id_fk} ses={self.session_id} dev={self.device_id}>"

    def to_dict(self):
        return {
            "id":         self.id,
            "student_id": self.student_id_fk,
            "session_id": self.session_id,
            "device_id":  self.device_id,
        }
