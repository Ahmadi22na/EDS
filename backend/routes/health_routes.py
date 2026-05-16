from extensions import db
from flask import Blueprint, jsonify

health_bp = Blueprint("health", __name__)


@health_bp.route("/health", methods=["GET"])
def health():
    try:
        db.session.execute(db.text("SELECT 1"))
        return jsonify({"status": "ok", "db": True}), 200
    except Exception:
        return jsonify({"status": "degraded", "db": False}), 503


@health_bp.route("/", methods=["GET"])
def root():
    return jsonify({"service": "EDS System", "status": "running"}), 200
