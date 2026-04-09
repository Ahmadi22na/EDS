from app import db


class Student(db.Model):
    __tablename__ = "students"

    student_id = db.Column(db.Integer, primary_key=True)
    student_name = db.Column(db.String(100), unique=True, nullable=False)
    section_id = db.Column(
        db.Integer, db.ForeignKey("sections.section_id"), nullable=False
    )

    # Relationships
    sessions = db.relationship(
        "Session", backref="course", lazy=True, cascade="all, delete-orphan"
    )
    sections = db.relationship(
        "Section", backref="course", lazy=True, cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Course {self.course_name}>"
