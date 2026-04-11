from datetime import datetime

from ortools.sat.python import cp_model

model = cp_model.CpModel()

# --- MOCK DATA ---
courses = {
    "CS101_Sec1": {"enrolled": 50, "duration": 60},
    "HUM100_Sec1": {"enrolled": 150, "duration": 90},
    "HUM100_Sec2": {"enrolled": 150, "duration": 90},
    "MATH201_Sec1": {"enrolled": 120, "duration": 120},
}
labs = {
    "Lab_1": {
        "capacity": 40,
        "available_sessions": [
            "Session_1",
            "Session_3",
            "Session_4",
        ],
    },
    "Lab_2": {
        "capacity": 45,
        "available_sessions": ["Session_1", "Session_2", "Session_3", "Session_4"],
    },
    "Lab_Large": {
        "capacity": 100,
        "available_sessions": [
            "Session_2",
            "Session_3",
            "Session_4",
        ],
    },
}
# Accounts for the 10-min break rule
sessions = {
    "Session_1": {
        "date": "2026-05-18",
        "start_time": "10:00",
        "end_time": "12:00",
    },  # 120 mins
    "Session_2": {
        "date": "2026-05-18",
        "start_time": "12:30",
        "end_time": "14:30",
    },  # 120 mins
    "Session_3": {
        "date": "2026-05-19",
        "start_time": "10:00",
        "end_time": "12:00",
    },  # 120 mins
    "Session_4": {
        "date": "2026-05-19",
        "start_time": "12:30",
        "end_time": "14:30",
    },  # 120 mins
}


# Helper function to calculate session duration in minutes
def get_session_duration(start, end):
    time_format = "%H:%M"
    tdelta = datetime.strptime(end, time_format) - datetime.strptime(start, time_format)
    return int(tdelta.total_seconds() / 60)


# --- DECISION VARIABLES ---
# Decision variable: number of students assigned to each (course, lab, session) tuple
assigned_students = {}
# Decision variable: boolean flag indicating if a lab is open for a (course, lab, session) tuple
is_lab_open = {}

for c in courses:
    course_duration = courses[c]["duration"]
    for s in sessions:
        session_duration = get_session_duration(
            sessions[s]["start_time"], sessions[s]["end_time"]
        )
        for l in labs:
            if s in labs[l]["available_sessions"]:
                assigned_students[(c, l, s)] = model.NewIntVar(
                    0, labs[l]["capacity"], f"assigned_{c}_{l}_{s}"
                )
                is_lab_open[(c, l, s)] = model.NewBoolVar(f"open_{c}_{l}_{s}")

                # Apply the duration constraint
                if session_duration < course_duration:
                    model.Add(is_lab_open[(c, l, s)] == 0)
            else:
                # If the lab is closed, we don't even give the solver the option to use it.
                pass

# --- HARD CONSTRAINTS ---
# FR-Algo-02: Capacity Enforcement
for c in courses:
    for l in labs:  # noqa: E741
        for s in sessions:
            # Lab capacity limit for enforcing maximum students constraint
            if (c, l, s) in assigned_students:
                limit = labs[l]["capacity"]
                model.Add(
                    assigned_students[(c, l, s)] <= limit * is_lab_open[(c, l, s)]
                )
print("Constraitnt 1 done")


# FR-Algo-04: Session Integrity / Single-Course Rule
# "Each lab must host only one course at a time, preventing mixed-course sessions."
for l in labs:
    for s in sessions:
        # 1. Gather the ON/OFF switches for ALL courses for this specific lab and session
        # List of boolean variables representing whether each course is offered in this lab-session
        switches_for_this_room_and_time = [
            is_lab_open[(c, l, s)] for c in courses if (c, l, s) in is_lab_open
        ]
        # 2. Tell the algorithm that at most ONE of these switches can be True (1)
        model.AddAtMostOne(switches_for_this_room_and_time)
print("Constraitnt 2 done")

# FR-Algo-05: Minimum Students Number for a Lab
# "The system must require a minimum of 15 enrolled students to open a new lab session."
for c in courses:
    for l in labs:
        for s in sessions:
            # If the switch is 1 (ON), assigned_students must be >= 15.
            # If the switch is 0 (OFF), assigned_students must be >= 0.
            if (c, l, s) in assigned_students:
                model.Add(assigned_students[(c, l, s)] >= 15 * is_lab_open[(c, l, s)])
print("Constraitnt 3 done")


# Total Allocation Rule
# "Every enrolled student must be allocated a seat."
for c in courses:
    # 1. Gather all the assigned student variables for this specific course across ALL labs and ALL sessions
    # List of variables representing student assignments for this course across all available lab-sessions
    total_seats_for_course = [
        assigned_students[(c, l, s)]
        for l in labs
        for s in sessions
        if (c, l, s) in assigned_students
    ]

    # 2. Tell the algorithm that the sum of these assigned seats MUST exactly equal the total enrolled headcount
    # Total number of students enrolled in this course
    enrolled_count = courses[c]["enrolled"]
    model.Add(sum(total_seats_for_course) == enrolled_count)
print("Constraitnt 4 done")


# --- OBJECTIVE FUNCTION ---

# List of all boolean variables representing whether each lab session is active
all_switches = [
    is_lab_open[(c, l, s)]
    for c in courses
    for l in labs
    for s in sessions
    if (c, l, s) in is_lab_open
]

# Tell the algorithm to find the mathematically perfect setup that uses the FEWEST number of "ON" switches
model.Minimize(sum(all_switches))

print("Objective Function applied! The algorithm will now optimize for fewest labs.")


# --- EXECUTE THE CORE ENGINE ---
print("Running the CP-SAT Solver...")
solver = cp_model.CpSolver()

solver.parameters.max_time_in_seconds = 300

status = solver.Solve(model)

if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
    print("SUCCESS! A conflict-free 'Numbers Blueprint' was successfully calculated.")
    print(status)
    print("--- FINAL PHASE 1 BLUEPRINT ---\n")
    for c in courses:
        for s in sessions:
            for l in labs:
                # THE FIX: Only check the solver if the variable actually exists!
                if (c, l, s) in is_lab_open:
                    # 1. Ask the solver: "Did you turn this room switch to 1?"
                    if solver.Value(is_lab_open[(c, l, s)]) == 1:
                        # 2. Ask the solver: "How many students did you assign here?"
                        assigned_count = solver.Value(assigned_students[(c, l, s)])

                        # 3. Fetch the date and time from our mock data
                        date = sessions[s]["date"]
                        time_block = (
                            f"{sessions[s]['start_time']} - {sessions[s]['end_time']}"
                        )

                        # 4. Print the exact format required by Task 2 specifications
                        print(
                            f"Course: {c} | {date} ({time_block}) | {l} | Seats Assigned: {assigned_count}"
                        )
else:
    print(
        "FAILED: The algorithm could not find a way to seat everyone without breaking the rules."
    )
