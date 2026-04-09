The Class Diagram of the Smart Exam Distribution System represents the structural design of the system and illustrates the main entities involved in computerized exam scheduling at the E-Learning Center.

The diagram includes the Course class, which represents academic courses and contains attributes such as course code, course name, and exam duration. Each course may contain multiple sections.

The Section class represents course sections and includes attributes such as section ID and course code. Each section contains multiple students enrolled in that section.

The Student class represents individual students and includes attributes such as student ID, student name, and section information. Students are distributed into sessions during the scheduling process.

The Lab class represents computer laboratories used for conducting exams. Each laboratory includes a unique lab ID, fixed capacity representing the number of available devices, and a list of available time slots.

The TimeSlot class represents the available scheduling periods for exam sessions. Each time slot contains information such as day, start time, and end time.

The Session class represents exam sessions created for courses when the number of students exceeds laboratory capacity. Each session is assigned to a specific laboratory and scheduled within an available time slot.

The Device class represents individual computers inside laboratories. Each device is assigned to one student during an exam session.

The relationships between these classes reflect the real workflow of exam distribution. Courses contain sections, sections contain students, laboratories provide available time slots, sessions are created based on capacity limitations, and devices are assigned to students within each session.

Overall, the class diagram provides a clear structural foundation for implementing the automated scheduling and student distribution system.

![Class Diagram](diagrams/class_diagram.png) 
