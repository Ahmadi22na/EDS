#  Micro Assigner + Reports (Pseudo-code)

##  Overview

This module:

1. Assigns students to sessions and seats
2. Generates all required reports

---

#  INPUT

```plaintext
course_students: {
  course_id → [students...]
}

sessions: [
  {
    session_id,
    course_id,
    lab_id,
    date,
    time,
    capacity
  }
]
```

---

#  OUTPUT

```plaintext
assignments
lab_report
proctor_report
final_schedule
```

---

#  PART 1: MICRO ASSIGNER

## Goal:

Assign each student to:

* session
* lab
* seat_number

---

## Pseudo-code:

```plaintext
function assign_students(course_students, sessions):

    assignments = []

    # loop over each session
    for session in sessions:

        course_id = session.course_id
        capacity = session.capacity

        # get students of this course
        students_list = course_students[course_id]

        # take only needed number of students
        selected_students = take first (capacity) students from students_list

        # OPTIONAL: randomize
        shuffle(selected_students)

        seat_number = 1

        for student in selected_students:

            assignment = {
                student_id: student.id,
                student_name: student.name,
                course_id: course_id,
                session_id: session.session_id,
                lab_id: session.lab_id,
                seat_number: seat_number,
                section: student.section
            }

            assignments.append(assignment)

            seat_number += 1

        # remove assigned students from list
        remove selected_students from students_list

    return assignments
```

---

#  VALIDATION

```plaintext
function validate(assignments):

    ensure no duplicate student_id in same time
    ensure seat_number ≤ session.capacity
```

---

#  PART 2: REPORTS

---

##  1. LAB REPORT

### Goal:

Summary per session

```plaintext
function generate_lab_report(sessions, assignments):

    lab_report = []

    for session in sessions:

        count = number of assignments where session_id == session.session_id

        record = {
            lab_id: session.lab_id,
            session_id: session.session_id,
            date: session.date,
            time: session.time,
            course_id: session.course_id,
            devices_used: count
        }

        lab_report.append(record)

    return lab_report
```

---

##  2. PROCTOR REPORT

### Goal:

Detailed student seating

```plaintext
function generate_proctor_report(assignments):

    report = []

    for a in assignments:

        record = {
            session_id: a.session_id,
            section: a.section,
            course_id: a.course_id,
            student_name: a.student_name,
            student_id: a.student_id,
            seat_number: a.seat_number,
            lab_id: a.lab_id
        }

        report.append(record)

    return report
```

---

##  3. FINAL STUDENT SCHEDULE

### Goal:

Each student exam details

```plaintext
function generate_final_schedule(assignments, sessions, courses):

    final_schedule = []

    for a in assignments:

        session = find session where session_id == a.session_id
        course = find course where course_id == a.course_id

        record = {
            student_name: a.student_name,
            course_name: course.name,
            course_id: course.id,
            date: session.date,
            time: session.time,
            lab_id: session.lab_id
        }

        final_schedule.append(record)

    return final_schedule
```

---

#  FULL FLOW

```plaintext
assignments = assign_students(course_students, sessions)

validate(assignments)

lab_report = generate_lab_report(sessions, assignments)

proctor_report = generate_proctor_report(assignments)

final_schedule = generate_final_schedule(assignments, sessions, courses)
```

---

#  NOTES

* One session = one course only
* seat_number starts from 1
* capacity must not be exceeded
* randomization optional (but recommended)
* this is scalable for thousands of students
