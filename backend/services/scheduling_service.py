"""
services/scheduling_service.py
================================
Service layer orchestrating:
  - store_courses()          → Persist course data
  - store_labs()             → Persist labs, devices, time slots
  - generate_exam_days()     → Phase 1 Macro Scheduling
  - upload_students()        → Store students for a course
  - run_micro_scheduling()   → Phase 2 Micro Scheduling for one course
  - generate_full_schedule() → Phase 2 for all courses
  - validate_schedule()      → Consistency checks (Task 8)
  - get_full_schedule_data() → Query helper for export

Tasks implemented here:
  [TASK 2] Exam time = actual exam duration, NOT full slot.
  [TASK 4] Lab exclusivity enforced in MacroScheduler.
  [TASK 5] Minimum 15 students per session (merge or flag).
  [TASK 6] Time slot splitting with 10-min buffer/gap between sessions.
  [TASK 7] Conflict detection — no student in overlapping exams; clear report.
  [TASK 8] Validation & consistency checks.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Dict, List, Set, Tuple

from algo import (
    MIN_STUDENTS_PER_SESSION,
    CourseInput,
    DeviceInput,
    LabInput,
    MacroScheduler,
    MacroSchedulerError,
    MicroScheduler,
    MicroSchedulerError,
    SessionInput,
    StudentInput,
    TimeSlotInput,
    merge_small_sessions,
)
from extensions import db
from models import (
    Course,
    Device,
    Lab,
    LabAvailability,
    Section,
    Session,
    Student,
    StudentSession,
    TimeSlot,
)
from pipeline import (
    ParseError,
    parse_courses_file,
    parse_labs_file,
    parse_students_file,
)
from sqlalchemy.exc import IntegrityError

logger = logging.getLogger(__name__)

# = Scheduling constants (Tasks 6) ==========================================
SLOT_BUFFER_MINUTES = (
    10  # gap before the first exam in a slot #not used in final version;
)
SESSION_GAP_MINUTES = 10  # mandatory break between consecutive sessions


class ServiceError(Exception):
    """Business-logic error surfaced to the API layer."""


# ========================================================================
# Time helpers
# ========================================================================


def _parse_hhmm(s: str) -> datetime:
    """Parse 'HH:MM' into a datetime (date portion is today — used for arithmetic only)."""
    return datetime.strptime(s.strip(), "%H:%M")


def _fmt_hhmm(dt: datetime) -> str:
    return dt.strftime("%H:%M")


def _split_slot_into_sessions(
    slot_start: str,
    slot_end: str,
    exam_duration_mins: int,
    n_sessions: int,
) -> List[Tuple[str, str]]:
    """
    [TASK 6] Split a free time slot into timed windows for n_sessions exams.
    """
    from datetime import datetime

    # Assuming slot_start and slot_end are in "HH:MM" format (like "09:00")
    fmt = "%H:%M"
    start_dt = datetime.strptime(slot_start, fmt)
    end_dt = datetime.strptime(slot_end, fmt)

    sessions_times = []

    # 1. Start exactly at the beginning of the slot (No initial 10-min waste!)
    current_time = start_dt

    for _ in range(n_sessions):
        session_start = current_time

        # 2. Add the ACTUAL duration of the course
        session_end = session_start + timedelta(minutes=exam_duration_mins)

        # 3. CRITICAL SECURITY CHECK: Does this exam actually fit before the lab closes?
        if session_end > end_dt:
            logger.warning(
                f"Prevented illegal time cut! Cannot fit a {exam_duration_mins}m exam into remaining time."
            )
            break

        sessions_times.append((session_start.strftime(fmt), session_end.strftime(fmt)))

        # 4. Apply the 10-minute buffer ONLY AFTER the exam finishes
        current_time = session_end + timedelta(minutes=SESSION_GAP_MINUTES)

    return sessions_times


# def _split_slot_into_sessions(
#     slot_start: str,
#     slot_end: str,
#     exam_duration_mins: int,
#     n_sessions: int,
# ) -> List[Tuple[str, str]]:
#     """
#     [TASK 6] Split a free time slot into timed windows for n_sessions exams.

#     Rules:
#       - First session starts at slot_start + SLOT_BUFFER_MINUTES (10-min buffer).
#       - Each subsequent session starts SESSION_GAP_MINUTES after previous ends.
#       - No session may exceed slot_end.

#     Returns list of (actual_start, actual_end) HH:MM strings, one per session.
#     Raises ServiceError if the slot cannot accommodate all sessions.
#     """
#     exam_mins = exam_duration_mins
#     t_start = _parse_hhmm(slot_start)
#     t_end = _parse_hhmm(slot_end)
#     cursor = t_start + timedelta(minutes=SLOT_BUFFER_MINUTES)
#     windows: List[Tuple[str, str]] = []

#     for i in range(n_sessions):
#         exam_end = cursor + timedelta(minutes=exam_mins)
#         if exam_end > t_end:
#             raise ServiceError(
#                 f"[TASK 6] Slot {slot_start}-{slot_end} cannot fit session {i + 1} "
#                 f"of {n_sessions} (each {exam_mins} min) with {SLOT_BUFFER_MINUTES}-min "
#                 f"buffer and {SESSION_GAP_MINUTES}-min gaps."
#             )
#         windows.append((_fmt_hhmm(cursor), _fmt_hhmm(exam_end)))
#         cursor = exam_end + timedelta(minutes=SESSION_GAP_MINUTES)

#     return windows


# ========================================================================
# PHASE 1 — Upload courses / labs / generate exam days
# ========================================================================


def store_courses(file_path: str) -> List[Course]:
    """Parse and persist courses from an Excel file."""
    try:
        records = parse_courses_file(file_path)
    except ParseError as e:
        raise ServiceError(str(e))

    created = []
    for rec in records:
        existing = Course.query.filter_by(course_code=rec["course_code"]).first()
        if existing:
            existing.course_name = rec["course_name"]
            existing.number_of_students = rec["number_of_students"]
            existing.exam_duration = rec["exam_duration"]
            existing.is_scheduled = False
            created.append(existing)
        else:
            course = Course(**rec)
            db.session.add(course)
            created.append(course)

    try:
        db.session.commit()
    except IntegrityError as e:
        db.session.rollback()
        raise ServiceError(f"Database error storing courses: {e}")

    logger.info("Stored %d courses.", len(created))
    return created


def store_labs(file_path: str) -> List[Lab]:
    """Parse and persist labs (with devices + time slots) from an Excel file."""
    try:
        records = parse_labs_file(file_path)
    except ParseError as e:
        raise ServiceError(str(e))

    created_labs = []
    for rec in records:
        lab = Lab.query.filter_by(lab_number=rec["lab_number"]).first()
        if lab:
            LabAvailability.query.filter_by(lab_id=lab.id).delete()
            Device.query.filter_by(lab_id=lab.id).delete()
            lab.lab_name = rec["lab_name"]
            lab.capacity = rec["capacity"]
        else:
            lab = Lab(
                lab_name=rec["lab_name"],
                lab_number=rec["lab_number"],
                capacity=rec["capacity"],
            )
            db.session.add(lab)
            db.session.flush()

        for seat_no in range(1, rec["capacity"] + 1):
            db.session.add(Device(lab_id=lab.id, device_number=seat_no))

        for ts_data in rec["time_slots"]:
            ts = TimeSlot.query.filter_by(
                date=ts_data["date"],
                start_time=ts_data["start_time"],
                end_time=ts_data["end_time"],
            ).first()
            if not ts:
                ts = TimeSlot(**ts_data)
                db.session.add(ts)
                db.session.flush()
            avail = LabAvailability(lab_id=lab.id, timeslot_id=ts.id)
            db.session.add(avail)

        created_labs.append(lab)

    try:
        db.session.commit()
    except IntegrityError as e:
        db.session.rollback()
        raise ServiceError(f"Database error storing labs: {e}")

    logger.info("Stored %d labs.", len(created_labs))
    return created_labs


def generate_exam_days(time_limit_s: int = 60) -> Dict[str, Any]:
    """
    PHASE 1 ENTRY POINT.
    Runs macro-scheduler, applies time-slot splitting, persists Session records.

    [TASK 2] Each session gets actual_start / actual_end = exam duration only.
    [TASK 4] Lab exclusivity enforced inside MacroScheduler.
    [TASK 5] Small sessions merged or flagged.
    [TASK 6] 10-min buffer before first exam; 10-min gap between consecutive sessions.
    """
    courses = Course.query.all()
    labs = Lab.query.all()
    timeslots = TimeSlot.query.all()

    if not courses:
        raise ServiceError("No courses found. Upload a courses file first.")
    if not labs:
        raise ServiceError("No labs found. Upload a labs file first.")
    if not timeslots:
        raise ServiceError("No time slots found. Upload a labs file first.")

    # Build algorithm inputs
    unique_dates = sorted(list({ts.date for ts in timeslots}))
    date_to_id = {date: i for i, date in enumerate(unique_dates)}

    c_inputs = [
        CourseInput(
            course_id=c.id,
            students_num=c.number_of_students,
            duration_mins=c.exam_duration,
        )
        for c in courses
    ]

    lab_ts_map: Dict[int, List[int]] = {}
    for avail in LabAvailability.query.all():
        lab_ts_map.setdefault(avail.lab_id, []).append(avail.timeslot_id)

    l_inputs = [
        LabInput(
            lab_id=lab.id,
            capacity=lab.capacity,
            available_time_slots=lab_ts_map.get(lab.id, []),
        )
        for lab in labs
    ]
    t_inputs = [
        TimeSlotInput(
            time_slot_id=ts.id,
            duration_mins=ts.duration_mins,
            day_id=date_to_id[ts.date],
        )
        for ts in timeslots
    ]

    try:
        scheduler = MacroScheduler(
            c_inputs, l_inputs, t_inputs, time_limit_s=time_limit_s
        )
        plans = scheduler.solve()
        generate_wasted_time_report(plans, scheduler)
    except MacroSchedulerError as e:
        raise ServiceError(f"Macro scheduling failed: {e}")

    # [TASK 5] Attempt to merge under-populated sessions
    labs_map = {li.lab_id: li for li in l_inputs}
    plans = merge_small_sessions(plans, labs_map)

    # [TASK 6] Compute actual_start / actual_end per session ================
    # Group sessions by (lab_id, time_slot_id) to assign sequential time windows
    ts_map = {ts.id: ts for ts in timeslots}
    course_map = {c.id: c for c in courses}

    # Group plans by (lab_id, time_slot_id) to sequence them

    slot_groups: Dict[Tuple[int, int], List] = defaultdict(list)
    for plan in plans:
        slot_groups[(plan.lab_id, plan.time_slot_id)].append(plan)

    # Wipe existing sessions
    Session.query.delete()
    db.session.flush()

    sessions: List[Session] = []
    flagged_sessions: List[Dict] = []

    for (lab_id, ts_id), group in slot_groups.items():
        ts = ts_map[ts_id]
        n = len(group)
        try:
            # [TASK 6] Split the slot — each plan gets its own timed window
            windows = _split_slot_into_sessions(
                slot_start=ts.start_time,
                slot_end=ts.end_time,
                exam_duration_mins=course_map[group[0].course_id].exam_duration,
                n_sessions=n,
            )
        except ServiceError as e:
            logger.error(
                "Cannot fit %d session(s) in slot %s-%s for lab %d: %s",
                n,
                ts.start_time,
                ts.end_time,
                lab_id,
                e,
            )
            raise

        for idx, (plan, (actual_start, actual_end)) in enumerate(zip(group, windows)):
            ses = Session(
                course_id=plan.course_id,
                lab_id=plan.lab_id,
                timeslot_id=plan.time_slot_id,
                capacity_used=plan.student_count,
                actual_start=actual_start,  # [TASK 2] real exam start
                actual_end=actual_end,  # [TASK 2] real exam end
                session_index=idx,
            )
            db.session.add(ses)
            sessions.append(ses)

            if plan.flagged:
                flagged_sessions.append(
                    {
                        "course_id": plan.course_id,
                        "lab_id": plan.lab_id,
                        "timeslot_id": plan.time_slot_id,
                        "student_count": plan.student_count,
                        "reason": f"Below minimum {MIN_STUDENTS_PER_SESSION} students.",
                    }
                )

    # Mark courses as scheduled
    for c in courses:
        c.is_scheduled = True

    try:
        db.session.commit()
    except IntegrityError as e:
        db.session.rollback()
        raise ServiceError(f"Database error persisting sessions: {e}")

    logger.info("Generated %d exam sessions.", len(sessions))
    return {
        "sessions_created": len(sessions),
        "flagged_sessions": flagged_sessions,
        "warning": (
            f"{len(flagged_sessions)} session(s) below minimum {MIN_STUDENTS_PER_SESSION} "
            f"students — manual review required."
            if flagged_sessions
            else None
        ),
    }


# ========================================================================
# PHASE 2 — Upload students for a course
# ========================================================================


def upload_students(course_id: int, file_path: str) -> List[Student]:
    """Parse and persist students for a specific course."""
    course = Course.query.get(course_id)
    if not course:
        raise ServiceError(f"Course {course_id} not found.")

    try:
        records = parse_students_file(file_path)
    except ParseError as e:
        raise ServiceError(str(e))

    wrong = [r for r in records if r["course_code"] != course.course_code]
    if wrong:
        codes = {r["course_code"] for r in wrong}
        raise ServiceError(
            f"Student file contains course codes not matching this course "
            f"({course.course_code}): {', '.join(codes)}"
        )

    section_map: Dict[str, Section] = {
        sec.section_number: sec
        for sec in Section.query.filter_by(course_id=course_id).all()
    }

    stored: List[Student] = []
    for rec in records:
        sec_num = rec["section_number"]
        if sec_num not in section_map:
            sec = Section(course_id=course_id, section_number=sec_num)
            db.session.add(sec)
            db.session.flush()
            section_map[sec_num] = sec
        section = section_map[sec_num]

        stu = Student.query.filter_by(student_id=rec["student_id"]).first()
        if stu:
            stu.student_name = rec["student_name"]
            stu.section_id = section.id
        else:
            stu = Student(
                student_id=rec["student_id"],
                student_name=rec["student_name"],
                section_id=section.id,
            )
            db.session.add(stu)
        stored.append(stu)

    try:
        db.session.commit()
    except IntegrityError as e:
        db.session.rollback()
        raise ServiceError(f"Database error storing students: {e}")

    logger.info("Stored %d students for course %s.", len(stored), course.course_code)
    return stored


# ========================================================================
# PHASE 2 — Conflict detection helper (Task 7)
# ========================================================================


def _detect_student_conflicts(course_id: int) -> List[Dict[str, Any]]:
    """
    [TASK 7] Check whether any student enrolled in this course is already
    assigned to another session whose actual time window overlaps with
    the sessions of this course.

    Returns list of conflict dicts (empty = no conflicts).
    """
    # Sessions for the current course
    new_sessions = Session.query.filter_by(course_id=course_id).all()
    if not new_sessions:
        return []

    # Collect (date, actual_start, actual_end) for each new session
    new_windows: List[Tuple[str, str, str]] = []
    for ses in new_sessions:
        ts = ses.time_slot
        if ses.actual_start and ses.actual_end:
            new_windows.append((str(ts.date), ses.actual_start, ses.actual_end))

    # Get all students for this course
    students_db = (
        Student.query.join(Section).filter(Section.course_id == course_id).all()
    )
    student_pk_set: Set[int] = {s.id for s in students_db}

    # Find all existing StudentSession records for these students (other courses)
    existing_ss = (
        db.session.query(StudentSession)
        .filter(StudentSession.student_id_fk.in_(student_pk_set))
        .join(StudentSession.session)
        .filter(Session.course_id != course_id)
        .all()
    )

    conflicts: List[Dict[str, Any]] = []
    for ss in existing_ss:
        existing_ses = ss.session
        existing_ts = existing_ses.time_slot
        e_date = str(existing_ts.date)
        e_start = existing_ses.actual_start or existing_ts.start_time
        e_end = existing_ses.actual_end or existing_ts.end_time

        for n_date, n_start, n_end in new_windows:
            if e_date != n_date:
                continue
            # Check overlap: two intervals [a,b] and [c,d] overlap iff a < d and c < b
            if _parse_hhmm(e_start) < _parse_hhmm(n_end) and _parse_hhmm(
                n_start
            ) < _parse_hhmm(e_end):
                student = ss.student
                conflicts.append(
                    {
                        "student_id": student.student_id,
                        "student_name": student.student_name,
                        "conflict_date": e_date,
                        "existing_course_id": existing_ses.course_id,
                        "existing_time": f"{e_start}-{e_end}",
                        "new_time": f"{n_start}-{n_end}",
                    }
                )
                break  # one conflict report per student is enough

    return conflicts


# ========================================================================
# PHASE 2 — Run micro scheduling for a course
# ========================================================================


def run_micro_scheduling(
    course_id: int,
    randomize: bool = False,
    time_limit_s: int = 30,
) -> Dict[str, Any]:
    """
    PHASE 2 ENTRY POINT for one course.
    Assigns all students of this course to sessions + devices.

    [TASK 7] Detects and reports overlapping exams without crashing.
    [TASK 3] Device uniqueness enforced inside MicroScheduler.
    """
    course = Course.query.get(course_id)
    if not course:
        raise ServiceError(f"Course {course_id} not found.")

    sessions = Session.query.filter_by(course_id=course_id).all()
    if not sessions:
        raise ServiceError(
            f"No sessions found for course {course_id}. Run macro scheduling first."
        )

    students_db = (
        Student.query.join(Section).filter(Section.course_id == course_id).all()
    )
    if not students_db:
        raise ServiceError(
            f"No students found for course {course_id}. Upload student file first."
        )

    # [TASK 7] Conflict detection — report but do not crash
    conflicts = _detect_student_conflicts(course_id)
    if conflicts:
        logger.warning(
            "[TASK 7] %d conflict(s) detected for course %s:",
            len(conflicts),
            course.course_code,
        )
        for c in conflicts:
            logger.warning(
                "  Student %s: existing %s vs new %s on %s",
                c["student_id"],
                c["existing_time"],
                c["new_time"],
                c["conflict_date"],
            )

    # Build algo inputs
    s_inputs = [
        StudentInput(
            student_pk=s.id,
            student_id=s.student_id,
            section_number=s.section.section_number if s.section else "0",
        )
        for s in students_db
    ]

    ses_inputs = [
        SessionInput(
            session_id=ses.id,
            lab_id=ses.lab_id,
            capacity=ses.lab.capacity,
            student_count=ses.capacity_used,
        )
        for ses in sessions
    ]

    lab_ids = {ses.lab_id for ses in sessions}
    devices_db = Device.query.filter(
        Device.lab_id.in_(lab_ids),
        Device.is_active,
    ).all()

    d_inputs = [
        DeviceInput(device_id=d.id, lab_id=d.lab_id, device_number=d.device_number)
        for d in devices_db
    ]

    try:
        micro = MicroScheduler(
            s_inputs,
            ses_inputs,
            d_inputs,
            randomize=randomize,
            time_limit_s=time_limit_s,
        )
        assignments = micro.solve()
    except MicroSchedulerError as e:
        raise ServiceError(f"Micro scheduling failed: {e}")

    # Clear previous micro assignments for this course
    session_ids = [ses.id for ses in sessions]
    StudentSession.query.filter(StudentSession.session_id.in_(session_ids)).delete(
        synchronize_session=False
    )
    db.session.flush()

    # Persist
    ss_records = []
    for a in assignments:
        ss = StudentSession(
            student_id_fk=a.student_pk,
            session_id=a.session_id,
            device_id=a.device_id,
        )
        db.session.add(ss)
        ss_records.append(ss)

    for ses in sessions:
        ses.is_micro_scheduled = True

    try:
        db.session.commit()
    except IntegrityError as e:
        db.session.rollback()
        raise ServiceError(f"Database error persisting micro assignments: {e}")

    logger.info(
        "Micro-scheduled %d students for course %s.",
        len(ss_records),
        course.course_code,
    )
    return {
        "assigned": len(ss_records),
        "conflicts": conflicts,
    }


# ========================================================================
# PHASE 2 — Full schedule (all courses)
# ========================================================================


def generate_full_schedule(
    randomize: bool = False, time_limit_s: int = 30
) -> Dict[str, Any]:
    """
    Run micro scheduling for ALL courses that have sessions.
    Returns summary stats including any conflicts.
    """
    courses = Course.query.filter_by(is_scheduled=True).all()
    if not courses:
        raise ServiceError("No scheduled courses. Run macro scheduling first.")

    results: Dict[str, Any] = {"success": [], "failed": [], "all_conflicts": []}
    for course in courses:
        try:
            result = run_micro_scheduling(
                course.id, randomize=randomize, time_limit_s=time_limit_s
            )
            entry = {
                "course_id": course.id,
                "course_code": course.course_code,
                "assigned": result["assigned"],
            }
            if result["conflicts"]:
                entry["conflicts"] = result["conflicts"]
                results["all_conflicts"].extend(result["conflicts"])
            results["success"].append(entry)
        except ServiceError as e:
            logger.warning("Micro failed for course %s: %s", course.course_code, e)
            results["failed"].append(
                {
                    "course_id": course.id,
                    "course_code": course.course_code,
                    "reason": str(e),
                }
            )

    return results


# ========================================================================
# TASK 8 — Validation & Consistency Checks
# ========================================================================


def validate_schedule() -> Dict[str, Any]:
    """
    [TASK 8] Run full consistency checks on the current schedule:
      1. No overlapping sessions in the same lab.
      2. No capacity violations (more students than devices in a session).
      3. No device duplication within a session.
      4. No lab conflicts (same lab, same time, two courses).
      5. No student assigned to two overlapping sessions.

    Returns a report dict with lists of violations.
    """
    report: Dict[str, Any] = {
        "overlapping_lab_sessions": [],
        "capacity_violations": [],
        "device_duplicates": [],
        "lab_conflicts": [],
        "student_time_conflicts": [],
        "ok": True,
    }

    sessions: List[Session] = Session.query.all()
    ts_map = {ts.id: ts for ts in TimeSlot.query.all()}

    # Check 1 & 4: overlapping sessions / lab conflicts ====================
    # Group sessions by lab_id
    from collections import defaultdict

    by_lab: Dict[int, List[Session]] = defaultdict(list)
    for ses in sessions:
        by_lab[ses.lab_id].append(ses)

    for lab_id, lab_sessions in by_lab.items():
        for i, a in enumerate(lab_sessions):
            for b in lab_sessions[i + 1 :]:
                ts_a = ts_map.get(a.timeslot_id)
                ts_b = ts_map.get(b.timeslot_id)
                if not ts_a or not ts_b:
                    continue
                if str(ts_a.date) != str(ts_b.date):
                    continue
                # Use actual times if available, else fall back to slot times
                a_start = a.actual_start or ts_a.start_time
                a_end = a.actual_end or ts_a.end_time
                b_start = b.actual_start or ts_b.start_time
                b_end = b.actual_end or ts_b.end_time

                if _parse_hhmm(a_start) < _parse_hhmm(b_end) and _parse_hhmm(
                    b_start
                ) < _parse_hhmm(a_end):
                    entry = {
                        "lab_id": lab_id,
                        "session_a": a.id,
                        "session_b": b.id,
                        "date": str(ts_a.date),
                        "time_a": f"{a_start}-{a_end}",
                        "time_b": f"{b_start}-{b_end}",
                    }
                    if a.course_id != b.course_id:
                        report["lab_conflicts"].append(entry)
                        report["ok"] = False
                    else:
                        report["overlapping_lab_sessions"].append(entry)
                        report["ok"] = False

    # Check 2: capacity violations =========================================
    for ses in sessions:
        count = StudentSession.query.filter_by(session_id=ses.id).count()
        lab = ses.lab
        if count > lab.capacity:
            report["capacity_violations"].append(
                {
                    "session_id": ses.id,
                    "lab_id": ses.lab_id,
                    "capacity": lab.capacity,
                    "assigned": count,
                }
            )
            report["ok"] = False

    # Check 3: device duplicates ============================================
    for ses in sessions:
        ss_list = StudentSession.query.filter_by(session_id=ses.id).all()
        device_ids = [ss.device_id for ss in ss_list]
        seen: Set[int] = set()
        for did in device_ids:
            if did in seen:
                report["device_duplicates"].append(
                    {
                        "session_id": ses.id,
                        "device_id": did,
                    }
                )
                report["ok"] = False
            seen.add(did)

    # Check 5: student time conflicts ======================================
    # For each student, collect all their sessions with time windows
    student_sessions_map: Dict[int, List[Dict]] = defaultdict(list)
    for ses in sessions:
        ts = ts_map.get(ses.timeslot_id)
        if not ts:
            continue
        a_start = ses.actual_start or ts.start_time
        a_end = ses.actual_end or ts.end_time
        for ss in ses.student_sessions:
            student_sessions_map[ss.student_id_fk].append(
                {
                    "session_id": ses.id,
                    "course_id": ses.course_id,
                    "date": str(ts.date),
                    "start": a_start,
                    "end": a_end,
                }
            )

    for student_pk, slist in student_sessions_map.items():
        for i, a in enumerate(slist):
            for b in slist[i + 1 :]:
                if a["date"] != b["date"]:
                    continue
                if a["course_id"] == b["course_id"]:
                    continue
                if _parse_hhmm(a["start"]) < _parse_hhmm(b["end"]) and _parse_hhmm(
                    b["start"]
                ) < _parse_hhmm(a["end"]):
                    report["student_time_conflicts"].append(
                        {
                            "student_pk": student_pk,
                            "session_a": a["session_id"],
                            "session_b": b["session_id"],
                            "date": a["date"],
                            "time_a": f"{a['start']}-{a['end']}",
                            "time_b": f"{b['start']}-{b['end']}",
                        }
                    )
                    report["ok"] = False

    total_issues = (
        len(report["overlapping_lab_sessions"])
        + len(report["capacity_violations"])
        + len(report["device_duplicates"])
        + len(report["lab_conflicts"])
        + len(report["student_time_conflicts"])
    )
    report["total_issues"] = total_issues
    if total_issues == 0:
        logger.info("[TASK 8] Schedule validation passed — no issues found.")
    else:
        logger.warning("[TASK 8] Schedule validation found %d issue(s).", total_issues)

    return report


# ========================================================================
# Query helpers
# ========================================================================


def get_full_schedule_data() -> List[Dict[str, Any]]:
    """
    Returns the full flat schedule suitable for export.
    Includes actual_start / actual_end for correct times.
    """
    rows = (
        db.session.query(StudentSession)
        .join(StudentSession.session)
        .join(Session.time_slot)
        .join(Session.lab)
        .join(StudentSession.student)
        .join(Student.section)
        .join(Section.course)
        .order_by(
            TimeSlot.date,
            Session.actual_start,
            Course.course_code,
            Student.student_id,
        )
        .all()
    )

    result = []
    for ss in rows:
        stu = ss.student
        ses = ss.session
        ts = ses.time_slot
        lab = ses.lab
        dev = ss.device
        sec = stu.section
        crs = sec.course if sec else None

        # [TASK 2] Use actual_start / actual_end if available
        start_time = ses.actual_start or ts.start_time
        end_time = ses.actual_end or ts.end_time

        result.append(
            {
                "student_name": stu.student_name,
                "student_id": stu.student_id,
                "course_code": crs.course_code if crs else "",
                "course_name": crs.course_name if crs else "",
                "section_number": sec.section_number if sec else "",
                "lab_name": lab.lab_name,
                "lab_number": lab.lab_number,
                "device_number": dev.device_number,
                "date": str(ts.date),
                "day_name": ts.day_name,
                "start_time": start_time,
                "end_time": end_time,
                "slot_start": ts.start_time,
                "slot_end": ts.end_time,
            }
        )
    return result


def generate_wasted_time_report(plans, scheduler):
    """
    Analyzes the finalized list of SessionPlan dataclasses and compares
    exam durations against the physical timeslot durations.
    """
    # Create a quick dictionary to look up course durations in O(1) time
    courses_dict = {c.course_id: c for c in scheduler.courses}

    # Dictionary to group exams by (lab_id, time_slot_id)
    slot_usage = defaultdict(int)

    for session in plans:
        # Create a unique key for the specific room and timeslot
        slot_key = (session.lab_id, session.time_slot_id)

        # Look up the exam's duration in minutes
        exam_duration = courses_dict[session.course_id].duration_mins

        # Add the exam's duration to this slot's total used time
        slot_usage[slot_key] += exam_duration

    logger.info("\n---  WASTED TIME REPORT  ---")
    total_wasted_university_minutes = 0

    for slot_key, used_minutes in slot_usage.items():
        lab_id, time_slot_id = slot_key

        # Look up the total minutes the slot is physically open
        total_slot_minutes = scheduler.time_slots_dict[time_slot_id].duration_mins

        # Calculate wasted time
        wasted_minutes = total_slot_minutes - used_minutes
        total_wasted_university_minutes += wasted_minutes

        # Only print if time is actually being wasted (allowing a 10 min buffer for transition)
        if wasted_minutes > 10:
            logger.info(
                f"Lab ID: {lab_id} | TimeSlot ID: {time_slot_id} ({total_slot_minutes} mins total)"
            )
            logger.info(
                f"  -> Used by Exam: {used_minutes} mins | WASTED: {wasted_minutes} mins"
            )

    logger.info("-" * 30)
    logger.info(
        f"TOTAL WASTED TIME ACROSS ALL LABS: {total_wasted_university_minutes} minutes"
    )
    logger.info(
        f"Equivalent to {total_wasted_university_minutes / 60:.2f} hours of empty labs!\n"
    )
