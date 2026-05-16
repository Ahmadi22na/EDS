"""
pipeline/file_parser.py
=======================
Parses uploaded Excel files into validated Python dicts.
Does NOT touch the database — that belongs to the service layer.
"""

from __future__ import annotations

import logging
from datetime import date, datetime, time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pandas as pd

logger = logging.getLogger(__name__)

# ─── Expected column sets ────────────────────────────────────────────────────

COURSES_REQUIRED = {"course_name", "course_code", "number_of_students", "exam_duration"}
LABS_REQUIRED = {"lab_name", "lab_number", "capacity", "available_time_slots"}
STUDENTS_REQUIRED = {"student_name", "student_id", "course_code", "section_number"}


class ParseError(Exception):
    """Raised when a file cannot be parsed or fails validation."""


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Lower-case, strip, replace spaces/dashes with underscores."""
    df.columns = (
        df.columns.str.strip().str.lower().str.replace(r"[\s\-]+", "_", regex=True)
    )
    return df


def _check_required(df: pd.DataFrame, required: set, file_type: str):
    missing = required - set(df.columns)
    if missing:
        raise ParseError(
            f"{file_type} file is missing required columns: {', '.join(sorted(missing))}"
        )


# ─── Courses ─────────────────────────────────────────────────────────────────


def parse_courses_file(path: str | Path) -> List[Dict[str, Any]]:
    """
    Parse a courses Excel file.

    Expected columns:
        course_name | course_code | number_of_students | exam_duration

    Returns list of dicts ready for the service layer.
    """
    try:
        df = pd.read_excel(path, dtype=str)
    except Exception as exc:
        raise ParseError(f"Cannot read Excel file: {exc}") from exc

    df = _normalize_columns(df)
    _check_required(df, COURSES_REQUIRED, "Courses")
    df = df.dropna(subset=["course_code"])

    records = []
    for idx, row in df.iterrows():
        lineno = idx + 2  # 1-based + header row
        try:
            n_students = int(float(row["number_of_students"]))
            duration = int(row["exam_duration"])  # / 60 # convert minutes to hours
        except (ValueError, TypeError) as e:
            raise ParseError(
                f"Row {lineno}: number_of_students / exam_duration must be numeric. {e}"
            )

        if n_students <= 0:
            raise ParseError(f"Row {lineno}: number_of_students must be > 0.")
        if duration <= 0:
            raise ParseError(f"Row {lineno}: exam_duration must be > 0.")

        records.append(
            {
                "course_name": str(row["course_name"]).strip(),
                "course_code": str(row["course_code"]).strip().upper(),
                "number_of_students": n_students,
                "exam_duration": duration,
            }
        )

    logger.info("Parsed %d courses from %s", len(records), path)
    return records


# ─── Labs ────────────────────────────────────────────────────────────────────

_DATE_FMTS = ["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y"]


def _parse_date(raw: str) -> date:
    for fmt in _DATE_FMTS:
        try:
            return datetime.strptime(raw.strip(), fmt).date()
        except ValueError:
            continue
    raise ParseError(
        f"Cannot parse date '{raw}'. Expected formats: YYYY-MM-DD, DD/MM/YYYY, MM/DD/YYYY."
    )


def _parse_time_slots(raw: str) -> List[Dict[str, Any]]:
    """
    Parse the available_time_slots cell.

    Supported format (one or more slots separated by ';'):
        YYYY-MM-DD,HH:MM,HH:MM ; YYYY-MM-DD,HH:MM,HH:MM

    Example:
        2025-06-01,09:00,11:00;2025-06-01,13:00,15:00
    """
    slots = []
    for entry in str(raw).split(";"):
        entry = entry.strip()
        if not entry:
            continue
        parts = [p.strip() for p in entry.split(",")]
        if len(parts) != 3:
            raise ParseError(
                f"Time slot '{entry}' must be in format: YYYY-MM-DD,HH:MM,HH:MM"
            )
        d = _parse_date(parts[0])
        start = parts[1]
        end = parts[2]

        # Compute duration
        fmt = "%H:%M"
        try:
            t_start = datetime.strptime(start, fmt)
            t_end = datetime.strptime(end, fmt)
        except ValueError as e:
            raise ParseError(f"Invalid time in slot '{entry}': {e}")
        duration_mins = (t_end - t_start).seconds // 60
        if duration_mins <= 0:
            raise ParseError(f"Slot '{entry}': end_time must be after start_time.")

        slots.append(
            {
                "date": d,
                "day_name": d.strftime("%A"),
                "start_time": start,
                "end_time": end,
                "duration_mins": duration_mins,
            }
        )
    return slots


def parse_labs_file(path: str | Path) -> List[Dict[str, Any]]:
    """
    Parse a labs Excel file.

    Expected columns:
        lab_name | lab_number | capacity | available_time_slots

    Returns list of dicts with parsed time slots.
    """
    try:
        df = pd.read_excel(path, dtype=str)
    except Exception as exc:
        raise ParseError(f"Cannot read Excel file: {exc}") from exc

    df = _normalize_columns(df)
    _check_required(df, LABS_REQUIRED, "Labs")
    df = df.dropna(subset=["lab_number"])

    records = []
    for idx, row in df.iterrows():
        lineno = idx + 2
        try:
            capacity = int(float(row["capacity"]))
        except (ValueError, TypeError):
            raise ParseError(f"Row {lineno}: capacity must be an integer.")
        if capacity <= 0:
            raise ParseError(f"Row {lineno}: capacity must be > 0.")

        time_slots = _parse_time_slots(row["available_time_slots"])
        if not time_slots:
            raise ParseError(f"Row {lineno}: available_time_slots is empty or invalid.")

        records.append(
            {
                "lab_name": str(row["lab_name"]).strip(),
                "lab_number": str(row["lab_number"]).strip(),
                "capacity": capacity,
                "time_slots": time_slots,
            }
        )

    logger.info("Parsed %d labs from %s", len(records), path)
    return records


# ─── Students ────────────────────────────────────────────────────────────────


def parse_students_file(path: str | Path) -> List[Dict[str, Any]]:
    """
    Parse a student Excel file for a specific course.

    Expected columns:
        student_name | student_id | course_code | section_number

    Returns list of student dicts.
    """
    try:
        df = pd.read_excel(path, dtype=str)
    except Exception as exc:
        raise ParseError(f"Cannot read Excel file: {exc}") from exc

    df = _normalize_columns(df)
    _check_required(df, STUDENTS_REQUIRED, "Students")
    df = df.dropna(subset=["student_id"])

    records = []
    seen_ids = set()
    for idx, row in df.iterrows():
        lineno = idx + 2
        sid = str(row["student_id"]).strip()
        if sid in seen_ids:
            logger.warning("Row %d: duplicate student_id '%s' — skipped.", lineno, sid)
            continue
        seen_ids.add(sid)

        records.append(
            {
                "student_name": str(row["student_name"]).strip(),
                "student_id": sid,
                "course_code": str(row["course_code"]).strip().upper(),
                "section_number": str(row["section_number"]).strip(),
            }
        )

    logger.info("Parsed %d students from %s", len(records), path)
    return records
