# Smart Exam Distribution System (EDS)

## Overview
This project is a Smart Exam Distribution System designed specifically for the E-Learning Center at Yarmouk University. Currently, distributing electronic exams across computer labs is a manual, time-consuming process that is prone to scheduling conflicts and inefficient resource allocation. 

EDS automates the scheduling process by dynamically distributing exams based on strict constraints, including:
* Number of enrolled students
* Available computer labs
* Lab seating capacity
* Exam duration

The system generates an optimized schedule that ensures zero conflicts between exams or lab reservations. The main goal is to improve administrative efficiency, eliminate human error, and provide an intuitive management platform for the E-Learning Center staff.

## Key Features
* **Automated Scheduling Algorithm:** Intelligently assigns exams to appropriate labs without overlap.
* **Capacity Management:** Automatically balances student volume against physical lab constraints.
* **Conflict Prevention:** Ensures no double-booking of rooms or conflicting time slots.
* **Centralized Management:** An easy-to-use platform replacing manual paperwork and spreadsheets.

## Tech Stack
#TODO

## Getting Started
### Prerequisites
* Set up .env file with your database credentials (see CONTRIBUTING.md for details)

### Installation
1. Clone the repo
```bash
git clone https://github.com/Sobhi-0/EDS.git
cd EDS
docker-compose up --build
```

## Documentation
Detailed documentation for this project is maintained in the Documentation/ directory.