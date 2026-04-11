from core.database import db


class Student(db.Model):
    __tablename__ = "students"

    student_id = db.Column(db.Integer, primary_key=True)
    student_name = db.Column(db.String(100), nullable=False)

    section_id = db.Column(
        db.Integer, db.ForeignKey("sections.section_id"), nullable=False
    )

    # Relationships
    section = db.relationship(
        "Section",
        back_populates="students"
    )

    student_sessions = db.relationship(
        "StudentSession",
        back_populates="student",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Student {self.student_name}>"


class StudentSession(db.Model):
    __tablename__ = "student_sessions"

    id = db.Column(db.Integer, primary_key=True)

    student_id = db.Column(
        db.Integer, db.ForeignKey("students.student_id"), nullable=False
    )

    session_id = db.Column(
        db.Integer, db.ForeignKey("sessions.session_id"), nullable=False
    )

    device_id = db.Column(
        db.Integer, db.ForeignKey("devices.device_id"), nullable=True
    )

    # Relationships
    student = db.relationship(
        "Student",
        back_populates="student_sessions"
    )

    session = db.relationship(
        "Session",
        back_populates="student_sessions"
    )

    device = db.relationship(
        "Device",
        back_populates="student_sessions"
    )

    def __repr__(self):
        return f"<StudentSession student={self.student_id} session={self.session_id}>"