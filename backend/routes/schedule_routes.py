"""
routes/schedule_routes.py
==========================
Scheduling control endpoints.
"""

import logging

from extensions import db
from flask import Blueprint, current_app, jsonify, request
from models import Course, Lab, Session, Student
from services import (
    ServiceError,
    generate_exam_days,
    generate_full_schedule,
    get_full_schedule_data,
    run_micro_scheduling,
    validate_schedule,
)

logger = logging.getLogger(__name__)
schedule_bp = Blueprint("schedule", __name__)


# POST /api/generate-days ===================================================


@schedule_bp.route("/generate-days", methods=["POST"])
def generate_days():
    """
    Trigger Phase 1 macro scheduling.
    Uses SOLVER_TIME_LIMIT_MACRO from configuration.
    """
    time_limit = int(current_app.config["SOLVER_TIME_LIMIT_MACRO"])

    try:
        result = generate_exam_days(time_limit_s=time_limit)
    except ServiceError as e:
        return jsonify({"error": str(e)}), 422

    # Reload sessions for the response
    sessions = Session.query.all()
    sessions_out = []
    for ses in sessions:
        ts = ses.time_slot
        crs = ses.course
        lab = ses.lab
        sessions_out.append(
            {
                "session_id": ses.id,
                "course_code": crs.course_code,
                "course_name": crs.course_name,
                "lab_name": lab.lab_name,
                "lab_number": lab.lab_number,
                "date": str(ts.date),
                "day_name": ts.day_name,
                "slot_start": ts.start_time,
                "slot_end": ts.end_time,
                "actual_start": ses.actual_start,  # [TASK 2] real exam start
                "actual_end": ses.actual_end,  # [TASK 2] real exam end
                "students_assigned": ses.capacity_used,
                "flagged": ses.capacity_used < 15,
            }
        )

    return jsonify(
        {
            "message": f"Macro scheduling complete. {result['sessions_created']} sessions created.",
            "sessions_created": result["sessions_created"],
            "flagged_sessions": result["flagged_sessions"],
            "warning": result.get("warning"),
            "sessions": sessions_out,
        }
    ), 200


# POST /api/schedule/micro/<course_id> =====================================


@schedule_bp.route("/schedule/micro/<int:course_id>", methods=["POST"])
def micro_schedule_course(course_id: int):
    """
    Run micro scheduling for one course.
    Optional JSON body: { "randomize": false }
    Uses SOLVER_TIME_LIMIT_MICRO from configuration.
    """
    body = request.get_json(silent=True) or {}
    randomize = bool(body.get("randomize", False))
    time_limit = int(current_app.config["SOLVER_TIME_LIMIT_MICRO"])

    try:
        result = run_micro_scheduling(
            course_id, randomize=randomize, time_limit_s=time_limit
        )
    except ServiceError as e:
        return jsonify({"error": str(e)}), 422

    response = {
        "message": f"Micro scheduling complete for course {course_id}.",
        "assigned_count": result["assigned"],
    }
    if result.get("conflicts"):
        response["conflicts"] = result["conflicts"]
        response["conflict_warning"] = (
            f"{len(result['conflicts'])} student(s) have overlapping exam schedules. "
            f"Manual review required."
        )
    return jsonify(response), 200


# POST /api/schedule/full ===================================================


@schedule_bp.route("/schedule/full", methods=["POST"])
def full_schedule():
    """
    Run micro scheduling for ALL scheduled courses.
    Optional JSON body: { "randomize": false }
    Uses SOLVER_TIME_LIMIT_MICRO from configuration.
    """
    body = request.get_json(silent=True) or {}
    randomize = bool(body.get("randomize", False))
    time_limit = int(current_app.config["SOLVER_TIME_LIMIT_MICRO"])

    try:
        result = generate_full_schedule(randomize=randomize, time_limit_s=time_limit)
    except ServiceError as e:
        return jsonify({"error": str(e)}), 422

    return jsonify(
        {
            "message": "Full schedule generation complete.",
            "result": result,
        }
    ), 200


# GET /api/schedule/validate ================================================


@schedule_bp.route("/schedule/validate", methods=["GET"])
def validate():
    """
    [TASK 8] Run full consistency / validation checks on the current schedule.
    Returns a report listing any constraint violations.
    """
    report = validate_schedule()
    status_code = 200 if report["ok"] else 422
    return jsonify(report), status_code


# GET /api/schedule =========================================================


@schedule_bp.route("/schedule", methods=["GET"])
def get_schedule():
    """
    Returns the complete flat schedule as JSON.
    Query params:
      - course_code  (optional filter)
      - lab_number   (optional filter)
      - date         (optional filter, YYYY-MM-DD)
    """
    rows = get_full_schedule_data()

    course_code = request.args.get("course_code")
    lab_number = request.args.get("lab_number")
    date_filter = request.args.get("date")

    if course_code:
        rows = [r for r in rows if r["course_code"] == course_code.upper()]
    if lab_number:
        rows = [r for r in rows if r["lab_number"] == lab_number]
    if date_filter:
        rows = [r for r in rows if r["date"] == date_filter]

    return jsonify(
        {
            "count": len(rows),
            "schedule": rows,
        }
    ), 200


# GET /api/courses ==========================================================


@schedule_bp.route("/courses", methods=["GET"])
def list_courses():
    courses = Course.query.order_by(Course.course_code).all()
    return jsonify([c.to_dict() for c in courses]), 200


# GET /api/sessions =========================================================


@schedule_bp.route("/sessions", methods=["GET"])
def list_sessions():
    sessions = Session.query.all()
    result = []
    for ses in sessions:
        ts = ses.time_slot
        crs = ses.course
        lab = ses.lab
        result.append(
            {
                "session_id": ses.id,
                "course_code": crs.course_code,
                "course_name": crs.course_name,
                "lab_name": lab.lab_name,
                "lab_number": lab.lab_number,
                "date": str(ts.date),
                "day_name": ts.day_name,
                "slot_start": ts.start_time,
                "slot_end": ts.end_time,
                "actual_start": ses.actual_start,
                "actual_end": ses.actual_end,
                "capacity_used": ses.capacity_used,
                "is_micro_scheduled": ses.is_micro_scheduled,
                "session_index": ses.session_index,
            }
        )
    return jsonify(result), 200


# GET /api/stats ============================================================


@schedule_bp.route("/stats", methods=["GET"])
def stats():
    from models import StudentSession

    return jsonify(
        {
            "total_courses": Course.query.count(),
            "total_labs": Lab.query.count(),
            "scheduled_courses": Course.query.filter_by(is_scheduled=True).count(),
            "total_sessions": Session.query.count(),
            "micro_done_sessions": Session.query.filter_by(
                is_micro_scheduled=True
            ).count(),
            "total_students": Student.query.count(),
            "total_assignments": StudentSession.query.count(),
        }
    ), 200


@schedule_bp.route("/reset", methods=["POST"])
def reset_db():
    try:
        db.drop_all()
        db.create_all()
        return jsonify({"message": "Database reset successfully."}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
