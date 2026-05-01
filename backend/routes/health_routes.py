"""
routes/health_routes.py
========================
Health and readiness endpoints.
"""

from flask import Blueprint, jsonify
from extensions import db

health_bp = Blueprint("health", __name__)


@health_bp.route("/health", methods=["GET"])
def health():
    try:
        db.session.execute(db.text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    status = "ok" if db_ok else "degraded"
    return jsonify({"status": status, "db": db_ok}), 200 if db_ok else 503


@health_bp.route("/", methods=["GET"])
def root():
    return jsonify(
        {
            "service": "Smart Exam Distribution System (EDS)",
            "version": "1.0.0",
            "docs": "/api/health",
        }
    ), 200
