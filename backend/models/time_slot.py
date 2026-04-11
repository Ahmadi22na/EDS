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
        "Session",
        back_populates="time_slot",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<TimeSlot {self.start_time} to {self.end_time}>"
