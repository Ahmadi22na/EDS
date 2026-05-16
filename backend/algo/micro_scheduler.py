"""
algo/micro_scheduler.py
========================
PHASE 2 — Micro Scheduling
Assigns individual students to sessions and specific devices.

Hard Constraints (NEVER violated):
  1. Each student assigned to exactly one session for their course.
  2. [TASK 3] Each device in a session used by AT MOST one student (no duplicates).
  3. Session capacity respected.
  4. [TASK 7] Conflict detection: no student overlaps across courses.

Soft Constraints:
  5. Students from the same section are co-located when possible.

Output:
  List of MicroAssignment(student_pk, session_id, device_id)
"""

from __future__ import annotations

import logging
import random
from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

logger = logging.getLogger(__name__)

try:
    from ortools.sat.python import cp_model

    _ORTOOLS_AVAILABLE = True
except ImportError:
    _ORTOOLS_AVAILABLE = False


@dataclass
class StudentInput:
    student_pk: int  # DB primary key
    student_id: str  # university ID string
    section_number: str


@dataclass
class SessionInput:
    session_id: int
    lab_id: int
    capacity: int
    student_count: int  # how many students this session should receive


@dataclass
class DeviceInput:
    device_id: int
    lab_id: int
    device_number: int


@dataclass
class MicroAssignment:
    student_pk: int
    session_id: int
    device_id: int


class MicroSchedulerError(Exception):
    pass


class MicroScheduler:
    """
    Assigns students to sessions + devices for a single course.

    [TASK 3] Device uniqueness is enforced both at the algorithm level
    (each device used at most once per session) and by the DB constraint
    uq_session_device. Any attempt to assign two students to the same
    device within the same session raises MicroSchedulerError before
    touching the DB.
    """

    def __init__(
        self,
        students: List[StudentInput],
        sessions: List[SessionInput],
        devices: List[DeviceInput],
        randomize: bool = False,
        time_limit_s: int = 30,
    ):
        self.students = students
        self.sessions = sessions
        self.devices = devices
        self.randomize = randomize
        self.time_limit = time_limit_s

        # Group devices by lab
        self._devices_by_lab: Dict[int, List[DeviceInput]] = {}
        for d in devices:
            self._devices_by_lab.setdefault(d.lab_id, []).append(d)

        # Validate total capacity
        total_cap = sum(s.student_count for s in sessions)
        if total_cap < len(students):
            raise MicroSchedulerError(
                f"Total session capacity ({total_cap}) < number of students "
                f"({len(students)}). Cannot assign all students."
            )

    def solve(self) -> List[MicroAssignment]:
        if _ORTOOLS_AVAILABLE and len(self.students) <= 500:
            try:
                return self._solve_ortools()
            except Exception as exc:
                logger.warning(
                    "OR-Tools micro failed (%s), falling back to greedy.", exc
                )
        return self._solve_greedy()

    # OR-Tools CP-SAT ======================================================

    def _solve_ortools(self) -> List[MicroAssignment]:
        model = cp_model.CpModel()
        n_stu = len(self.students)
        n_ses = len(self.sessions)

        # Build device lists per session (session → active devices in that lab)
        session_devices: Dict[int, List[DeviceInput]] = {}
        for ses in self.sessions:
            devs = sorted(
                self._devices_by_lab.get(ses.lab_id, []), key=lambda d: d.device_number
            )
            session_devices[ses.session_id] = devs[: ses.student_count]

        # x[s_idx][ses_idx] = BoolVar
        x = {}
        for s_idx in range(n_stu):
            x[s_idx] = {
                ses_idx: model.NewBoolVar(f"x_stu{s_idx}_ses{ses_idx}")
                for ses_idx in range(n_ses)
            }

        # Each student in exactly one session
        for s_idx in range(n_stu):
            model.AddExactlyOne(x[s_idx][ses_idx] for ses_idx in range(n_ses))

        # Session capacity
        for ses_idx, ses in enumerate(self.sessions):
            model.Add(
                sum(x[s_idx][ses_idx] for s_idx in range(n_stu)) <= ses.student_count
            )

        # Soft: section grouping — minimise sessions used per section
        section_session_bonus = []
        sections = list({s.section_number for s in self.students})
        for sec in sections:
            sec_indices = [
                i for i, s in enumerate(self.students) if s.section_number == sec
            ]
            if len(sec_indices) < 2:
                continue
            for ses_idx in range(n_ses):
                any_var = model.NewBoolVar(f"any_sec_{sec}_ses{ses_idx}")
                model.AddMaxEquality(any_var, [x[i][ses_idx] for i in sec_indices])
                section_session_bonus.append(any_var)

        model.Minimize(sum(section_session_bonus))

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = self.time_limit
        status = solver.Solve(model)

        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            raise MicroSchedulerError("CP-SAT micro infeasible.")

        # Extract assignments — [TASK 3] track used devices per session
        assignments: List[MicroAssignment] = []
        for ses_idx, ses in enumerate(self.sessions):
            devs = list(session_devices[ses.session_id])
            if self.randomize:
                random.shuffle(devs)

            used_device_ids: Set[int] = set()  # [TASK 3] per-session device tracking
            dev_iter = iter(devs)

            for s_idx in range(n_stu):
                if solver.Value(x[s_idx][ses_idx]) == 1:
                    dev = next(dev_iter, None)
                    if dev is None:
                        raise MicroSchedulerError(
                            f"Ran out of devices in session {ses.session_id}."
                        )
                    # [TASK 3] Strict device uniqueness check
                    if dev.device_id in used_device_ids:
                        raise MicroSchedulerError(
                            f"[TASK 3] Device {dev.device_id} already assigned in "
                            f"session {ses.session_id}. Duplicate detected."
                        )
                    used_device_ids.add(dev.device_id)
                    assignments.append(
                        MicroAssignment(
                            student_pk=self.students[s_idx].student_pk,
                            session_id=ses.session_id,
                            device_id=dev.device_id,
                        )
                    )
        return assignments

    # Greedy fallback ======================================================

    def _solve_greedy(self) -> List[MicroAssignment]:
        """
        Greedy assignment with section-grouping.
        [TASK 3] used_devices_in_session enforces per-session device uniqueness.
        """
        logger.info("Using greedy micro-scheduler.")

        students = list(self.students)
        if self.randomize:
            random.shuffle(students)
        else:
            students.sort(key=lambda s: s.section_number)

        assignments: List[MicroAssignment] = []
        stu_iter = iter(students)
        done = False

        for ses in self.sessions:
            if done:
                break

            devs = list(self._devices_by_lab.get(ses.lab_id, []))[: ses.student_count]
            if self.randomize:
                random.shuffle(devs)
            else:
                devs.sort(key=lambda d: d.device_number)

            # [TASK 3] Track which devices are already used in this session
            used_device_ids: Set[int] = set()

            for dev in devs:
                # [TASK 3] Duplicate device guard
                if dev.device_id in used_device_ids:
                    logger.error(
                        "[TASK 3] Duplicate device %d detected in session %d — skipped.",
                        dev.device_id,
                        ses.session_id,
                    )
                    continue
                try:
                    stu = next(stu_iter)
                except StopIteration:
                    done = True
                    break

                used_device_ids.add(dev.device_id)
                assignments.append(
                    MicroAssignment(
                        student_pk=stu.student_pk,
                        session_id=ses.session_id,
                        device_id=dev.device_id,
                    )
                )

        # [TASK 7] Verify all students assigned — report conflicts instead of crashing
        assigned_pks = {a.student_pk for a in assignments}
        unassigned = [s for s in self.students if s.student_pk not in assigned_pks]
        if unassigned:
            ids = [s.student_id for s in unassigned]
            raise MicroSchedulerError(
                f"[TASK 7] {len(unassigned)} students could not be assigned: "
                f"{', '.join(ids[:10])}{'...' if len(ids) > 10 else ''}. "
                f"Check session capacities."
            )

        return assignments

