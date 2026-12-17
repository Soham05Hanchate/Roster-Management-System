# DATASTRAW Roster API

FastAPI API for employee, brand, process, pod, allocation, working-rule, availability, holiday, roster, roster-entry and conflict data. It includes CP-SAT monthly scheduling, independent validation, revision-based conflict proposals, manager approval and publishing. The React client lives in `../frontend`.

## Run locally

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set MONGO_URI to your MongoDB Atlas connection string when needed.
uvicorn app.main:app --reload
```

Interactive API documentation: `http://localhost:8000/docs`. The API base path is `/api`; liveness check is `/api/health`.

Create a pod with no lead first, create an employee referencing that pod, then update the pod with the employee's ID as `pod_lead_employee_id`. This two-step setup handles the pod/lead relationship without weakening reference checks.

## Seed sample records

```bash
cd backend
python -m scripts.seed_database
```

The seed is deterministic and idempotent by business identifier. It creates 30 employees, 10 brands, 4 pods, 5 processes, 8 single-resource brands, 2 multi-resource brands, cross-brand allocations, per-brand/process calendars, approved leave, pending leave, comp-off and a public holiday. BR001's only resource has approved leave on a day its processes operate, giving the seed a concrete insufficient-staffing case. Fictional employees use `.example` email addresses. Set `MONGO_URI` and `MONGO_DATABASE` before seeding.

## Data architecture

- `app/models` defines persisted domain records.
- `app/schemas` contains the API data contract exports.
- `app/repositories` owns all MongoDB reads and writes.
- `app/services/data_management.py` checks referenced entity IDs on writes.
- `app/api/routes` exposes the CRUD resources; routes call repositories/services through dependencies.
- `app/database/indexes.py` creates unique business-key indexes and query indexes.

The shared `BaseRepository` keeps identical CRUD mechanics consistent. The shared CRUD router and data-management service supply uniform HTTP behavior and enforce entity references. The roster input, demand, solver, generator and manager modules are separated as specified. Conflict and recommendation services coordinate proposed revisions without publishing them directly.

## Tests

From `backend/`, run `PYTHONPATH=. .venv/bin/pytest -q`. Tests use an in-memory MongoDB mock and do not require a live database. The CP-SAT test scenarios exercise feasible and infeasible demand, holidays, approved leave, shared coverage, workload and weekly-off behavior.
