# DATASTRAW Smart Roster Manager

Browser based monthly roster management for multiple brands, processes, pods and employee availability. The application includes a FastAPI/PyMongo data API, a CP-SAT monthly scheduler, independent roster validation, revision-based partial regeneration, backup recommendations, approval and publishing controls, and a React operations dashboard.

## Run locally

### 1. Start the API

```bash
cd backend
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt
cp .env.example .env
# Set MONGO_URI to a reachable MongoDB deployment.
.venv/bin/uvicorn app.main:app --reload
```

The API is served at `http://localhost:8000/api`; interactive docs are at `http://localhost:8000/docs`.

### 2. Load the fictional sample operation

```bash
cd backend
.venv/bin/python -m scripts.seed_database
```

The seed is deterministic and idempotent by business identifier. It adds 31 fictional employees, 10 brands, 4 pods and 5 processes, plus allocations, working calendars, leave, comp-off and a public holiday. BR001 has one resource with approved leave on an operating day to demonstrate a real coverage shortage.

### 3. Start the web dashboard

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open `http://localhost:5173`. Set `VITE_API_URL` in `frontend/.env.local` if the API runs elsewhere. Configure backend `CORS_ORIGINS` as a JSON array with the exact frontend origin.

## Operational workflow

1. Configure employees, brands, processes, pods and resource allocations.
2. Set effective brand-process working rules and employee availability.
3. Generate a month from **Monthly roster**. A feasible result is saved as a draft and independently validated; an infeasible result saves staffing gaps and solver diagnostics.
4. Review coverage and conflicts. Recommendations show individual eligibility and a transparent score. Resolution calls CP-SAT to propose a revision.
5. Review the proposed before/after assignment changes. Unaffected assignments remain frozen during partial regeneration.
6. Apply manual changes with a reason; the server revalidates each edit and rejects stale edits using the entry update timestamp.
7. Request manager approval, approve with a manager ID, then publish. Final validation runs again immediately before publication.
8. Unapproved Draft or Validated rosters can be deleted from Monthly roster; their entries and conflicts are removed with them. Published, archived, pending-approval, and parent rosters with child revisions cannot be deleted.

The browser displays coverage returned by the backend; scheduling and validation decisions remain server side.

## Scheduling model

The solver creates Boolean `x[employee, brand, process, date]` assignment variables and `w[employee, date]` work-status variables. Maximum coverage, active approved allocations, blocking availability, employee-wide daily workload capacity across brands, per-allocation capacity, weekly off policies, operating calendars, and optional same-day shift compatibility are hard constraints. Minimum coverage is optimized first; any unfilled positions are saved as critical coverage conflicts so the best valid partial roster can still be reviewed. Shift windows are half-open intervals configured on working rules; overlapping assignments for the same employee are prohibited. Overnight shifts are intentionally unsupported.

After minimizing coverage gaps, soft costs prefer configured off days, reduce six-day consecutive runs, and balance monthly workload. Solver output is independently checked by separate coverage, availability/eligibility, workload and operating-rule validators before the roster can move forward. A partial roster remains a draft until critical coverage conflicts are resolved. If no assignment can satisfy the remaining hard constraints, the solver reports the limiting shortages or constraint interaction.

## Tests

```bash
cd backend
PYTHONPATH=. .venv/bin/pytest -q
```

Tests use mongomock and deterministic scenarios for single and multi-resource coverage, shared process assignments, approved leave, cross-brand capacity, infeasibility, weekly-off limits, manual changes, partial regeneration, recommendations and publishing guards.

Build the frontend with `cd frontend && npm run build`.

## Deployment

The repository includes [Render Blueprint configuration](render.yaml) for the FastAPI API and [Vercel static-site configuration](frontend/vercel.json) for the Vite frontend.

1. Push the repository to a Git provider connected to Render and Vercel.
2. Create the Render service from `render.yaml`. Set `MONGO_URI` to the Atlas connection string and allow the service's network access in Atlas.
3. Deploy the `frontend` directory as the Vercel project root. Set `VITE_API_URL` to the deployed API URL followed by `/api` and redeploy, since Vite embeds it at build time.
4. Set Render `CORS_ORIGINS` to a JSON array containing the exact deployed Vercel origin, for example `["https://your-roster.vercel.app"]`.
5. Verify `/api/health`, `/docs`, sample seeding, and the browser workflow before sharing the public URL.

No production credentials are stored in this repository. Deployment needs a connected Git provider, MongoDB Atlas URI, and Render/Vercel project access.

The deployment files follow the [Render Blueprint format](https://render.com/docs/blueprint-spec) and [Vercel project configuration](https://vercel.com/docs/project-configuration/vercel-json).

This build does not include user authentication or role-based access. Keep public demos on fictional seed data; access control must be added before using real employee records.

## Scope and assumptions

- Weekly-off constraints use ISO calendar weeks. Full weeks enforce the configured off-day and working-day limits; partial month-edge weeks allow up to the segment length or configured weekly working-day limit, since required off-days can fall outside the roster month.
- Pending planned leave is shown in the roster but does not block an assignment. Approved leave, comp-off, unavailable records and explicit weekly offs block scheduling.
- The CP-SAT solver never relaxes eligibility, availability, capacity or weekly-off rules to improve coverage. It can leave minimum coverage partially unfilled and reports each gap as a conflict.
- Shift IDs and same-day start/end times are optional working-rule fields, with optional allowed shift IDs on allocations. Overnight shifts and overlap across adjacent dates are not modeled. An employee has one daily work-status variable, and cross-brand daily capacity is enforced.
- Recommendations rank individually eligible people; the full proposed schedule is verified together by CP-SAT before it is presented as a feasible revision.
