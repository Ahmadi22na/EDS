# Import all models here so they can be easily imported
# These imports happen AFTER db is created in app.py
from .course import Course, Section
from .lab import Device, Lab
from .student import Student, StudentSession
from .time_slot import TimeSlot
from .session import Session

__all__ = [
    "Course",
    "Section",
    "Lab",
    "Device",
    "TimeSlot",
    "Session",
    "Student",
    "StudentSession",
]
