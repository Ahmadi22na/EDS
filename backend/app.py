import os

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text

app = Flask(__name__)

# Fetch the database URL from the environment variables (provided by Docker)
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "sqlite:///fallback.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Initialize the database
db = SQLAlchemy(app)


def validate_db_connection():
    """Validate database connection on startup"""
    try:
        with app.app_context():
            # Try to execute a simple query
            db.session.execute(text("SELECT 1"))
            db.session.commit()
            print("Database connection successful!")
            return True
    except Exception as e:
        print(f"Database connection failed: {str(e)}")
        return False


@app.route("/")
def index():
    return "System Online: EDS Backend is running!"


if __name__ == "__main__":
    # Validate database connection before running the app
    if validate_db_connection():
        print("Starting EDS Backend...")
        app.run(host="0.0.0.0", port=5000, debug=True)
    else:
        print("Failed to connect to database. Check your DATABASE_URL configuration.")
        exit(1)
