from ortools.sat.python import cp_model

model = cp_model.CpModel()

# --- MOCK DATA ---
courses = {
    "CS101": {"enrolled": 50, "duration": 60},
    "HUM100": {"enrolled": 300, "duration": 90},
    "MATH201": {"enrolled": 120, "duration": 120},
}
labs = {
    "Lab_1": {"capacity": 40},
    "Lab_2": {"capacity": 45},
    "Lab_Large": {"capacity": 100},
}
# Accounts for the 10-min break rule
sessions = {
    "Session_1": {"date": "2026-05-18", "start_time": "10:00", "end_time": "11:00"},
    "Session_2": {
        "date": "2026-05-18",
        "start_time": "11:30",
        "end_time": "12:30",
    },
    "Session_3": {"date": "2026-05-19", "start_time": "10:00", "end_time": "12:00"},
}

# --- DECISION VARIABLES ---
# Decision variable: number of students assigned to each (course, lab, session) tuple
assigned_students = {}
# Decision variable: boolean flag indicating if a lab is open for a (course, lab, session) tuple
is_lab_open = {}

for c in courses:
    for l in labs:  # noqa: E741
        for s in sessions:
            # Integer variable: number of students assigned to this course-lab-session combination
            assigned_students[(c, l, s)] = model.NewIntVar(
                0, labs[l]["capacity"], f"assigned_{c}_{l}_{s}"
            )
            # Boolean variable: whether this lab session is open for this course
            is_lab_open[(c, l, s)] = model.NewBoolVar(f"open_{c}_{l}_{s}")

# --- HARD CONSTRAINTS ---
# FR-Algo-02: Capacity Enforcement
for c in courses:
    for l in labs:  # noqa: E741
        for s in sessions:
            # Lab capacity limit for enforcing maximum students constraint
            limit = labs[l]["capacity"]
            model.Add(assigned_students[(c, l, s)] <= limit * is_lab_open[(c, l, s)])
print("Constraitnt 1 done")


# FR-Algo-04: Session Integrity / Single-Course Rule
# "Each lab must host only one course at a time, preventing mixed-course sessions."
for l in labs:
    for s in sessions:
        # 1. Gather the ON/OFF switches for ALL courses for this specific lab and session
        # List of boolean variables representing whether each course is offered in this lab-session
        switches_for_this_room_and_time = [is_lab_open[(c, l, s)] for c in courses]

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
        for s in sessions  # noqa: E741
    ]

    # 2. Tell the algorithm that the sum of these assigned seats MUST exactly equal the total enrolled headcount
    # Total number of students enrolled in this course
    enrolled_count = courses[c]["enrolled"]
    model.Add(sum(total_seats_for_course) == enrolled_count)

print("Constraitnt 4 done")


# Total Allocation Rule
# "Every enrolled student must be allocated a seat."
for c in courses:
    # 1. Gather all the assigned student variables for this specific course across ALL labs and ALL sessions
    # List of variables representing student assignments for this course across all available lab-sessions
    total_seats_for_course = [
        assigned_students[(c, l, s)] for l in labs for s in sessions
    ]

    # 2. Tell the algorithm that the sum of these assigned seats MUST exactly equal the total enrolled headcount
    # Total number of students enrolled in this course
    enrolled_count = courses[c]["enrolled"]
    model.Add(sum(total_seats_for_course) == enrolled_count)
print("Constraitnt 5 done")


# --- OBJECTIVE FUNCTION ---

# List of all boolean variables representing whether each lab session is active
all_switches = [is_lab_open[(c, l, s)] for c in courses for l in labs for s in sessions]

# Tell the algorithm to find the mathematically perfect setup that uses the FEWEST number of "ON" switches
model.Minimize(sum(all_switches))

print("Objective Function applied! The algorithm will now optimize for fewest labs.")


# --- EXECUTE THE CORE ENGINE ---
print("Running the CP-SAT Solver...")
# Solver instance that executes the constraint programming model
solver = cp_model.CpSolver()

# Optional: Set a time limit just in case the data is too massive (satisfies NFR-Perf-01)
solver.parameters.max_time_in_seconds = 300.0

# Solver execution result status (OPTIMAL, FEASIBLE, INFEASIBLE)
status = solver.Solve(model)

if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
    print("SUCCESS! A conflict-free 'Numbers Blueprint' was successfully calculated.")

    print("--- FINAL PHASE 1 BLUEPRINT ---\n")
    for c in courses:
        for s in sessions:
            for l in labs:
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
