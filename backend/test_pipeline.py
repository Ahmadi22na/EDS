from flask import Flask
from core.database import db
from pipeline.main import prepare_data

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "postgresql://user:password@localhost/db_name"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

with app.app_context():
    data = prepare_data()

    print("Students:", len(data["students"]))
    print("Courses:", len(data["courses"]))
    print("Labs:", len(data["labs"]))
    print("Course Students:", data["course_students"])