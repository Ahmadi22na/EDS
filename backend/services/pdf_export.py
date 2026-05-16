"""
services/pdf_export.py
======================
Generates two PDF reports using ReportLab:
  1. Lab Supervisors Report  — grouped by lab, shows seating plan
  2. Course Coordinators Report — grouped by course, alphabetical student list
"""

from __future__ import annotations
import io
import logging
from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

try:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm, mm
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
        PageBreak,
        HRFlowable,
    )

    _REPORTLAB_OK = True
except ImportError:
    _REPORTLAB_OK = False
    logger.error("ReportLab not installed. PDF export will be unavailable.")


# ── Colors ────────────────────────────────────────────────────────────────────
_DARK_BLUE = colors.HexColor("#1F4E79")
_MID_BLUE = colors.HexColor("#2E75B6")
_LIGHT_BLUE = colors.HexColor("#D6E4F0")
_WHITE = colors.white
_GREY = colors.HexColor("#F5F5F5")
_BLACK = colors.black


def _check_reportlab():
    if not _REPORTLAB_OK:
        raise RuntimeError(
            "ReportLab is not installed. Install it with: pip install reportlab"
        )


def _get_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="DocTitle",
            fontSize=18,
            fontName="Helvetica-Bold",
            textColor=_DARK_BLUE,
            spaceAfter=6,
            alignment=TA_CENTER,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionHeader",
            fontSize=12,
            fontName="Helvetica-Bold",
            textColor=_WHITE,
            spaceAfter=4,
            spaceBefore=10,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SubHeader",
            fontSize=10,
            fontName="Helvetica-Bold",
            textColor=_DARK_BLUE,
            spaceAfter=4,
            spaceBefore=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Small",
            fontSize=8,
            fontName="Helvetica",
            textColor=colors.grey,
        )
    )
    return styles


def _table_style_base():
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), _DARK_BLUE),
            ("TEXTCOLOR", (0, 0), (-1, 0), _WHITE),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 9),
            ("ALIGN", (0, 0), (-1, 0), "CENTER"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [_WHITE, _GREY]),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 1), (-1, -1), 8),
            ("ALIGN", (0, 1), (-1, -1), "CENTER"),
            ("ALIGN", (1, 1), (2, -1), "LEFT"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]
    )


def _page_header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica-Bold", 9)
    canvas.setFillColor(_DARK_BLUE)
    canvas.drawString(
        1.5 * cm, A4[1] - 1.2 * cm, "Smart Exam Distribution System (EDS)"
    )
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawRightString(
        A4[0] - 1.5 * cm,
        A4[1] - 1.2 * cm,
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
    )
    canvas.setStrokeColor(colors.lightgrey)
    canvas.line(1.5 * cm, A4[1] - 1.4 * cm, A4[0] - 1.5 * cm, A4[1] - 1.4 * cm)
    # Footer
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawCentredString(A4[0] / 2, 0.8 * cm, f"Page {doc.page}")
    canvas.line(1.5 * cm, 1.2 * cm, A4[0] - 1.5 * cm, 1.2 * cm)
    canvas.restoreState()


# ── Lab Supervisor PDF ────────────────────────────────────────────────────────


def generate_lab_supervisor_pdf(schedule_rows: List[Dict[str, Any]]) -> bytes:
    """One page per (lab, timeslot) with seating table."""
    _check_reportlab()
    styles = _get_styles()
    buf = io.BytesIO()

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=2 * cm,
        bottomMargin=1.5 * cm,
    )

    story = []

    # Title page header
    story.append(Paragraph("Lab Supervisors Report", styles["DocTitle"]))
    story.append(HRFlowable(width="100%", thickness=2, color=_MID_BLUE))
    story.append(Spacer(1, 0.4 * cm))

    # Group by (lab_number, date, start_time)
    groups: Dict = defaultdict(list)
    for row in schedule_rows:
        key = (
            row["lab_number"],
            row["lab_name"],
            row["date"],
            row["day_name"],
            row["start_time"],
            row["end_time"],
        )
        groups[key].append(row)

    for key in sorted(groups.keys()):
        lab_no, lab_name, date, day, start, end = key
        group = groups[key]

        # Section banner
        banner_data = [
            [
                Paragraph(
                    f"Lab: {lab_name}  ({lab_no})    {day}, {date}    {start} – {end}    |    {len(group)} students",
                    ParagraphStyle(
                        "banner",
                        fontSize=10,
                        fontName="Helvetica-Bold",
                        textColor=_WHITE,
                    ),
                )
            ]
        ]
        banner_tbl = Table(banner_data, colWidths=["100%"])
        banner_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), _MID_BLUE),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(banner_tbl)
        story.append(Spacer(1, 0.2 * cm))

        # Table
        table_data = [["Device #", "Student ID", "Student Name", "Course", "Section"]]
        for row in sorted(group, key=lambda x: x["device_number"]):
            table_data.append(
                [
                    str(row["device_number"]),
                    row["student_id"],
                    row["student_name"],
                    row["course_code"],
                    row["section_number"],
                ]
            )

        col_widths = [2 * cm, 3 * cm, 6.5 * cm, 3.5 * cm, 2.5 * cm]
        tbl = Table(table_data, colWidths=col_widths, repeatRows=1)
        tbl.setStyle(_table_style_base())
        story.append(tbl)
        story.append(Spacer(1, 0.6 * cm))

    doc.build(story, onFirstPage=_page_header_footer, onLaterPages=_page_header_footer)
    buf.seek(0)
    return buf.read()


# ── Course Coordinator PDF ────────────────────────────────────────────────────


def generate_course_coordinator_pdf(schedule_rows: List[Dict[str, Any]]) -> bytes:
    """One section per course with full student list."""
    _check_reportlab()
    styles = _get_styles()
    buf = io.BytesIO()

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=2 * cm,
        bottomMargin=1.5 * cm,
    )

    story = []
    story.append(Paragraph("Course Coordinators Report", styles["DocTitle"]))
    story.append(HRFlowable(width="100%", thickness=2, color=_MID_BLUE))
    story.append(Spacer(1, 0.4 * cm))

    # Group by course
    groups: Dict[str, List] = defaultdict(list)
    for row in schedule_rows:
        groups[row["course_code"]].append(row)

    for course_code in sorted(groups.keys()):
        group = groups[course_code]
        course_name = group[0]["course_name"]
        exam_dates = sorted({r["date"] for r in group})

        # Banner
        banner_data = [
            [
                Paragraph(
                    f"{course_name}  ({course_code})    Exam: {', '.join(exam_dates)}    |    {len(group)} students",
                    ParagraphStyle(
                        "banner",
                        fontSize=10,
                        fontName="Helvetica-Bold",
                        textColor=_WHITE,
                    ),
                )
            ]
        ]
        banner_tbl = Table(banner_data, colWidths=["100%"])
        banner_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), _DARK_BLUE),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(banner_tbl)
        story.append(Spacer(1, 0.2 * cm))

        # Summary line (distinct labs/times)
        labs_used = sorted({f"{r['lab_name']} ({r['lab_number']})" for r in group})
        times_used = sorted(
            {f"{r['date']} {r['start_time']}-{r['end_time']}" for r in group}
        )
        story.append(
            Paragraph(
                f"Labs: {', '.join(labs_used)}   ·   Slots: {', '.join(times_used)}",
                styles["SubHeader"],
            )
        )
        story.append(Spacer(1, 0.2 * cm))

        # Table
        table_data = [
            ["Student ID", "Student Name", "Section", "Lab", "Device #", "Date", "Time"]
        ]
        for row in sorted(group, key=lambda x: x["student_id"]):
            table_data.append(
                [
                    row["student_id"],
                    row["student_name"],
                    row["section_number"],
                    f"{row['lab_name']} ({row['lab_number']})",
                    str(row["device_number"]),
                    row["date"],
                    f"{row['start_time']}–{row['end_time']}",
                ]
            )

        col_widths = [2.8 * cm, 5.5 * cm, 2 * cm, 3.5 * cm, 2 * cm, 2.5 * cm, 3 * cm]
        tbl = Table(table_data, colWidths=col_widths, repeatRows=1)
        tbl.setStyle(_table_style_base())
        story.append(tbl)
        story.append(Spacer(1, 0.8 * cm))

    doc.build(story, onFirstPage=_page_header_footer, onLaterPages=_page_header_footer)
    buf.seek(0)
    return buf.read()
