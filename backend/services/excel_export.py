"""
services/excel_export.py
=========================
Generates styled Excel output with multiple sheets:
  - Full Schedule
  - Per-Lab supervisor view
  - Per-Course coordinator view
"""

from __future__ import annotations

import io
import logging
from typing import Any, Dict, List

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

logger = logging.getLogger(__name__)

# == Style helpers =============================================================

_HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
_ALT_FILL = PatternFill("solid", fgColor="D6E4F0")
_HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
_NORMAL_FONT = Font(size=10)
_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
_THIN_SIDE = Side(style="thin")
_THIN_BORDER = Border(
    left=_THIN_SIDE, right=_THIN_SIDE, top=_THIN_SIDE, bottom=_THIN_SIDE
)

_SUB_FILL = PatternFill("solid", fgColor="2E75B6")
_SUB_FONT = Font(bold=True, color="FFFFFF", size=10)


def _write_header_row(ws, headers: List[str], row: int = 1):
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=col_idx, value=header)
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
        cell.alignment = _CENTER
        cell.border = _THIN_BORDER
    ws.row_dimensions[row].height = 22


def _write_data_row(ws, values: List[Any], row: int, shade: bool = False):
    fill = _ALT_FILL if shade else None
    for col_idx, val in enumerate(values, start=1):
        cell = ws.cell(row=row, column=col_idx, value=val)
        cell.font = _NORMAL_FONT
        cell.alignment = _CENTER if col_idx > 2 else _LEFT
        cell.border = _THIN_BORDER
        if fill:
            cell.fill = fill


def _auto_width(ws):
    for col_cells in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col_cells[0].column)
        for cell in col_cells:
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = min(max_len + 4, 40)


# == Main export ===============================================================


def generate_excel(schedule_rows: List[Dict[str, Any]]) -> bytes:
    """
    Build and return the full Excel workbook as bytes.

    Sheets:
      1. Full Schedule
      2. Lab Supervisor (grouped by lab + date)
      3. Course Coordinator (grouped by course)
    """
    wb = openpyxl.Workbook()

    _build_full_schedule_sheet(wb, schedule_rows)
    _build_lab_supervisor_sheet(wb, schedule_rows)
    _build_course_coordinator_sheet(wb, schedule_rows)

    # Remove default empty sheet if it's still there
    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.read()


def _build_full_schedule_sheet(wb, rows: List[Dict]):
    ws = wb.create_sheet("Full Schedule")
    ws.freeze_panes = "A2"

    headers = [
        "Student Name",
        "Student ID",
        "Course Code",
        "Course Name",
        "Section",
        "Lab Name",
        "Lab No.",
        "Device #",
        "Date",
        "Day",
        "Start",
        "End",
    ]
    _write_header_row(ws, headers)

    for r_idx, row in enumerate(rows, start=2):
        _write_data_row(
            ws,
            [
                row["student_name"],
                row["student_id"],
                row["course_code"],
                row["course_name"],
                row["section_number"],
                row["lab_name"],
                row["lab_number"],
                row["device_number"],
                row["date"],
                row["day_name"],
                row["start_time"],
                row["end_time"],
            ],
            r_idx,
            shade=(r_idx % 2 == 0),
        )

    _auto_width(ws)


def _build_lab_supervisor_sheet(wb, rows: List[Dict]):
    ws = wb.create_sheet("Lab Supervisor")
    ws.freeze_panes = "A3"

    # Group by (lab_number, date, start_time)
    from collections import defaultdict

    groups: Dict[tuple, List[Dict]] = defaultdict(list)
    for row in rows:
        key = (
            row["lab_number"],
            row["lab_name"],
            row["date"],
            row["day_name"],
            row["start_time"],
            row["end_time"],
        )
        groups[key].append(row)

    current_row = 1
    for key in sorted(groups.keys()):
        lab_no, lab_name, date, day, start, end = key
        group = groups[key]

        # Section title
        ws.cell(
            row=current_row,
            column=1,
            value=f"Lab: {lab_name} ({lab_no})  |  {day} {date}  |  {start} – {end}",
        )
        title_cell = ws.cell(row=current_row, column=1)
        title_cell.fill = _SUB_FILL
        title_cell.font = _SUB_FONT
        title_cell.alignment = _LEFT
        ws.merge_cells(
            start_row=current_row, start_column=1, end_row=current_row, end_column=7
        )
        ws.row_dimensions[current_row].height = 20
        current_row += 1

        _write_header_row(
            ws,
            [
                "Device #",
                "Student ID",
                "Student Name",
                "Course",
                "Section",
                "Start",
                "End",
            ],
            current_row,
        )
        current_row += 1

        for r_idx, row in enumerate(sorted(group, key=lambda x: x["device_number"])):
            _write_data_row(
                ws,
                [
                    row["device_number"],
                    row["student_id"],
                    row["student_name"],
                    row["course_code"],
                    row["section_number"],
                    row["start_time"],
                    row["end_time"],
                ],
                current_row,
                shade=(r_idx % 2 == 0),
            )
            current_row += 1

        current_row += 1  # blank separator

    _auto_width(ws)


def _build_course_coordinator_sheet(wb, rows: List[Dict]):
    ws = wb.create_sheet("Course Coordinator")
    ws.freeze_panes = "A3"

    from collections import defaultdict

    groups: Dict[str, List[Dict]] = defaultdict(list)
    for row in rows:
        groups[row["course_code"]].append(row)

    current_row = 1
    for course_code in sorted(groups.keys()):
        group = groups[course_code]
        course_name = group[0]["course_name"]

        ws.cell(
            row=current_row,
            column=1,
            value=f"Course: {course_name} ({course_code})  —  {len(group)} students",
        )
        title_cell = ws.cell(row=current_row, column=1)
        title_cell.fill = _SUB_FILL
        title_cell.font = _SUB_FONT
        title_cell.alignment = _LEFT
        ws.merge_cells(
            start_row=current_row, start_column=1, end_row=current_row, end_column=8
        )
        ws.row_dimensions[current_row].height = 20
        current_row += 1

        _write_header_row(
            ws,
            [
                "Student ID",
                "Student Name",
                "Section",
                "Lab",
                "Device #",
                "Date",
                "Start",
                "End",
            ],
            current_row,
        )
        current_row += 1

        for r_idx, row in enumerate(sorted(group, key=lambda x: x["student_id"])):
            _write_data_row(
                ws,
                [
                    row["student_id"],
                    row["student_name"],
                    row["section_number"],
                    row["lab_name"],
                    row["device_number"],
                    row["date"],
                    row["start_time"],
                    row["end_time"],
                ],
                current_row,
                shade=(r_idx % 2 == 0),
            )
            current_row += 1

        current_row += 1  # blank separator

    _auto_width(ws)
