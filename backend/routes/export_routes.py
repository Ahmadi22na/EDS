"""
routes/export_routes.py
========================
Export endpoints: Excel and PDF.
"""

import logging
from flask import Blueprint, jsonify, send_file
import io

from services import (
    get_full_schedule_data,
    generate_excel,
    generate_lab_supervisor_pdf,
    generate_course_coordinator_pdf,
    ServiceError,
)

logger = logging.getLogger(__name__)
export_bp = Blueprint("export", __name__)


# ── GET /api/export/excel ─────────────────────────────────────────────────────


@export_bp.route("/export/excel", methods=["GET"])
def export_excel():
    """Download full schedule as Excel (.xlsx)."""
    try:
        rows = get_full_schedule_data()
        if not rows:
            return jsonify(
                {"error": "No schedule data found. Run full scheduling first."}
            ), 404
        xlsx_bytes = generate_excel(rows)
    except Exception as e:
        logger.exception("Excel export failed.")
        return jsonify({"error": str(e)}), 500

    return send_file(
        io.BytesIO(xlsx_bytes),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="exam_schedule.xlsx",
    )


# ── GET /api/export/pdf ───────────────────────────────────────────────────────


@export_bp.route("/export/pdf", methods=["GET"])
def export_pdf():
    """
    Download PDF report.
    Query param: type = 'lab_supervisor' (default) | 'course_coordinator'
    """
    report_type = (
        request.args.get("type", "lab_supervisor")
        if hasattr(__import__("flask"), "request")
        else "lab_supervisor"
    )
    from flask import request as flask_req

    report_type = flask_req.args.get("type", "lab_supervisor")

    try:
        rows = get_full_schedule_data()
        if not rows:
            return jsonify(
                {"error": "No schedule data found. Run full scheduling first."}
            ), 404

        if report_type == "course_coordinator":
            pdf_bytes = generate_course_coordinator_pdf(rows)
            filename = "course_coordinator_report.pdf"
        else:
            pdf_bytes = generate_lab_supervisor_pdf(rows)
            filename = "lab_supervisor_report.pdf"
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        logger.exception("PDF export failed.")
        return jsonify({"error": str(e)}), 500

    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )
