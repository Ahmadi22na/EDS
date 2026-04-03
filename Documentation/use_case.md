Use Case Diagram– Exam Scheduling System

![Use Case Diagram](diagrams/use_case_diagram.png)

Use Case Scenarios – Exam Scheduling System
________________________________________
Use Case 1: Upload Excel Files
Actor: Admin
Preconditions: Admin has all required Excel files ready (students, courses, labs)
Trigger: Admin clicks “Upload Files”
Main Flow:
1.	Admin selects the Excel files for students, courses, and labs. 
2.	System validates the files format and basic completeness. 
3.	System confirms successful upload.
Alternative Flow: 
•	If a file is missing or incorrectly formatted → System displays an error → Admin corrects the file → Admin re-uploads the file.
Postcondition: Files are stored in the system and ready for generating the exam schedule. 
________________________________________
Use Case 2: Generate Exam Schedule
Actor: Admin
Preconditions: Excel files have been uploaded successfully.
Trigger: Admin clicks “Generate Schedule”
Main Flow:
1.	System validates data consistency and checks for conflicts (e.g., overlapping exams, lab capacity, time constraints). 
2.	System applies the scheduling algorithm to assign courses to exam sessions and labs. 
3.	System ensures all constraints are respected (no student conflicts, section integrity, lab capacity, minimum breaks). 
4.	System generates the exam schedule. 
5.	Admin views the generated schedule in the system interface.
Alternative Flow: 
•	If a scheduling conflict cannot be resolved → System displays a warning/error → Admin may adjust constraints or regenerate schedule.
Postcondition: Exam schedule is generated and ready for download. 
________________________________________
Use Case 3: View Schedule
Actor: Admin
Preconditions: Exam schedule has been generated.
Trigger: Admin clicks “View Schedule”
Main Flow:
1.	System displays the generated exam schedule on the interface. 
2.	Admin reviews the schedule for correctness.
Alternative Flow: 
•	If schedule is incomplete or incorrect → Admin returns to “Generate Exam Schedule” to regenerate.
Postcondition: Admin has reviewed the schedule. 
________________________________________
Use Case 4: Download Lab Schedule
Actor: Admin
Preconditions: Exam schedule has been generated.
Trigger: Admin clicks “Download Lab Schedule”
Main Flow:
1.	System prepares a file containing exam assignments for each lab with timings. 
2.	Admin downloads the Lab Schedule file (Excel).
Alternative Flow: 
•	If the file cannot be generated → System displays an error → Admin retries download.
Postcondition: Lab Schedule file is downloaded and ready for distribution to lab supervisors. 
________________________________________
Use Case 5: Download Student Schedule
Actor: Admin
Preconditions: Exam schedule has been generated.
Trigger: Admin clicks “Download Student Schedule”
Main Flow:
1.	System prepares a file containing each student’s exam times and assigned labs. 
2.	Admin downloads the Student Schedule file (Excel).
Alternative Flow: 
•	If the file cannot be generated → System displays an error → Admin retries download.
Postcondition: Student Schedule file is downloaded and ready to share with students. 





