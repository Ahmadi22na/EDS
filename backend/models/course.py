from core.database import db


class Course(db.Model):
    __tablename__ = "courses"

    course_id = db.Column(db.Integer, primary_key=True)
    course_name = db.Column(db.String(100), unique=True, nullable=False)
    exam_duration = db.Column(db.Integer, nullable=False)
    requires_random_seating = db.Column(db.Boolean, default=False)

    # Relationships
    sessions = db.relationship(
        "Session",
        back_populates="course",
        cascade="all, delete-orphan"
    )

    sections = db.relationship(
        "Section",
        back_populates="course",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Course {self.course_name}>"


class Section(db.Model):
    __tablename__ = "sections"

    section_id = db.Column(db.Integer, primary_key=True)
    section_number = db.Column(db.Integer, nullable=False)
    course_id = db.Column(
        db.Integer, db.ForeignKey("courses.course_id"), nullable=False
    )

    # Relationships
    course = db.relationship(
        "Course",
        back_populates="sections"
    )

    students = db.relationship(
        "Student",
        back_populates="section",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Section {self.section_number} for Course {self.course.course_name}>"