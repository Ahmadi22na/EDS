from core.database import db


class Session(db.Model):
    __tablename__ = "sessions"

    session_id = db.Column(db.Integer, primary_key=True)
    session_number = db.Column(db.Integer, nullable=False)

    course_id = db.Column(
        db.Integer, db.ForeignKey("courses.course_id"), nullable=False
    )

    lab_id = db.Column(
        db.Integer, db.ForeignKey("labs.lab_id"), nullable=False
    )

    timeslot_id = db.Column(
        db.Integer, db.ForeignKey("time_slots.timeslot_id"), nullable=False
    )

    start_time = db.Column(db.DateTime, nullable=True)
    end_time = db.Column(db.DateTime, nullable=True)

    # Relationships
    course = db.relationship(
        "Course",
        back_populates="sessions"
    )

    lab = db.relationship(
        "Lab",
        back_populates="sessions"
    )

    time_slot = db.relationship(
        "TimeSlot",
        back_populates="sessions"
    )

    student_sessions = db.relationship(
        "StudentSession",
        back_populates="session",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Session {self.session_id}>"