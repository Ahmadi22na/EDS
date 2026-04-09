from core.database import db


class TimeSlot(db.Model):
    __tablename__ = "time_slots"

    timeslot_id = db.Column(db.Integer, primary_key=True)
    exam_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    is_available = db.Column(db.Boolean, default=False)

    # Relationships
    sessions = db.relationship(
        "Session", backref="time_slot", lazy=True, cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<TimeSlot {self.start_time} to {self.end_time}>"


class Session(db.Model):
    __tablename__ = "sessions"

    session_id = db.Column(db.Integer, primary_key=True)
    session_number = db.Column(db.Integer, nullable=False)
    course_id = db.Column(
        db.Integer, db.ForeignKey("courses.course_id"), nullable=False
    )
    lab_id = db.Column(db.Integer, db.ForeignKey("labs.lab_id"), nullable=False)
    timeslot_id = db.Column(
        db.Integer, db.ForeignKey("time_slots.timeslot_id"), nullable=False
    )

    # Relationships
    course = db.relationship("Course", backref="sessions")
    lab = db.relationship("Lab", backref="sessions")
    time_slot = db.relationship("TimeSlot", backref="sessions")

    def __repr__(self):
        return f"<Session for Course {self.course.course_name} in Lab {self.lab.lab_name} at {self.time_slot.start_time}>"
