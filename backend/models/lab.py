from core.database import db


class Lab(db.Model):
    __tablename__ = "labs"

    lab_id = db.Column(db.Integer, primary_key=True)
    lab_name = db.Column(db.String(100), unique=True, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)

    # Relationships
    sessions = db.relationship(
        "Session", backref="lab", lazy=True, cascade="all, delete-orphan"
    )
    devices = db.relationship(
        "Device", backref="lab", lazy=True, cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Lab {self.lab_name}>"


class Device(db.Model):
    __tablename__ = "devices"

    device_id = db.Column(db.Integer, primary_key=True)
    device_number = db.Column(db.String(100), unique=True, nullable=False)
    lab_id = db.Column(db.Integer, db.ForeignKey("labs.lab_id"), nullable=False)

    # Relationships
    lab = db.relationship("Lab", backref="devices")
    student_sessions = db.relationship("StudentSession", backref="device", lazy=True)

    def __repr__(self):
        return f"<Device {self.device_number} in Lab {self.lab.lab_name}>"
