# 📐 ARCHITECTURE & RELATIONSHIP DIAGRAMS

## BEFORE: Broken Architecture ❌

```
                    ┌─────────────────────────────────────┐
                    │  DUPLICATE DEFINITION CONFLICT      │
                    └─────────────────────────────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
            ┌───────▼─────────┐          ┌─────────▼────────┐
            │  session.py     │          │ time_slot.py     │
            │    Session      │          │    Session       │
            │  ─────────────  │          │  ────────────    │
            │ • session_id    │          │ • session_id     │
            │ • course_id     │          │ • session_number │ ← NEW!
            │ • lab_id        │          │ • course_id      │
            │ • start_time    │          │ • lab_id         │
            │ • end_time      │          │ • timeslot_id    │ ← NEW!
            │ • back_populates│          │ • backref="time" │
            └─────────────────┘          └──────────────────┘
                    │                               │
                    │      Both map to table:      │
                    └──────────► "sessions" ◄──────┘
                                    │
                            ❌ CONFLICT! 
                    SQLAlchemy can't merge these
                            │
                    ┌───────▼────────┐
                    │  Corrupted     │
                    │  Metadata      │
                    │      ❌        │
                    └────────────────┘
                            │
                    db.create_all() fails
                            │
            KeyError: 'ContainerConfig'
```

---

## AFTER: Fixed Architecture ✅

```
                    ┌─────────────────────────────────────┐
                    │  SINGLE SOURCE OF TRUTH             │
                    └─────────────────────────────────────┘
                                    │
                        ┌───────────▼──────────────┐
                        │   session.py             │
                        │     Session              │
                        │  ─────────────────────   │
                        │  • session_id (PK)       │
                        │  • session_number        │
                        │  • course_id (FK)        │
                        │  • lab_id (FK)           │
                        │  • timeslot_id (FK)      │
                        │  • start_time            │
                        │  • end_time              │
                        │  • back_populates all    │
                        └──────────┬───────────────┘
                                   │
            ┌──────────────────────┼──────────────────────┐
            │                      │                      │
     ┌──────▼──────┐        ┌──────▼──────┐       ┌──────▼──────┐
     │   Course    │        │    Lab      │       │  TimeSlot   │
     │  ·courses·  │        │  ·labs·     │       │ ·time_slot· │
     │ back_pops ──┼────────┤back_pops ───┼───────┤back_pops───┘
     └─────────────┘        └─────────────┘       └─────────────┘
            │                      │
            │                      │
     ┌──────▼──────┐        ┌──────▼──────┐
     │  Section    │        │   Device    │
     │·sections·   │        │ ·devices·   │
     └─────────────┘        └─────────────┘
            │                      │
            │                      │
     ┌──────▼──────┐        ┌──────▼──────┐
     │   Student   │        │StudentSession
     │·students·   │        │·student_sess·
     └─────────────┘        └─────────────┘
```

---

## Entity Relationship Diagram

### Before (Broken with Duplicates) ❌

```
┌─────────────────┐         ┌─────────────────┐
│ COURSES         │         │ TIME_SLOTS      │
├─────────────────┤         ├─────────────────┤
│ course_id   (PK)│◄────┐  │ timeslot_id (PK)│
│ course_name     │     │   │ exam_date       │
│ exam_duration   │     │   │ start_time      │
└─────────────────┘     │   │ end_time        │
       ▲                │   │ is_available    │
       │ 1:M conflict   │   └─────────────────┘
       │ (2 versions!)  │         ▲ 1:M
       │                │         │
       │                │    ┌────┴──────────────────┐
       │        ┌────────────►│ SESSIONS (duplicated) │
       │        │        │    │ ├─ session.py ver   │
       │        │        │    │ ├─ time_slot.py ver │ ❌
       │        │        │    │ └─ Both to same table│
       │        │        │    └─────────────────────┘
       │        │        │         ▲ 1:M
       │        │        │         │
       │        │        └─────────┼──── (conflicting!)
       │        │                  │
       │        │           ┌──────┴───────────┐
       │        │           │ STUDENT_SESSIONS │
       │        │  ┌────────┤                  │
       │        │  │        │ student_id (FK) │
       │        │  │        │ session_id (FK) │
       │        │  │        │ device_id (FK)  │
       │        │  │        └──────────────────┘
       │        │  │              ▲
       │        │  │              │
       │        │  │         ┌────┴──────┐
       │        │  │         │ DEVICES    │
       │        │  │         ├────────────┤
       │        │  │         │ device_id  │
       │        │  │         │ lab_id(FK) │
       │        │  │         └────────────┘
       │        │  │              ▲
       │        │  │              │
       │        │  │         ┌────┴───────┐
       │        │  │         │ LABS       │
       │        │  │         ├────────────┤
       │        │  └────────►│ lab_id(PK) │
       │        │            │ lab_name   │
       │        │            │ capacity   │
       │        │            └────────────┘
       │        │                 ▲
       │        │                 │ 1:M
       │        └─────────────────┤
       │                          │
       │                     (conflict!)
       │
       │  ┌──────────────┐
       └─►│ SECTIONS     │
          ├──────────────┤
          │ section_id   │
          │ course_id(FK)│◄─ 1:M
          └──────────────┘
                 ▲
                 │ 1:M
                 │
          ┌──────┴────────┐
          │ STUDENTS       │
          ├────────────────┤
          │ student_id(PK) │
          │ section_id(FK) │
          └────────────────┘
```

### After (Fixed with Single Definition) ✅

```
┌─────────────────────┐              ┌─────────────────────┐
│ COURSES             │              │ TIME_SLOTS          │
├─────────────────────┤              ├─────────────────────┤
│ course_id       (PK)│◄─────┐       │ timeslot_id     (PK)│
│ course_name         │      │1:M    │ exam_date           │
│ exam_duration       │      │       │ start_time          │
│ requires_random_... │      │       │ end_time            │
└─────────────────────┘      │       │ is_available        │
       ▲                      │       └─────────────────────┘
       │ 1:M                  │               ▲
       │                      │               │ 1:M
       │                      │               │
       │              ┌───────┴───────────────┴───────────┐
       │              │ SESSIONS (single definition ✓)    │
       │              ├─────────────────────────────────  │
       │              │ session_id          (PK)          │
       │              │ session_number                    │
       │              │ course_id           (FK) ──┐      │
       │              │ lab_id              (FK) ──┼──┐   │
       │              │ timeslot_id         (FK) ──┘  │   │
       │              │ start_time                    │   │
       │              │ end_time                      │   │
       └──────────────┤ back_populates all ✓         │   │
                      └───────┬───────────────────────┼───┘
                              │                       │
                              │ 1:M                   │ 1:M
                              │                       │
                       ┌──────┴──────────┐    ┌───────┴─────────┐
                       │ STUDENT_SESSIONS│    │ LABS            │
                       ├──────────────────┤    ├────────────────┤
                       │ id          (PK) │    │ lab_id      (PK)│
                       │ student_id  (FK) │    │ lab_name        │
                       │ session_id  (FK) │◄──┤ capacity        │
                       │ device_id   (FK) │    │                 │
                       └──────────┬───────┘    └────────┬────────┘
                                  │                     │
                                  │ 1:M                 │ 1:M
                                  │                     │
                                  │             ┌───────┴─────────┐
                                  │             │ DEVICES         │
                                  │             ├─────────────────┤
                                  │             │ device_id   (PK)│
                                  │             │ device_number   │
                                  │             │ lab_id      (FK)│
                                  │             └────────┬────────┘
                                  │                      │
                                  └──────────────────────┘

┌──────────────────────────┐
│ SECTIONS                 │
├──────────────────────────┤
│ section_id           (PK)│
│ section_number           │
│ course_id            (FK)│◄───── (from COURSES 1:M)
│ students             (1:M)
├──────────────────────────┤
│ back_populates: course   │
│ back_populates: students │
└──────────────────────────┘
       ▲
       │ 1:M
       │
┌──────┴────────────────┐
│ STUDENTS              │
├───────────────────────┤
│ student_id        (PK)│
│ student_name          │
│ section_id        (FK)│
│ student_sessions (1:M)│
├───────────────────────┤
│ back_populates: section
└───────────────────────┘
```

---

## Relationship Summary Table

### Complete Relationships (Fixed)

| From Model | To Model | Relationship Type | Column Name | back_populates | Cascade |
|------------|----------|-------------------|-------------|----------------|---------|
| Course | Session | 1:M | sessions | sessions | all, delete-orphan |
| Course | Section | 1:M | sections | course | all, delete-orphan |
| Section | Student | 1:M | students | section | all, delete-orphan |
| Section | Course | M:1 | course | sections | None |
| Lab | Session | 1:M | sessions | lab | all, delete-orphan |
| Lab | Device | 1:M | devices | lab | all, delete-orphan |
| Device | Lab | M:1 | lab | devices | None |
| Device | StudentSession | 1:M | student_sessions | device | None |
| TimeSlot | Session | 1:M | sessions | time_slot | all, delete-orphan |
| Session | TimeSlot | M:1 | time_slot | sessions | None |
| Session | Course | M:1 | course | sessions | None |
| Session | Lab | M:1 | lab | sessions | None |
| Session | StudentSession | 1:M | student_sessions | session | all, delete-orphan |
| Student | StudentSession | 1:M | student_sessions | student | all, delete-orphan |
| StudentSession | Student | M:1 | student | student_sessions | None |
| StudentSession | Session | M:1 | session | student_sessions | None |
| StudentSession | Device | M:1 | device | student_sessions | None |

---

## Data Flow Diagram

```
┌────────────────────────────────────────────────────────────┐
│ DOCKER STARTUP (docker-compose up --build)                 │
└────────────────────────────────────────────────────────────┘
                            ▼
    ┌───────────────────────────────────────────┐
    │ Build web service from Dockerfile         │
    │ • Install Python dependencies             │
    │ • Copy Flask app                          │
    │ • Set WORKDIR=/app                        │
    └───────────────┬──────────────────────────┘
                    ▼
    ┌───────────────────────────────────────────┐
    │ Start PostgreSQL service                  │
    │ • Run postgres:15-alpine container        │
    │ • Wait for port 5432 to open              │
    │ • Run healthcheck: pg_isready             │
    └───────────────┬──────────────────────────┘
                    ▼
    ┌───────────────────────────────────────────┐
    │ Healthcheck passes? Yes ✓                 │
    │ db service marked as "healthy"            │
    └───────────────┬──────────────────────────┘
                    ▼
    ┌───────────────────────────────────────────┐
    │ Start web service (depends_on: healthy)   │
    │ • Run Flask app (CMD: flask run)          │
    │ • Load .env variables                     │
    │ • database.py creates SQLAlchemy()        │
    └───────────────┬──────────────────────────┘
                    ▼
    ┌───────────────────────────────────────────┐
    │ app.py executes:                          │
    │ 1. Import models (now no conflicts!)      │
    │ 2. db.init_app(app)                       │
    │ 3. db.create_all() in app context         │
    └───────────────┬──────────────────────────┘
                    ▼
    ┌───────────────────────────────────────────┐
    │ Create tables (no metadata conflicts!)    │
    │ ✓ courses, sections, labs, devices       │
    │ ✓ sessions (single definition), time_slots
    │ ✓ students, student_sessions             │
    └───────────────┬──────────────────────────┘
                    ▼
    ┌───────────────────────────────────────────┐
    │ Test database connection                  │
    │ SELECT 1  /* succeeds if DB is ready */  │
    └───────────────┬──────────────────────────┘
                    ▼
         ✓ SUCCESS! API Running
         Listen on 0.0.0.0:5000
    ┌───────────────────────────────────────────┐
    │ Ready to accept requests                  │
    │ /  → "System Online: EDS Backend..."      │
    └───────────────────────────────────────────┘
```

---

## Connection String Evolution

### ❌ Before (seed_data.py - Broken)
```python
# Hardcoded, points to non-existent localhost in Docker
DATABASE_URL = "postgresql://user:password@localhost/db_name"
                                      ^^^^^^^^^ ← Doesn't exist in Docker!
```

### ✅ After (seed_data.py - Fixed)
```python
# Environment-based, uses Docker service name
DATABASE_URL = os.environ.get(
    "DATABASE_URL", 
    "postgresql://user:password@db:5432/eds_db"
                               ^^ ← Docker service name!
)

# From .env:
DATABASE_URL=postgresql://admin:supersecret@db:5432/scheduler_db
                                            ^^ ← Correct service name
```

---

## Import Resolution (Before vs After)

### ❌ Before (Broken - Ambiguous)
```python
# backend/models/__init__.py
from .session import Session              # Import 1: session.py version
from .time_slot import Session, TimeSlot  # Import 2: time_slot.py version OVERWRITES!

# Result: Which Session is used?
# → Depends on which file is loaded first
# → Can cause inconsistent behavior
# → SQLAlchemy gets confused about metadata
```

### ✅ After (Fixed - Clear)
```python
# backend/models/__init__.py
from .session import Session           # ONE definition from session.py
from .time_slot import TimeSlot        # TimeSlot separate
from .course import Course, Section
from .lab import Lab, Device
from .student import Student, StudentSession

# Result: Single source of truth
# ✓ All relationships consistent
# ✓ No metadata conflicts
# ✓ Clear dependency graph
```

---

## Docker Network Diagram

```
┌──────────────────────────────────────────────────────────┐
│                   HOST MACHINE                           │
│                                                          │
│  Port 5000 (HTTP)         Port 5432 (PostgreSQL)       │
│      ▼                              ▼                    │
│      ├─ Forwarded to ─────► eds-web-1:5000             │
│      │                                                  │
│      │                      ├─ Forwarded to ──► eds-db-1:5432
│      │                      │                            │
│      └──────────┬───────────┘                            │
│                 │                                        │
│     ┌───────────▼──────────────────────────────────┐   │
│     │      Docker Network: eds_network            │   │
│     │              (bridge)                        │   │
│     │                                              │   │
│     │  ┌──────────────────┐  ┌────────────────┐  │   │
│     │  │   web service    │  │  db service    │  │   │
│     │  │  ────────────    │  │  ──────────    │  │   │
│     │  │ • Flask 0.0.0:   │  │ • PostgreSQL   │  │   │
│     │  │   5000           │  │   0.0.0:5432   │  │   │
│     │  │ • Container name:│  │ • Container    │  │   │
│     │  │   eds-web-1      │  │   name:        │  │   │
│     │  │ •URL: http://    │  │   eds-db-1     │  │   │
│     │  │   db:5432 ◄──────┼─►           │  │   │
│     │  │                  │  │ DATABASE_URL: │  │   │
│     │  │ Loads:           │  │   postgres:// │  │   │
│     │  │ • .env           │  │   admin:...@  │  │   │
│     │  │ • Connects to db │  │   db:5432     │  │   │
│     │  └──────────────────┘  │   scheduler_db│  │   │
│     │                        │    │  │   │
│     │                        └────────────────┘  │   │
│     │                                            │   │
│     │  service_B can reach service_A as:        │   │
│     │  "db:5432" (internal DNS)                 │   │
│     │  "localhost" only works within container  │   │
│     └────────────────────────────────────────────┘   │
│                                                       │
└──────────────────────────────────────────────────────┘
```

---

**Documentation Generated:** April 11, 2026  
**All Diagrams Updated:** ✅ Reflect fixed architecture