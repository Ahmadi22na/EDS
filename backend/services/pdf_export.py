"""
services/pdf_export.py
======================
Generates two PDF reports using ReportLab with Full Arabic RTL Support:
  1. Lab Supervisors Report (كشف المراقبين) - grouped by lab
  2. Course Coordinators Report (كشف منسق المساق) - grouped by course
"""

from __future__ import annotations

import io
import logging
import os
from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    _REPORTLAB_OK = True
except ImportError:
    _REPORTLAB_OK = False
    logger.error(
        "Required PDF libraries missing. pip install reportlab arabic-reshaper python-bidi"
    )

# Fonts & Arabic Setup ======================================================
FONT_NAME = "NotoArabic"
FONT_FILE_NAME = "NotoNaskhArabic-Regular.ttf"
FONT_PATH = os.path.join(os.path.dirname(__file__), FONT_FILE_NAME)

if _REPORTLAB_OK:
    if not os.path.exists(FONT_PATH):
        raise FileNotFoundError(
            f"CRITICAL: Cannot find Arabic font! Please place '{FONT_FILE_NAME}' exactly here: {FONT_PATH}"
        )


if _REPORTLAB_OK:
    try:
        pdfmetrics.registerFont(TTFont(FONT_NAME, FONT_PATH))
    except Exception:
        logger.warning(
            f"Could not load Arabic font at {FONT_PATH}. Arabic text will not render correctly."
        )
        FONT_NAME = "Helvetica"  # Fallback


def ar(text: Any) -> str:
    """Helper function to reshape and apply RTL algorithm to Arabic text."""
    if text is None:
        return ""
    # Reshape (connect letters) and apply BiDi (Right-to-Left)
    return get_display(arabic_reshaper.reshape(str(text)))


# Colors ====================================================================
_DARK_BLUE = colors.HexColor("#1F4E79")
_MID_BLUE = colors.HexColor("#2E75B6")
_WHITE = colors.white
_GREY = colors.HexColor("#F5F5F5")


def _check_reportlab():
    if not _REPORTLAB_OK:
        raise RuntimeError(
            "Missing dependencies. Install reportlab, arabic-reshaper, python-bidi."
        )


def _get_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="ArabicTitle",
            fontName=FONT_NAME,
            fontSize=16,
            textColor=_DARK_BLUE,
            spaceAfter=6,
            alignment=TA_CENTER,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ArabicSubTitle",
            fontName=FONT_NAME,
            fontSize=14,
            textColor=_DARK_BLUE,
            spaceAfter=10,
            alignment=TA_CENTER,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ArabicHeader",
            fontName=FONT_NAME,
            fontSize=11,
            textColor=_WHITE,
            alignment=TA_RIGHT,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ArabicTextRight",
            fontName=FONT_NAME,
            fontSize=10,
            textColor=colors.black,
            alignment=TA_RIGHT,
        )
    )
    return styles


def _table_style_base():
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), _DARK_BLUE),
            ("TEXTCOLOR", (0, 0), (-1, 0), _WHITE),
            ("FONTNAME", (0, 0), (-1, 0), FONT_NAME),
            ("FONTSIZE", (0, 0), (-1, 0), 10),
            ("ALIGN", (0, 0), (-1, 0), "CENTER"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [_WHITE, _GREY]),
            ("FONTNAME", (0, 1), (-1, -1), FONT_NAME),
            ("FONTSIZE", (0, 1), (-1, -1), 9),
            ("ALIGN", (0, 1), (-1, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]
    )


def _page_header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont(FONT_NAME, 9)
    canvas.setFillColor(_DARK_BLUE)
    # Header
    canvas.drawString(
        1.5 * cm, A4[1] - 1.2 * cm, "Smart Exam Distribution System (EDS)"
    )
    canvas.drawRightString(
        A4[0] - 1.5 * cm,
        A4[1] - 1.2 * cm,
        ar(f"تاريخ الإصدار: {datetime.now().strftime('%Y-%m-%d')}"),
    )
    canvas.setStrokeColor(colors.lightgrey)
    canvas.line(1.5 * cm, A4[1] - 1.4 * cm, A4[0] - 1.5 * cm, A4[1] - 1.4 * cm)
    # Footer
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawCentredString(A4[0] / 2, 0.8 * cm, f"Page {doc.page}")
    canvas.restoreState()


# Lab Supervisor PDF (كشف المراقبين) ========================================


def generate_lab_supervisor_pdf(schedule_rows: List[Dict[str, Any]]) -> bytes:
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
    if schedule_rows:
        logger.warning("SAMPLE ROW: %s", schedule_rows[0])

    story.append(Paragraph(ar("جامعة اليرموك"), styles["ArabicTitle"]))
    story.append(
        Paragraph(
            ar("مركز التعلم الإلكتروني قسم الامتحانات المحوسبة"),
            styles["ArabicTitle"],
        )
    )
    story.append(Paragraph(ar("كشف المراقبين"), styles["ArabicSubTitle"]))
    story.append(Spacer(1, 0.4 * cm))

    groups = defaultdict(list)

    for row in schedule_rows:
        key = (
            row["lab_number"],
            row["lab_name"],
            row["date"],
            row["start_time"],
            row["end_time"],
        )
        groups[key].append(row)

    session_number_map: Dict[tuple, int] = {}
    lab_session_counter: Dict[Any, int] = defaultdict(int)

    for key in sorted(groups.keys()):
        lab_no = key[0]
        lab_session_counter[lab_no] += 1
        session_number_map[key] = lab_session_counter[lab_no]

    for key in sorted(groups.keys()):
        lab_no, lab_name, date, start, end = key
        group = groups[key]
        session_num = session_number_map[key]

        story.append(Paragraph(ar(f"المختبر: {lab_name}"), styles["ArabicTextRight"]))

        formatted_date = str(date)[:10]
        try:
            formatted_date = datetime.strptime(formatted_date, "%Y-%m-%d").strftime(
                "%d-%m-%Y"
            )
        except Exception:
            pass
        print(repr(formatted_date))
        logger.warning("FORMATTED DATE = %r", formatted_date)
        #  ندمج النص العربي والأرقام في استدعاء ar() واحد

        story.append(
            Paragraph(
                f"<font name='Helvetica'>{formatted_date}</font> " + ar("التاريخ:"),
                styles["ArabicTextRight"],
            )
        )

        story.append(
            Paragraph(
                ar(f"الوقت: {start}" + " - " + f"{end}"), styles["ArabicTextRight"]
            )
        )
        story.append(Spacer(1, 0.2 * cm))

        headers = [
            ar("الجلسة"),
            ar("الشعبه"),
            ar("رمز المساق"),
            ar("الاسم"),
            ar("رقم الطالب"),
            ar("رقم الجهاز"),
        ]

        table_data = [headers]

        for row in sorted(group, key=lambda x: x["device_number"]):
            table_data.append(
                [
                    ar(str(session_num)),
                    ar(row["section_number"]),
                    ar(row["course_code"]),
                    ar(row["student_name"]),
                    ar(row["student_id"]),
                    ar(str(row["device_number"])),
                ]
            )

        col_widths = [2 * cm, 2 * cm, 2.5 * cm, 6 * cm, 3.5 * cm, 2 * cm]

        tbl = Table(
            table_data,
            colWidths=col_widths,
            repeatRows=1,
        )

        tbl.setStyle(_table_style_base())
        tbl.setStyle(
            TableStyle(
                [
                    ("FONTNAME", (5, 1), (5, -1), "Helvetica"),
                ]
            )
        )

        story.append(tbl)
        story.append(Spacer(1, 0.8 * cm))

    doc.build(
        story,
        onFirstPage=_page_header_footer,
        onLaterPages=_page_header_footer,
    )

    buf.seek(0)
    return buf.read()


# Course Coordinator PDF (كشف منسق المساق) ==================================


def generate_course_coordinator_pdf(schedule_rows: List[Dict[str, Any]]) -> bytes:
    _check_reportlab()
    styles = _get_styles()
    buf = io.BytesIO()

    # Using Landscape for wider tables
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=2 * cm,
        bottomMargin=1.5 * cm,
    )
    story = []

    story.append(Paragraph(ar("جامعة اليرموك"), styles["ArabicTitle"]))
    story.append(
        Paragraph(
            ar("مركز التعلم الإلكتروني قسم الامتحانات المحوسبة"), styles["ArabicTitle"]
        )
    )
    story.append(Paragraph(ar("كشف منسق المساق"), styles["ArabicSubTitle"]))
    story.append(Spacer(1, 0.4 * cm))

    groups = defaultdict(list)
    for row in schedule_rows:
        groups[row["course_code"]].append(row)

    for course_code in sorted(groups.keys()):
        group = groups[course_code]
        course_name = group[0]["course_name"]

        story.append(
            Paragraph(
                ar(f"المساق: {course_name} ({course_code})"), styles["ArabicTextRight"]
            )
        )
        story.append(
            Paragraph(ar(f"عدد الطلبة: {len(group)}"), styles["ArabicTextRight"])
        )
        story.append(Spacer(1, 0.2 * cm))

        # Far right is Device #, far left is Time
        headers = [
            ar("الوقت"),
            ar("التاريخ"),
            ar("المختبر"),
            ar("رقم الجهاز"),
            ar("الشعبه"),
            ar("الاسم"),
            ar("رقم الطالب"),
        ]
        table_data = [headers]

        for row in sorted(group, key=lambda x: x["student_id"]):
            table_data.append(
                [
                    f"{row['start_time']}" + " - " + f"{row['end_time']}",
                    ar(str(row["date"])[:10]),
                    ar(f"{row['lab_name']} "),
                    ar(str(row["device_number"])),
                    ar(row["section_number"]),
                    ar(row["student_name"]),
                    ar(row["student_id"]),
                ]
            )

        col_widths = [3 * cm, 2.5 * cm, 4 * cm, 2 * cm, 2 * cm, 8 * cm, 3.5 * cm]
        tbl = Table(table_data, colWidths=col_widths, repeatRows=1)
        tbl.setStyle(_table_style_base())
        tbl.setStyle(TableStyle([("FONTNAME", (0, 1), (1, -1), "Helvetica")]))
        story.append(tbl)
        story.append(Spacer(1, 0.8 * cm))

    doc.build(story, onFirstPage=_page_header_footer, onLaterPages=_page_header_footer)
    buf.seek(0)
    return buf.read()
