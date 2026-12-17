# DATASTRAW roster demo (3–5 minutes)

## Before recording

1. Start MongoDB or configure an Atlas connection in `backend/.env`.
2. Run the seed from `backend/`: `.venv/bin/python -m scripts.seed_database`.
3. Start FastAPI and Vite as described in the root README.
4. In Employees and Allocations, select a sample resource with backups (for example an employee in the multi-resource BR009/BR010 operation).

## Walkthrough

1. **Dashboard (20 sec):** show team, brands, pods and allocation counts.
2. **Configuration (40 sec):** open working rules and availability. Point out different brand-process calendars and approval statuses for leave/comp-off.
3. **Generate (45 sec):** generate January 2027 with the seed data. The deliberate BR001/EMP001 approved leave produces an infeasible result with exact staffing shortages. Explain that the engine retains hard coverage requirements.
4. **Feasible roster (40 sec):** remove or reject the sample leave in Availability, then generate January 2027 again. The sample month should solve; inspect the employee/date grid and required-versus-actual coverage table.
5. **Late availability change (60 sec):** add approved leave for a resource on a rostered date, run validation and open the resulting conflict. View ranked eligible candidates and request a CP-SAT adjustment. Review the new revision and its changed assignments.
6. **Manual edit and approval (45 sec):** edit an entry with a reason, show server-side revalidation and the resulting conflict. Generate/restore a valid roster, request approval, approve, then publish.

## Infeasible behavior

Use BR001's sole resource on the approved leave date or remove all BR009/BR010 resources for a required process. The API reports infeasibility and preserves the existing roster; it does not publish or silently relax coverage.
