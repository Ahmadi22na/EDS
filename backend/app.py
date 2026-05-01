"""
Smart Exam Distribution System (EDS)
Main Flask Application Entry Point
"""

import logging
import os

from extensions import db
from flask import Flask
from flask_cors import CORS
from flask_migrate import Migrate
from routes.export_routes import export_bp
from routes.health_routes import health_bp
from routes.schedule_routes import schedule_bp
from routes.upload_routes import upload_bp

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
)
logger = logging.getLogger(__name__)


def create_app(config_name: str = None) -> Flask:
    """Application factory pattern."""
    app = Flask(__name__)

    # ── Config ──────────────────────────────────────────────────────────────
    config_name = config_name or os.getenv("FLASK_ENV", "development")
    app.config.from_object(f"config.{config_name.capitalize()}Config")

    # ── Create I/O Folder ───────────────────────────────────────────────────
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["OUTPUT_FOLDER"], exist_ok=True)

    # ── Extensions ──────────────────────────────────────────────────────────
    db.init_app(app)
    Migrate(app, db)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # ── Blueprints ──────────────────────────────────────────────────────────
    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(upload_bp, url_prefix="/api")
    app.register_blueprint(schedule_bp, url_prefix="/api")
    app.register_blueprint(export_bp, url_prefix="/api")

    # ── DB init ─────────────────────────────────────────────────────────────
    with app.app_context():
        db.create_all()
        logger.info("Database tables ensured.")

    logger.info("EDS application created in '%s' mode.", config_name)
    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
