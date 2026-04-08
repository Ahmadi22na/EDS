### Requirements Specification Document

#### Functional Requirements

| Code | Requirement Name | Description | Validation Method |
| :--- | :--- | :--- | :--- |
| **FR-Fetch-01** | Retrieve Student Records | Fetch student information (Name, University ID, Section Number) from the generated files from the Oracle database. | **(T)** Query the generated files with a known student ID and verify the returned Name, ID, and Section match the expected record. |
| **FR-Fetch-02** | Retrieve Lab Capacities | Fetch maximum seat capacities and availability status for labs form Qobool & Tasjeel and IT Faculty. | **(T)** Request lab data for target faculties and verify the returned max capacities and availability status exactly match the source database records. |
| **FR-Fetch-03** | Fetch Course Requirements | Identify specific courses and sections requiring computerized exams for the current semester. | **(T)** Fetch current semester data and verify the system correctly filters and flags only the courses specifically designated for computerized exams. |
| **FR-Algo-01** | Conflict Prevention | Ensure no single student is scheduled for overlapping computerized exams. | **(T)** Feed the system dummy data where a student is registered for two overlapping computerized exams and verify the algorithm assigns them to non-overlapping time slots. |
| **FR-Algo-02** | Capacity Enforcement | Assign students to exam sessions without exceeding the physical seat limits of the assigned lab. | **(T)** Input a course section with 50 students into a lab with a 40-seat capacity and verify the algorithm splits the section or safely handles the overflow without exceeding the 40 seats. |
| **FR-Algo-03** | Section Integrity | Group students from the same course section into the same exam time slot whenever lab capacity permits. | **(T)** Input a course section of 30 students and an empty lab with 50 seats; verify the algorithm successfully schedules all 30 students in the same time slot and lab. |
| **FR-Algo-04** | Session Integrity | Each lab must host only one course at a time, preventing mixed-course sessions. | **(T)** Input two different active courses and verify that the algorithm never assigns them to the exact same lab during the exact same time block. |
| **FR-Algo-05** | Minimum Students Number for a Lab | The system must require a minimum of 15 enrolled students to open a new lab session. | **(T)** Input a course section with 14 enrolled students and verify the system flags the session for administrative review instead of automatically opening a new lab session. |
| **FR-Algo-06** | Minimum Time between Sessions | The schedule must enforce a mandatory 10-minute break before and after every exam session in each lab. | **(T)** Inspect a generated daily schedule for a specific lab and verify there is strictly a 10-minute gap between the end time of every session and the start time of the next. |
| **FR-Algo-07** | Random Seating | The system must provide a way to select courses and force them to have random seating for students, not based on the student ID order. | **(T)** Toggle the random seating flag for a specific course, generate the schedule, and verify that the assigned student seating list is randomized and not in sequential order by University ID. |
| **FR-Algo-08** | Manual Availability Adjustment | The system must allow the user to block or allow specific times manually even after being parsed automatically from Khawarizmi. | **(T)** Manually block a specific lab time slot via the interface, run the distribution algorithm, and verify that absolutely no exams are scheduled in that blocked slot. |
| **FR-Algo-09** | Schedule on Correct days | The system must only schedule exams in the correct time interval and avoids Holidays and Weekends. | **(T)** Configure the system calendar with known weekend days and specific holidays, run the scheduling algorithm, and verify the output schedule contains zero exam sessions on those excluded dates. |
| **FR-Algo-10** | Schedule on Correct time | The system must only schedule exams in the allowed times for exams and avoid outside working hours. | **(T)** Set the permitted daily working hours (e.g., 8:00 AM to 4:00 PM), run the algorithm, and verify no exam sessions start before the opening time or extend past the closing time. |
| **FR-Out-01** | Schedule Generation | Compile the assigned sessions into the required file formats. | **(D)** Trigger the schedule generation process and visually verify the output compiles and opens correctly in the required target file formats (e.g., PDF, Excel). |
| **FR-Out-02** | Conflict Flagging | Generate an error report for manual admin review if the algorithm encounters an unresolvable scheduling conflict. | **(T)** Force an unresolvable conflict (e.g., inputting more total enrolled students than total available lab hours for the week) and verify the system successfully generates an accurate error report detailing the specific bottleneck instead of crashing. |
| **FR-Out-03** | Manual Adjustment | The system must provide a way to adjust few/selected students to change their schedules manually when needed without the need for a new schedule. | **(D)** Manually change a single student's assigned slot via the UI and verify the change saves successfully without triggering a recalculation of the entire semester's schedule. |

---

#### Non-Functional Requirements

| Code | Requirement Name | Minimal Description | Validation Method |
| :--- | :--- | :--- | :--- |
| **NFR-Perf-01** | Algorithm Execution Speed | The distribution algorithm must complete scheduling for a full semester's worth of exams within a reasonable timeframe (e.g., under 5 minutes). | **(A)** Run the algorithm with a full dataset of students and measure execution time. |
| **NFR-Sec-01** | Data Privacy | Student PII fetched from the registration system must be encrypted in transit and restricted from unauthorized users. | **(I)** Code review of the database connection and encryption protocols. |
| **NFR-Comp-01** | Cross-Platform Compatibility | The final schedule output must be exportable in standard formats (e.g., PDF, XLSX) for accessibility across other operating systems. | **(D)** Export the final schedule and open it successfully on different operating systems. |
| **NFR-Use-01** | Arabic Output Localization | Generated exam schedules and error reports must fully support Arabic text formatting (RTL) for administrative use. | **(D)** Generate a schedule and visually confirm correct RTL rendering. |
| **NFR-Use-02** | Workflow Efficiency | The system must allow an administrator to generate a complete exam schedule in no more than 5 clicks from the main dashboard. | **(D)** Count the user actions required to move from data fetching to schedule generation. |
| **NFR-Use-03** | System Learnability | The user interface must be intuitive enough that a new user can successfully navigate the system and generate a schedule with less than 30 minutes of training. | **(T)** Conduct User Acceptance Testing (UAT) with a target user, timing their ability to complete the core task after a brief tutorial. |

---

#### Validation Methods Key

* **T (Test):** Executing the system with specific inputs to verify the expected output.
* **D (Demonstration):** Observing the system in action to confirm it behaves as intended from a user perspective.
* **I (Inspection):** A visual check or formal review of the code, documentation, or system architecture.
* **A (Analysis):** Evaluating the system using calculations, models, or data metrics.