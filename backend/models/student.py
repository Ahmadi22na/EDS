from core.database import db


class Student(db.Model):
    __tablename__ = "students"

    student_id = db.Column(db.Integer, primary_key=True)
    student_name = db.Column(db.String(100), unique=True, nullable=False)
    section_id = db.Column(
        db.Integer, db.ForeignKey("sections.section_id"), nullable=False
    )

    # Relationships
    section = db.relationship("Section", backref="students", lazy=True)
    student_sessions = db.relationship("StudentSession", backref="student", lazy=True)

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
    device_id = db.Column(db.Integer, db.ForeignKey("devices.device_id"), nullable=True)

    # Relationships
    student = db.relationship("Student", backref="student_sessions", lazy=True)
    session = db.relationship("Session", backref="student_sessions", lazy=True)
    device = db.relationship("Device", backref="student_sessions", lazy=True)

    def __repr__(self):
        return f"<StudentSession Student {self.student.student_name} in Session {self.session.session_id}>"
