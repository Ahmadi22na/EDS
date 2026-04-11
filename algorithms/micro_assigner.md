//All input data is valid and pre-cleaned
Lab availability constraints are already handled before this phase
No external system calls are required (pure algorithmic processing)

This phase represents the core engine of the system:

Convert raw academic data → structured sessions
Convert sessions → individual student assignments
Convert assignments → final reports


##  Pseudo-code: Scheduling & Assignment Logic

### 1. Generate Sessions (Macro Scheduling)

For each course:

 Get total number of students
 Get available labs with capacities

```
for each course in courses:
    remaining_students = total_students(course)

    for each lab in labs:
        if remaining_students <= 0:
            break

        create new session:
            assign course
            assign lab
            assign date & time
            capacity = lab.capacity

        remaining_students -= lab.capacity

        add session to sessions_list
```

---

### 2. Assign Students to Sessions (Micro Assignment)

For each course:

 Get list of enrolled students
 Shuffle students randomly
 Distribute them across sessions

```
for each course in courses:
    students_list = get_students(course)

    shuffle(students_list)

    course_sessions = get_sessions(course)

    index = 0

    for each session in course_sessions:
        for seat in range(session.capacity):

            if index >= len(students_list):
                break

            student = students_list[index]

            create assignment:
                student_id
                student_name
                course_id
                course_code
                section
                lab
                session
                date
                time
                seat_number = seat + 1

            add assignment to assignment_list

            index += 1
```

---

### 3. Build Unified Assignment List

All generated assignments are stored in a single structure:

```
assignment_list = [
    {
        student_id,
        student_name,
        course_id,
        course_code,
        section,
        lab,
        session,
        date,
        time,
        seat_number
    },
    ...
]
```

This list is the main data source for all outputs.

---

### 4. Generate Lab Responsibility Report

```
for each session in sessions_list:
    output:
        lab
        session
        date
        time
        course_code
        course_id
        capacity
```

---

### 5. Generate Invigilator Report (Student Seating)

```
for each assignment in assignment_list:
    output:
        session
        section
        course_id
        course_code
        student_name
        student_id
        seat_number
        lab
```

---

### 6. Generate Final Student Schedule

```
for each assignment in assignment_list:
    output:
        student_name
        student_id
        exam_date
        exam_time
        section
        course_name
        course_id
        course_code
        department
        faculty
```

---

###  Notes

 All labs are assumed to be pre-filtered and valid
 No scheduling conflicts are handled in this phase
 Randomization ensures fair student distribution
 Each student is assigned to exactly one seat

---

###  Summary Flow

```
Input Data
   ↓
Generate Sessions (Macro)
   ↓
Assign Students (Micro)
   ↓
Build Assignment List
   ↓
Generate Reports (3 Outputs)
```
