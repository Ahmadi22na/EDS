#  Pipeline Module (Data Preparation)


##  Usage

```python
from pipeline.service import prepare_data

data = prepare_data()
```

This data can be directly used by:

* Macro Scheduler
* Micro Assigner

--- 


##  Overview

This module is responsible for loading and preparing data from the database for use by the Macro and Micro scheduling algorithms.

It acts as a bridge between the database layer and the algorithm layer.

---

##  Responsibilities

* Load data from the database (read-only)
* Transform raw data into usable structures
* Provide a unified interface for the algorithms

---

##  Structure

```
pipeline/
├── loaders.py        # Database read operations
├── transformers.py   # Data transformation logic
└── main.py           # Entry point (prepare_data)
```

---

##  How It Works

### 1. Load Data

Data is loaded from the database using SQLAlchemy models:

* Students
* Courses
* Labs

### 2. Transform Data

Data is transformed into more useful formats, such as:

* Grouping students by course

### 3. Prepare Output

The main function:

```python
prepare_data()
```

returns:

```python
{
  "students": [...],
  "courses": [...],
  "labs": [...],
  "course_students": {
    "course_id": [students...]
  }
}
```

---
-

##  Notes

* This module uses **read-only** access to the database
* It does NOT modify database schema or data
* It is designed to be simple and extensible
* Additional transformations can be added later as needed

---

##  Future Improvements

* Add indexing (e.g., courses_by_id, labs_by_id)
* Add validation and error handling
* Optimize transformations for large datasets
