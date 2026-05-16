from dataclasses import dataclass
import logging
from typing import Dict, List
from ortools.sat.python import cp_model

logger = logging.getLogger(__name__)

MIN_STUDENTS_PER_SESSION = 15


class MacroSchedulerError(Exception):
    pass


# inputs
@dataclass
class CourseInput:
    course_id: int
    students_num: int
    duration_mins: int


@dataclass
class LabInput:
    lab_id: int
    capacity: int
    available_time_slots: list


@dataclass
class TimeSlotInput:
    time_slot_id: int
    duration_mins: int
    day_id: int


# outputs
@dataclass
class SessionPlan:
    course_id: int
    lab_id: int
    time_slot_id: int
    student_count: int
    flagged: bool = False


class MacroScheduler:
    def __init__(self, courses, labs, time_slots, time_limit_s=60):
        self.courses = courses
        self.feasible_pairs = {}
        self.labs_dict = {}
        self.time_slots_dict = {}
        self.time_limit = time_limit_s

        # dicts to access labs/time_slots in constant time
        for lab in labs:
            self.labs_dict[lab.lab_id] = lab

        for time_slot in time_slots:
            self.time_slots_dict[time_slot.time_slot_id] = time_slot

    # filter data so cp-sat doesn't have to calculate all the combinations
    # this only gives combinations of labs and exams that actually fit in the time slot
    # makes sure the exam duration is not longer than available time slot
    def _find_feasable_pairs(self):
        for course in self.courses:
            valid_pairs = []
            for lab in self.labs_dict.values():
                for time_slot_id in lab.available_time_slots:
                    # make sure the timeslot actually exists
                    if time_slot_id not in self.time_slots_dict:
                        continue
                    if (
                        self.time_slots_dict[time_slot_id].duration_mins
                        >= course.duration_mins
                    ):
                        valid_pairs.append((lab.lab_id, time_slot_id))
            self.feasible_pairs[course.course_id] = valid_pairs

    # creates the bool variables for the cp-sat cp_model
    def build_model(self):
        model = cp_model.CpModel()

        self.x_vars = {}
        self.y_vars = {}

        # filling the lab variables (x_vars)
        for course in self.courses:
            # every COURSE has a dict
            self.x_vars[course.course_id] = {}
            pairs = self.feasible_pairs[course.course_id]

            for pair in pairs:
                lab_id = pair[0]
                time_slot_id = pair[1]
                var = model.NewIntVar(
                    0, 
                    10,  # max_possible_sessions #TODO: What? 
                    f"course_{course.course_id}_lab_{lab_id}_timeslot_{time_slot_id}"
                )
                self.x_vars[course.course_id][(lab_id, time_slot_id)] = var

            # every DAY has a dict
            self.y_vars[course.course_id] = {}
            possible_days = set()
            for pair in pairs:
                possible_days.add(self.time_slots_dict[pair[1]].day_id)
            for day_id in possible_days:
                day_var = model.NewBoolVar(f"course_{course.course_id}_day_{day_id}")
                self.y_vars[course.course_id][day_id] = day_var

        # apply rules for the model
        self._add_capacity_rule(model)
        self._add_time_knapsack_rule(model)
        # self._add_exclusivity_rule(model)
        self._add_same_day_rule(model)

        all_active_room_vars = []
        for course in self.courses:
            for var in self.x_vars[course.course_id].values():
                all_active_room_vars.append(var)
        model.Minimize(sum(all_active_room_vars))

        return model

    def solve(self):
        self._find_feasable_pairs()
        model = self.build_model()
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = self.time_limit
        status = solver.Solve(model)

        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            raise MacroSchedulerError("Could not find a feasible schedule!")

        return self._extract_plans(solver)

    def _extract_plans(self, solver):
        final_schedule = []
        for course in self.courses:
            students_remaining = course.students_num
            for pair, var in self.x_vars[course.course_id].items():
                
                sessions_assigned = solver.Value(var)
                
                if sessions_assigned > 0:
                    lab_id = pair[0]
                    time_slot_id = pair[1]
                    lab_cap = self.labs_dict[lab_id].capacity
                    
                    for _ in range(sessions_assigned):
                        if students_remaining <= 0:
                            break
                            
                        assigned_count = min(students_remaining, lab_cap)
                        students_remaining -= assigned_count
                        flagged = assigned_count < MIN_STUDENTS_PER_SESSION
                        
                        plan = SessionPlan(
                            course_id=course.course_id,
                            lab_id=lab_id,
                            time_slot_id=time_slot_id,
                            student_count=assigned_count,
                            flagged=flagged,
                        )
                        final_schedule.append(plan)
        return final_schedule

    def _add_capacity_rule(self, model):
        for course in self.courses:
            capacity_math = []
            for pair, var in self.x_vars[course.course_id].items():
                lab_id = pair[0]
                lab_capacity = self.labs_dict[lab_id].capacity
                capacity_math.append(var * lab_capacity)
            model.Add(sum(capacity_math) >= course.students_num)

    def _add_time_knapsack_rule(self, model):
            TRANSITION_BUFFER_MINS = 10
            rooms_used = {}

            for course in self.courses:
                for pair, var in self.x_vars[course.course_id].items():
                    if pair not in rooms_used:
                        rooms_used[pair] = []
                    rooms_used[pair].append((var, course.duration_mins))

            for pair, exams_in_room in rooms_used.items():
                max_duration = self.time_slots_dict[pair[1]].duration_mins
                time_math = []
                for var, duration in exams_in_room:
                    cost_with_buffer = duration + TRANSITION_BUFFER_MINS
                    time_math.append(var * cost_with_buffer)
                model.Add(sum(time_math) <= (max_duration + TRANSITION_BUFFER_MINS))

    def _add_same_day_rule(self, model):
        for course in self.courses:
            day_vars = list(self.y_vars[course.course_id].values())
            model.AddExactlyOne(day_vars)
            for pair, var in self.x_vars[course.course_id].items():
                time_slot_id = pair[1]
                day_id = self.time_slots_dict[time_slot_id].day_id
                day_var = self.y_vars[course.course_id][day_id]
                # model.Add(var <= day_var)
                model.Add(var <= day_var * 10) # 10 is the max_possible_sessions #TODO: What?


def merge_small_sessions(
    plans: List[SessionPlan],
    labs: Dict[int, LabInput],
) -> List[SessionPlan]:
    """
    [TASK 5] Try to merge sessions below MIN_STUDENTS_PER_SESSION with another
    session of the SAME course in the same timeslot (if lab capacity allows).
    Unresolved small sessions remain in the list but stay flagged.
    """
    normal = [p for p in plans if not p.flagged]
    flagged = [p for p in plans if p.flagged]
    dropped = []

    for small in flagged:
        merged = False
        for big in normal:
            if (
                big.course_id == small.course_id
                and big.time_slot_id == small.time_slot_id
                and big.lab_id != small.lab_id
            ):
                lab_cap = labs[big.lab_id].capacity
                if big.student_count + small.student_count <= lab_cap:
                    big.student_count += small.student_count
                    merged = True
                    logger.info(
                        "[TASK 5] Merged small session (course=%d lab=%d %d stu) "
                        "into lab=%d. New count=%d.",
                        small.course_id,
                        small.lab_id,
                        small.student_count,
                        big.lab_id,
                        big.student_count,
                    )
                    break
        if not merged:
            logger.warning(
                "[TASK 5] Cannot merge session (course=%d lab=%d %d stu). "
                "Kept flagged for manual review.",
                small.course_id,
                small.lab_id,
                small.student_count,
            )
            dropped.append(small)

    return normal + dropped



    # def _add_exclusivity_rule(self, model):
    #     rooms_used = {}
    #     for course in self.courses:
    #         for pair, var in self.x_vars[course.course_id].items():
    #             if pair not in rooms_used.keys():
    #                 rooms_used[pair] = []
    #             rooms_used[pair].append(var)

    #     for variables_in_room in rooms_used.values():
    #         model.AddAtMostOne(variables_in_room)
