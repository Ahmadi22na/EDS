"""
EDS ORM Models
==============
Each model lives in its own file. This __init__.py re-exports everything
so that `from models import Course, Session, ...` continues to work
throughout the rest of the project.

Import order matters: tables with no FKs first, then dependents.
"""

# 1. No foreign-key dependencies
from .time_slot import TimeSlot
from .lab import Lab
from .course import Course

# 2. Depend on lab/timeslot
from .lab_availability import LabAvailability
from .device import Device

# 3. Depend on course
from .section import Section

# 4. Depend on section
from .student import Student

# 5. Depend on course + lab + timeslot
from .session import Session

# 6. Depend on student + session + device
from .student_session import StudentSession

__all__ = [
    "TimeSlot",
    "Lab",
    "LabAvailability",
    "Device",
    "Course",
    "Section",
    "Student",
    "Session",
    "StudentSession",
]
