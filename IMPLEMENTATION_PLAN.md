# SMART ROSTER MANAGEMENT SYSTEM
## Final Implementation Plan

**Timeline:** 4 Days  
**Development Approach:** Incremental implementation using Codex  
**Architecture:** React + FastAPI + MongoDB + OR-Tools CP-SAT

---

# 1. Development Strategy

Implement the project in the following order:

1. Backend foundation and data management.
2. Scheduling engine.
3. Validation, conflict resolution and recommendations.
4. Frontend integration.
5. Testing and deployment.

The backend must be functional before building complex frontend features.

The scheduler must be independently testable without the frontend or database.

---

# DAY 1 — Backend Foundation and Database

## Objective

Implement the complete backend data layer and configurable CRUD APIs.

## Tasks

### 1. Repository Setup

- Create the final backend folder structure from the project specification.
- Configure FastAPI.
- Configure MongoDB Atlas.
- Configure Pydantic.
- Set up environment variables.
- Configure logging and exception handling.

### 2. Implement Data Models

Implement:

- Employee
- Brand
- Process
- Pod
- Resource Allocation
- Brand Process Rule
- Employee Availability
- Public Holiday
- Roster
- Roster Entry
- Conflict

### 3. Implement Repositories

Create repository classes or modules for all database entities.

All database queries and writes must go through repositories.

### 4. Implement CRUD APIs

Build endpoints for:

- Employees
- Brands
- Processes
- Pods
- Allocations
- Working Rules
- Availability
- Holidays

### 5. Sample Dataset

Seed:

- 30 employees.
- 10 brands.
- 4 pods.
- 5 processes.
- 8 single-resource brands.
- 2 multi-resource brands.

Include shared processes, cross-brand assignments, different calendars, leaves and comp-offs.

### 6. Basic Validation

Validate:

- Entity references.
- Duplicate identifiers.
- Effective allocation dates.
- Invalid process assignments.
- Invalid operating calendars.
- Invalid availability records.

### 7. Testing

Test CRUD APIs and seed consistency.

## Day 1 Deliverables

- Working FastAPI application.
- MongoDB connection.
- Final backend directory structure.
- All data models.
- All repositories.
- CRUD APIs.
- Sample dataset.
- Swagger documentation.
- Basic automated tests.

## Exit Criteria

The backend can represent all required staffing arrangements without hardcoded brand-specific logic.

---

# DAY 2 — Scheduling and Validation Engines

## Objective

Generate complete monthly rosters using OR-Tools CP-SAT.

## 1. Scheduling Input Builder

Implement `input_builder.py`.

Load and normalise:

- Active employees.
- Resource allocations.
- Brand-process rules.
- Employee availability.
- Weekly-off policies.
- Public holidays.
- Existing roster information.

The output must be a normalised Python structure independent of MongoDB.

## 2. Coverage Demand Builder

Implement `demand_builder.py`.

For every brand-process-date combination:

- Determine operating status.
- Apply public holiday rules.
- Apply special date overrides.
- Calculate minimum staffing.

## 3. CP-SAT Solver

Implement:

- Decision variables.
- Employee availability constraints.
- Assignment eligibility.
- Minimum coverage.
- Workload capacity.
- Weekly offs.
- Cross-brand assignments.
- Soft preferences.
- Optimisation objective.

## 4. Roster Generator

Implement:

- Monthly roster generation.
- Solver time limits.
- Solver status reporting.
- Solution extraction.
- Roster entry generation.

## 5. Independent Validation

Implement:

- Coverage validator.
- Availability validator.
- Workload validator.
- Rule validator.
- Combined validator.

Validate every generated schedule independently.

## 6. Roster Persistence

Save the generated schedule as a draft.

Do not publish automatically.

## Day 2 Deliverables

- Working CP-SAT scheduler.
- Monthly roster generation.
- Coverage demand builder.
- Independent validator.
- Solver status reporting.
- Persisted draft roster.
- Scheduling tests.

## Exit Criteria

The scheduler produces valid schedules for feasible scenarios and identifies infeasible scenarios without generating misleading valid-looking rosters.

---

# DAY 3 — Conflict Resolution, Recommendations and Frontend

## Objective

Implement the operational workflow and build the frontend.

## 1. Conflict Management

Implement `conflict_manager.py`.

Responsibilities:

- Receive validation results.
- Create structured conflicts.
- Track conflict status.
- Initiate automatic resolution.
- Escalate unresolved issues.

## 2. Recommendation Engine

Implement the following modules.

### Candidate Retrieval

Find employees qualified for the affected process.

### Eligibility Filtering

Check:

- Availability.
- Leave.
- Comp-off.
- Workload capacity.
- Shift compatibility.
- Brand assignment permissions.

### Candidate Scoring

Rank eligible employees using:

- Qualification.
- Remaining capacity.
- Brand familiarity.
- Pod familiarity.
- Workload fairness.

### Recommendation Engine

Combine candidate lists and send proposed combinations to the CP-SAT solver.

Do not independently assign employees based only on ranking.

## 3. Partial Regeneration

Implement the roster adjustment workflow.

- Identify affected dates.
- Identify affected employees.
- Freeze unaffected assignments.
- Reoptimise affected assignments.
- Compare old and new schedules.
- Save a proposed revision.

## 4. Frontend Setup

Create React + Vite application.

Implement:

- Dashboard.
- Employees.
- Brands.
- Processes.
- Pods.
- Resource Allocations.
- Working Rules.
- Availability.

## 5. Roster Interface

Build:

- Monthly roster grid.
- Company-wide view.
- Pod-wise filters.
- Brand-wise view.
- Process-wise view.
- Employee-wise view.
- Daily coverage indicators.

## 6. Conflict Interface

Build:

- Conflict list.
- Conflict details.
- Candidate recommendations.
- Proposed adjustments.
- Before-and-after comparison.
- Approval actions.

## Day 3 Deliverables

- Conflict management service.
- Recommendation engine.
- Partial regeneration.
- Frontend management pages.
- Monthly roster interface.
- Conflict dashboard.
- API integration.

## Exit Criteria

An operations manager can inspect a roster, identify a conflict, receive recommendations and review a proposed adjustment.

---

# DAY 4 — Testing, Integration and Deployment

## Objective

Make the application reliable and publicly accessible.

## 1. End-to-End Scenarios

### Scenario A: Normal roster

Generate a monthly roster for all 30 employees.

### Scenario B: Single-resource leave conflict

Make an employee unavailable.

Expected: Identify all affected processes.

### Scenario C: Multi-resource replacement

Make one employee unavailable in a three-employee brand.

Expected: Reassign available qualified employees where feasible.

### Scenario D: Impossible coverage

Remove all eligible resources for a required process.

Expected: Report infeasibility and recommend human intervention.

### Scenario E: Manual schedule modification

Change a weekly off.

Expected: Revalidate the roster and identify newly introduced conflicts.

### Scenario F: Partial regeneration

Modify availability after roster generation.

Expected: Preserve unaffected assignments and propose a validated revision.

## 2. Deployment

Backend:

- Deploy FastAPI to Render.
- Configure environment variables.
- Connect MongoDB Atlas.
- Verify health endpoint.

Frontend:

- Deploy React to Vercel.
- Configure backend API URL.
- Test frontend/backend communication.

## 3. Documentation

Complete:

- README.
- Installation instructions.
- Environment variables.
- Architecture explanation.
- Scheduling algorithm explanation.
- Conflict resolution explanation.
- Sample dataset assumptions.
- Assessment questions.

## 4. Demo Preparation

Record a 3–5 minute walkthrough:

1. Dashboard and team structure.
2. Employee and brand allocations.
3. Working rules.
4. Monthly roster generation.
5. Coverage validation.
6. Leave-change simulation.
7. Automatic conflict resolution.
8. Unresolvable conflict and backup recommendations.

## Day 4 Deliverables

- Deployed frontend.
- Deployed backend.
- Public application URL.
- GitHub repository.
- README.
- Demo video.
- Approach note.

---

# 2. Feature Prioritisation

## P0 — Must Work

- Database and CRUD.
- Sample dataset.
- Configurable working rules.
- Employee availability.
- Monthly roster generation.
- Minimum coverage.
- Weekly-off policies.
- Independent validation.
- Conflict detection.
- Manual editing.

## P1 — Assessment Differentiators

- Automatic conflict resolution.
- Backup recommendations.
- Partial regeneration.
- Before-and-after comparison.
- Roster approval.
- Workload fairness.

## P2 — Future Enhancements

- Excel export.
- Notifications.
- Advanced analytics.
- Alternative roster comparisons.
- AI-generated conflict explanations.

---

# 3. Development Rules

1. Follow the final backend directory structure exactly.
2. Do not create duplicate scheduling or validation modules.
3. Keep all database access in repositories.
4. Keep all business logic in services.
5. Do not put scheduling logic inside API routes.
6. Do not let the scheduler query MongoDB directly.
7. Do not use an LLM for scheduling decisions.
8. Validate every generated or manually modified roster.
9. Never automatically publish a roster.
10. Do not silently relax mandatory constraints.
11. Maintain roster version history.
12. Run tests after every major implementation phase.

---

# 4. Final Acceptance Test

The project must demonstrate this complete workflow:

Configure team → Configure assignments → Configure working rules → Configure availability → Generate roster → Validate coverage → Detect conflicts → Recommend replacements → Reoptimise → Compare changes → Manager approval → Publish roster.

**Success condition:** Every published roster satisfies all mandatory scheduling constraints, and unresolved operational conflicts are clearly explained.
