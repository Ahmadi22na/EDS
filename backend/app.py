import os

import models  # noqa F401
from core.database import db
from flask import Flask
from flask_sqlalchemy import SQLAlchemy  # noqa F401
from sqlalchemy import text

app = Flask(__name__)

# Fetch the database URL from the environment variables (provided by Docker)
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "sqlite:///fallback.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Initialize the database
db.init_app(app)


# Create all database tables when app module loads
with app.app_context():
    db.create_all()
    print("Database tables created!")


# Validate connection once on first request
try:
    with app.app_context():
        db.session.execute(text("SELECT 1"))
        db.session.commit()
        print("Database connection successful!")
except Exception as e:
    print(f"Database connection failed: {str(e)}")
    raise


@app.route("/")
def index():
    return "System Online: EDS Backend is running!"
