"""
routes/upload_routes.py
========================
Handles all file upload endpoints.
"""

import logging
import os
import uuid
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request
from services import ServiceError, store_courses, store_labs, upload_students

logger = logging.getLogger(__name__)
upload_bp = Blueprint("upload", __name__)


def _allowed_file(filename: str) -> bool:
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in current_app.config["ALLOWED_EXTENSIONS"]
    )


def _save_upload(file) -> str:
    """Save uploaded file to UPLOAD_FOLDER with a UUID-safe name."""
    upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}_{file.filename}"
    path = upload_dir / safe_name
    file.save(str(path))
    return str(path)


# POST /api/upload-courses ==================================================


@upload_bp.route("/upload-courses", methods=["POST"])
def upload_courses():
    """
    Upload a courses Excel file.
    Form-data key: 'file'
    """
    if "file" not in request.files:
        return jsonify({"error": "No file part in request. Use key 'file'."}), 400

    file = request.files["file"]
    if file.filename == "" or not _allowed_file(file.filename):
        return jsonify({"error": "Invalid file. Upload .xlsx or .xls only."}), 400

    path = _save_upload(file)
    try:
        courses = store_courses(path)
    except ServiceError as e:
        return jsonify({"error": str(e)}), 422
    finally:
        os.unlink(path)

    return jsonify(
        {
            "message": f"{len(courses)} courses stored successfully.",
            "courses": [c.to_dict() for c in courses],
        }
    ), 201


# POST /api/upload-labs =====================================================


@upload_bp.route("/upload-labs", methods=["POST"])
def upload_labs():
    """
    Upload a labs Excel file.
    Form-data key: 'file'
    """
    if "file" not in request.files:
        return jsonify({"error": "No file part in request. Use key 'file'."}), 400

    file = request.files["file"]
    if file.filename == "" or not _allowed_file(file.filename):
        return jsonify({"error": "Invalid file. Upload .xlsx or .xls only."}), 400

    path = _save_upload(file)
    try:
        labs = store_labs(path)
    except ServiceError as e:
        return jsonify({"error": str(e)}), 422
    finally:
        os.unlink(path)

    return jsonify(
        {
            "message": f"{len(labs)} labs stored successfully.",
            "labs": [l.to_dict() for l in labs],  # noqa: E741
        }
    ), 201


# POST /api/upload-students/<course_id> =====================================


@upload_bp.route("/upload-students/<int:course_id>", methods=["POST"])
def upload_students_route(course_id: int):
    """
    Upload a students Excel file for a specific course.
    Form-data key: 'file'
    """
    if "file" not in request.files:
        return jsonify({"error": "No file part in request. Use key 'file'."}), 400

    file = request.files["file"]
    if file.filename == "" or not _allowed_file(file.filename):
        return jsonify({"error": "Invalid file. Upload .xlsx or .xls only."}), 400

    path = _save_upload(file)
    try:
        students = upload_students(course_id, path)
    except ServiceError as e:
        return jsonify({"error": str(e)}), 422
    finally:
        os.unlink(path)

    return jsonify(
        {
            "message": f"{len(students)} students stored for course {course_id}.",
            "count": len(students),
        }
    ), 201
