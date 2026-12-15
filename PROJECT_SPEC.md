# SMART ROSTER MANAGEMENT SYSTEM
## Final Product Requirements & Technical Specification

**Organisation:** DATASTRAW Technologies  
**Project:** Internship Hiring Assessment  
**Version:** 2.0 — Final Architecture  
**Stack:** React, FastAPI, MongoDB Atlas, OR-Tools CP-SAT

---

# 1. Product Overview

Build a browser-based Smart Roster Management System for a customer experience and operations company managing multiple D2C brands.

The company has employees distributed across operational pods, brands and processes such as:

- Customer Support (CS)
- Abandoned Cart Conversions (ACC)
- Retention
- Non-Delivery Report Management (NDR)
- Other operational processes

The system must automate monthly roster planning while satisfying employee availability, client-specific operating calendars, weekly offs, planned leaves, approved comp-offs, minimum staffing requirements and workload constraints.

The application must solve the underlying employee scheduling and resource allocation problem.

## 1.1 Primary Objectives

1. Centralised employee, brand, process and pod management.
2. Configurable resource allocation.
3. Brand-specific and process-specific working rules.
4. Automated monthly roster generation.
5. Independent roster validation.
6. Automatic conflict resolution where feasible.
7. Intelligent backup employee recommendations.
8. Manual roster editing with impact analysis.
9. Partial roster regeneration.
10. Roster approval and publishing.

---

# 2. Technology Architecture

| Component | Technology |
|---|---|
| Frontend | React + Vite |
| Styling | Tailwind CSS |
| Backend | FastAPI |
| Database | MongoDB Atlas |
| Database Driver | PyMongo |
| Validation | Pydantic |
| Scheduling | OR-Tools CP-SAT |
| Communication | REST APIs |
| Deployment | Vercel + Render |

## 2.1 Architectural Layers

### Layer 1: API

Handles HTTP requests, input validation and response formatting.

### Layer 2: Services

Contains business logic, scheduling, validation, recommendations and roster management.

### Layer 3: Repositories

Handles all MongoDB operations.

### Layer 4: Database

Stores employees, brands, assignments, operational rules, availability, rosters and conflicts.

The scheduling engine must operate on normalised input data and must not directly access MongoDB.

---

# 3. Data Model

Use separate MongoDB collections with explicit business identifiers.

## 3.1 Employees

Collection: `employees`

Fields:

- employee_id
- name
- email
- pod_id
- role
- employment_status
- daily_capacity
- weekly_working_days
- weekly_off_policy
- skills
- created_at
- updated_at

Example:

    {
      "employee_id": "EMP001",
      "name": "Aarav Sharma",
      "pod_id": "POD01",
      "role": "Associate",
      "employment_status": "active",
      "daily_capacity": 3,
      "weekly_working_days": 6,
      "weekly_off_policy": {
        "type": "rotational",
        "required_off_days": 1,
        "preferred_days": ["Sunday"]
      }
    }

Daily capacity represents configurable workload units, not necessarily the number of processes.

## 3.2 Pods

Collection: `pods`

Fields:

- pod_id
- pod_name
- pod_lead_employee_id
- description
- status

Each pod has one designated lead and multiple employees.

## 3.3 Brands

Collection: `brands`

Fields:

- brand_id
- brand_name
- description
- holiday_calendar_id
- status

## 3.4 Processes

Collection: `processes`

Fields:

- process_id
- process_name
- description
- status

Initial processes:

CS, ACC, Retention, NDR, Operations.

## 3.5 Resource Allocations

Collection: `resource_allocations`

Fields:

- allocation_id
- employee_id
- brand_id
- process_ids
- effective_from
- effective_to
- daily_capacity
- priority
- status

Rules:

- One employee may handle multiple processes within a brand.
- One employee may work across multiple brands.
- Multiple employees may share the same process.
- Allocations must have effective dates.
- Temporary allocations must be explicitly recorded and approved.

This collection defines who is qualified and authorised to handle which responsibilities.

## 3.6 Brand Process Rules

Collection: `brand_process_rules`

Fields:

- rule_id
- brand_id
- process_id
- operating_days
- works_on_public_holidays
- minimum_staffing
- maximum_staffing
- workload_per_assignment
- effective_from
- effective_to
- special_date_overrides

Rules are configured independently for every brand-process combination.

Supported schedules:

- Seven-day operations including holidays.
- Seven-day operations excluding holidays.
- Monday–Saturday operations.
- Sunday and public holiday closures.
- Custom operating calendars.

Special date overrides can increase or decrease daily staffing requirements.

## 3.7 Employee Availability

Collection: `employee_availability`

Fields:

- availability_id
- employee_id
- date
- availability_type
- approval_status
- reason
- created_at

Availability types:

- planned_leave
- approved_leave
- comp_off
- unavailable
- weekly_off

Only approved or otherwise configured blocking availability should prevent scheduling.

Pending leave requests should remain visible without automatically blocking availability.

## 3.8 Public Holidays

Collection: `public_holidays`

Fields:

- holiday_id
- holiday_name
- date
- holiday_calendar_id
- applicable_brand_ids

## 3.9 Rosters

Collection: `rosters`

Fields:

- roster_id
- month
- year
- status
- solver_status
- generation_version
- generated_at
- created_by
- approved_by
- published_at
- parent_roster_id

Statuses:

- Draft
- Validated
- Pending Approval
- Published
- Archived

## 3.10 Roster Entries

Collection: `roster_entries`

Fields:

- roster_entry_id
- roster_id
- employee_id
- date
- working_status
- assignments
- workload
- modified_manually
- modification_reason

An assignment contains:

- brand_id
- process_id
- workload_units

An employee may have multiple assignment records for the same date.

## 3.11 Conflicts

Collection: `conflicts`

Fields:

- conflict_id
- roster_id
- conflict_type
- severity
- date
- employee_id
- brand_id
- process_id
- required_staffing
- available_staffing
- shortage
- explanation
- status
- recommendations
- created_at
- resolved_at

Conflict statuses:

- Open
- Auto-resolved
- Pending Approval
- Manually Resolved
- Rejected
- Escalated

---

# 4. Scheduling Engine

Use OR-Tools CP-SAT.

## 4.1 Scheduling Variables

Define:

    x[e,b,p,d] = 1 when employee e covers
                 brand b, process p on date d

    w[e,d] = 1 when employee e works on date d

Both are binary variables.

## 4.2 Hard Constraints

### A. Availability

Employees cannot work on approved leave, approved comp-off or unavailable dates.

### B. Assignment Eligibility

Employees can only handle processes covered by active resource allocations.

### C. Minimum Coverage

For each operating brand-process-date combination:

    Sum(x[e,b,p,d]) >= required_staffing

### D. Workload Capacity

    Sum(workload_units * x[e,b,p,d])
        <= employee_daily_capacity

The workload calculation must include assignments across all brands.

### E. Weekly Offs

Support:

- Fixed weekly offs.
- Rotational weekly offs.
- Preferred weekly offs.
- Configurable weekly off counts.

Weekly-off constraints must be evaluated using the employee's configured policy and appropriate weekly periods.

Partial weeks at month boundaries must be handled explicitly.

### F. Operating Calendars

No coverage should be required when a process is closed.

Public holiday and special-date rules must be respected.

### G. Shift Compatibility

Prevent incompatible overlapping shifts.

The data model should be extensible to support shifts.

### H. Employee Working Status

An employee's process assignments must be consistent with their daily working status.

An employee can handle multiple processes on the same day when capacity permits.

## 4.3 Soft Constraints

Optimise:

- Preferred weekly offs.
- Fair distribution of weekends.
- Workload fairness.
- Consecutive working days.
- Minimal changes to an existing roster.

## 4.4 Objective Function

Minimise:

    Z =
      W1 * PreferencePenalty
    + W2 * WeeklyOffUnfairness
    + W3 * WorkloadImbalance
    + W4 * ConsecutiveWorkdayPenalty
    + W5 * ExistingRosterChangePenalty

Hard constraints must never be relaxed to improve soft preferences.

## 4.5 Solver Results

Handle:

- OPTIMAL
- FEASIBLE
- INFEASIBLE
- UNKNOWN

Only a feasible and independently validated roster can be approved for publication.

A feasible result does not necessarily mean every soft preference has been satisfied.

---

# 5. Validation Engine

The validation engine independently verifies every generated or manually modified roster.

Implement:

1. Coverage validation.
2. Employee availability validation.
3. Assignment eligibility validation.
4. Daily workload validation.
5. Weekly-off validation.
6. Operating calendar validation.
7. Shift compatibility validation.
8. Cross-brand workload validation.

Classify findings as:

- Critical: Mandatory constraint violation.
- Warning: Soft preference violation.
- Information: Non-blocking observation.

The validator should return structured conflict records.

It must not modify the roster automatically.

---

# 6. Conflict Resolution Architecture

Conflict resolution is an orchestration workflow involving four components.

## 6.1 Conflict Detection

Identify the exact issue.

Example:

A process requires two employees, but only one eligible employee is available.

## 6.2 CP-SAT Reoptimisation

Try to find another valid assignment by:

- Reassigning qualified employees.
- Redistributing workload.
- Changing rotational weekly offs.
- Using existing backup resources.
- Using approved temporary resource allocations.

Preserve unaffected assignments where possible.

## 6.3 Recommendation Engine

When additional candidate discovery is necessary:

1. Retrieve potentially qualified employees.
2. Filter by availability.
3. Check remaining workload capacity.
4. Check shift compatibility.
5. Check brand eligibility or temporary allocation permissions.
6. Rank candidates using a configurable scoring model.
7. Send candidate combinations to CP-SAT for joint feasibility verification.

Recommended scoring factors:

- Process qualification: 30%
- Availability: 20%
- Remaining capacity: 20%
- Brand familiarity: 15%
- Pod familiarity: 10%
- Workload fairness: 5%

Only hard-eligible employees should be scored.

## 6.4 Human Resolution

When no feasible automatic resolution exists:

- Show affected processes and dates.
- Show staffing shortages.
- Show potential backup employees.
- Explain why other candidates are ineligible.
- Suggest operational alternatives.
- Allow the manager to approve an exception or modify a requirement.

Never automatically relax mandatory coverage rules.

---

# 7. Partial Regeneration

The system must support regenerating affected parts of an existing roster.

Example:

An employee takes approved leave after the monthly roster has been generated.

Workflow:

1. Update availability.
2. Identify affected dates and assignments.
3. Identify dependent brand-process requirements.
4. Freeze unaffected assignments.
5. Reoptimise affected dates and responsibilities.
6. Compare the proposed roster with the original.
7. Run independent validation.
8. Save the result as a proposed roster revision.
9. Obtain manager approval.

Use a change penalty to minimise unnecessary modifications.

If freezing assignments causes infeasibility, selectively relax affected assignments while preserving mandatory constraints.

Never overwrite a published roster directly.

---

# 8. Recommendation Engine

The recommendation engine consists of four modules.

### Candidate Retrieval

Find employees qualified for the affected process, including potential cross-pod backup resources.

### Eligibility Filtering

Exclude employees who:

- Are inactive.
- Have approved leave.
- Are on comp-off.
- Lack required qualifications.
- Have insufficient capacity.
- Have conflicting shifts.
- Are not permitted to receive the allocation.

### Candidate Scoring

Rank remaining employees based on qualifications, capacity, familiarity and workload fairness.

### Recommendation Verification

Send candidate sets or combinations to CP-SAT.

Return:

- Candidate list.
- Candidate scores.
- Eligibility explanations.
- Feasible proposed allocations.
- Unresolved staffing shortages.

The recommendation engine must never directly publish or commit assignments.

---

# 9. API Structure

Base path: `/api`

## Core Data APIs

- GET/POST `/employees`
- GET/PUT/DELETE `/employees/{id}`
- GET/POST `/brands`
- GET/PUT/DELETE `/brands/{id}`
- GET/POST `/processes`
- GET/PUT/DELETE `/processes/{id}`
- GET/POST `/pods`
- GET/PUT/DELETE `/pods/{id}`
- GET/POST `/allocations`
- PUT/DELETE `/allocations/{id}`
- GET/POST `/working-rules`
- PUT/DELETE `/working-rules/{id}`
- GET/POST `/availability`
- PUT/DELETE `/availability/{id}`
- GET/POST `/holidays`

## Roster APIs

- POST `/rosters/generate`
- GET `/rosters`
- GET `/rosters/{id}`
- GET `/rosters/{id}/entries`
- POST `/rosters/{id}/validate`
- PUT `/rosters/{id}/entries/{entry_id}`
- POST `/rosters/{id}/adjust`
- POST `/rosters/{id}/approve`
- POST `/rosters/{id}/publish`

## Conflict APIs

- GET `/conflicts`
- GET `/conflicts/{id}`
- POST `/conflicts/{id}/resolve`
- POST `/conflicts/{id}/recommendations`
- POST `/conflicts/{id}/escalate`

## Utility APIs

- GET `/health`
- GET `/dashboard/summary`
- GET `/assignments/overview`

---

# 10. Frontend Modules

1. Dashboard
2. Employees
3. Brands
4. Processes
5. Pods
6. Resource Allocations
7. Working Rules
8. Employee Availability
9. Monthly Roster
10. Conflict Management

## Roster Views

- Company-wide.
- Pod-wise.
- Brand-wise.
- Process-wise.
- Employee-wise.

## Roster Indicators

- Working.
- Weekly Off.
- Leave.
- Comp-off.
- Public Holiday.
- Unavailable.
- Coverage Gap.

The interface must clearly distinguish between employee working status and brand-process coverage.

---

# 11. Sample Dataset

Create:

- 30 employees.
- 10 brands.
- 4 pods.
- 5 processes.
- 8 single-resource brands.
- 2 multi-resource brands.

Include:

- Employees handling multiple processes.
- Shared process assignments.
- Cross-brand allocations.
- Different workload capacities.
- Different weekly-off policies.
- Seven-day operations.
- Holiday closures.
- Process-specific calendars.
- Approved leaves and comp-offs.
- At least one insufficient-staffing scenario.

Use fictional Indian names and brands.

Make the database seeding process deterministic and idempotent.

---

# 12. Testing Requirements

Test:

1. Single-resource brand scheduling.
2. Multi-resource brand scheduling.
3. Multiple employees sharing one process.
4. One employee handling multiple processes.
5. Public holiday rules.
6. Approved leaves.
7. Comp-offs.
8. Weekly-off allocation.
9. Cross-brand workload capacity.
10. Infeasible staffing.
11. Automatic employee reassignment.
12. Recommendation ranking.
13. Manual roster modification.
14. Partial regeneration.
15. Roster approval and publishing.

A roster must never be published if mandatory validation fails.

---

# 13. Non-Functional Requirements

- Support at least 30 employees and 10 brands.
- Keep all operational rules configurable.
- Avoid brand-specific hardcoding.
- Use environment variables for secrets.
- Maintain roster version history.
- Keep an audit trail of modifications.
- Use configurable solver time limits.
- Provide meaningful error messages.
- Prevent concurrent edits from silently overwriting each other.
- Handle partial failures safely.
- Keep the scheduler independent of MongoDB.

---

# 14. Acceptance Criteria

The application is complete when:

1. Employees, brands, processes and pods can be managed.
2. Resource allocations can be modified dynamically.
3. Different operating calendars can be configured.
4. A complete monthly roster can be generated.
5. Employee availability and weekly-off policies are respected.
6. Coverage can be checked for every operating process.
7. Conflicts are independently detected.
8. CP-SAT can automatically resolve feasible conflicts.
9. The recommendation engine suggests suitable backup employees.
10. Infeasible conflicts are explained.
11. Managers can modify schedules and validate the impact.
12. Partial regeneration preserves unaffected assignments where possible.
13. Rosters can be approved and published.
14. The application is publicly accessible.

**Core principle:** The application must never sacrifice mandatory operational coverage to satisfy a preference. Every published roster must be independently validated.
