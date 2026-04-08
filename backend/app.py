import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

# Fetch the database URL from the environment variables (provided by Docker)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///fallback.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize the database
db = SQLAlchemy(app)

@app.route('/')
def index():
    return "System Online: EDS Backend is running!"

if __name__ == '__main__':
    # Run the app, listening on all available IP addresses
    app.run(host='0.0.0.0', port=5000, debug=True)
