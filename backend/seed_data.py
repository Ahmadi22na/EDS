import os
from flask import Flask
from core.database import db
from models.course import Course, Section
from models.lab import Lab, Device
from models.student import Student
from models.time_slot import TimeSlot

app = Flask(__name__)

# Use environment variables (from .env file loaded by docker-compose)
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "postgresql://user:password@db:5432/eds_db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)


with app.app_context():
    db.drop_all()
    db.create_all()

    # Create Courses
    c1 = Course(course_id=1, course_name="Algorithms", exam_duration=60)
    c2 = Course(course_id=2, course_name="Calculus", exam_duration=90)

    db.session.add_all([c1, c2])

    # Create Sections
    s1 = Section(section_id=1, section_number=1, course=c1)
    s2 = Section(section_id=2, section_number=1, course=c2)

    db.session.add_all([s1, s2])

    # Create Labs
    l1 = Lab(lab_id=1, lab_name="Lab A", capacity=30)
    l2 = Lab(lab_id=2, lab_name="Lab B", capacity=25)

    db.session.add_all([l1, l2])

    # Create Devices
    d1 = Device(device_id=1, device_number="PC1", lab=l1)
    d2 = Device(device_id=2, device_number="PC2", lab=l1)

    db.session.add_all([d1, d2])

    # Create Students
    students = [
        Student(student_id=1, student_name="Ahmad", section=s1),
        Student(student_id=2, student_name="Sara", section=s1),
        Student(student_id=3, student_name="Ali", section=s2),
        Student(student_id=4, student_name="Lina", section=s2),
    ]

    db.session.add_all(students)

    db.session.commit()

    print("✓ Seed data inserted successfully!")