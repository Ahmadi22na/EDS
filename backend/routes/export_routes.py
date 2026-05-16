import io
import logging

from flask import Blueprint, jsonify, request, send_file
from services import (
    generate_course_coordinator_pdf,
    generate_excel,
    generate_lab_supervisor_pdf,
    get_full_schedule_data,
)

logger = logging.getLogger(__name__)
export_bp = Blueprint("export", __name__)


@export_bp.route("/export/excel", methods=["GET"])
def export_excel():
    rows = get_full_schedule_data()
    try:
        rows = get_full_schedule_data()
        if not rows:
            return jsonify(
                {"error": "No schedule data found. Run full scheduling first."}
            ), 404
    except Exception as e:
        logger.exception("Excel export failed.")
        return jsonify({"error": str(e)}), 500

    return send_file(
        io.BytesIO(generate_excel(rows)),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="exam_schedule.xlsx",
    )


@export_bp.route("/export/pdf", methods=["GET"])
def export_pdf():
    rows = get_full_schedule_data()
    try:
        if not rows:
            return jsonify({"error": "No schedule data found."}), 404

        if request.args.get("type") == "course_coordinator":
            pdf_bytes = generate_course_coordinator_pdf(rows)
            filename = "course_coordinator_report.pdf"
        else:
            pdf_bytes = generate_lab_supervisor_pdf(rows)
            filename = "lab_supervisor_report.pdf"
    except Exception as e:
        logger.exception("PDF export failed.")
        return jsonify({"error": str(e)}), 500

    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )
