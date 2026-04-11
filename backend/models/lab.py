from core.database import db


class Lab(db.Model):
    __tablename__ = "labs"

    lab_id = db.Column(db.Integer, primary_key=True)
    lab_name = db.Column(db.String(100), unique=True, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)

    # Relationships
    sessions = db.relationship(
        "Session",
        back_populates="lab",
        cascade="all, delete-orphan"
    )

    devices = db.relationship(
        "Device",
        back_populates="lab",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Lab {self.lab_name}>"


class Device(db.Model):
    __tablename__ = "devices"

    device_id = db.Column(db.Integer, primary_key=True)
    device_number = db.Column(db.String(100), unique=True, nullable=False)

    lab_id = db.Column(
        db.Integer, db.ForeignKey("labs.lab_id"), nullable=False
    )

    # Relationships
    lab = db.relationship(
        "Lab",
        back_populates="devices"
    )

    student_sessions = db.relationship(
        "StudentSession",
        back_populates="device"
    )

    def __repr__(self):
        return f"<Device {self.device_number}>"