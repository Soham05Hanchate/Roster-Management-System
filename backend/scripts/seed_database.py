"""Insert or refresh the deterministic Phase 1 DATASTRAW sample dataset."""

from datetime import date, datetime, timezone

from app.core.constants import BUSINESS_ID_FIELDS, ENTITY_COLLECTIONS
from app.database.connection import get_database
from app.database.indexes import ensure_indexes
from app.utils.date_utils import to_mongo_compatible

EMPLOYEE_NAMES = [
    "Aarav Sharma", "Aanya Verma", "Aditya Mehta", "Ananya Iyer", "Arjun Nair", "Diya Kapoor",
    "Ishaan Rao", "Kavya Menon", "Kabir Malhotra", "Meera Joshi", "Reyansh Shah", "Saanvi Patel",
    "Vihaan Reddy", "Anika Das", "Rohan Kulkarni", "Myra Singh", "Advait Bose", "Kiara Chawla",
    "Dhruv Sethi", "Ira Mukherjee", "Arnav Bhat", "Tara Pillai", "Neil Fernandes", "Sara Thomas",
    "Yash Gupta", "Nisha Ghosh", "Omkar Desai", "Riya Banerjee", "Samar Khanna", "Pooja Shetty",
    "Aditi Kamat",
]
PROCESSES = [("CS", "Customer Support"), ("ACC", "Abandoned Cart Conversions"), ("RET", "Retention"), ("NDR", "Non-Delivery Report Management"), ("OPS", "Operations")]
BRANDS = [
    ("BR001", "Mango Grove"), ("BR002", "Urban Loom"), ("BR003", "Saffron & Sage"),
    ("BR004", "Copper Kite"), ("BR005", "Nila Living"), ("BR006", "Tamarind Trail"),
    ("BR007", "Paper Harbor"), ("BR008", "Monsoon Market"), ("BR009", "Indigo House"),
    ("BR010", "Little Banyan"),
]


def seed_database() -> None:
    db = get_database()
    ensure_indexes(db)
    now = datetime.now(timezone.utc)
    pods = [{"pod_id": f"POD{i:02d}", "pod_name": name, "pod_lead_employee_id": f"EMP{(i-1)*8+1:03d}", "description": f"Operations pod {i}", "status": "active"} for i, name in enumerate(["North", "South", "East", "West"], start=1)]
    employees = []
    for idx, name in enumerate(EMPLOYEE_NAMES, start=1):
        employees.append({
            "employee_id": f"EMP{idx:03d}", "name": name, "email": f"employee{idx:03d}@datastraw.example",
            "pod_id": f"POD{min((idx-1)//8+1, 4):02d}", "role": "Pod Lead" if (idx-1) % 8 == 0 else "Associate",
            "employment_status": "active", "daily_capacity": 10 if idx <= 8 or idx >= 21 else 2 + idx % 3,
            "weekly_working_days": 5 if idx % 7 == 0 else 6,
            "weekly_off_policy": {"type": "fixed" if idx % 5 == 0 else "rotational", "required_off_days": 2 if idx % 7 == 0 else 1,
                                  "preferred_days": ["Sunday"] if idx % 2 else ["Saturday"]},
            "skills": [PROCESSES[(idx-1) % len(PROCESSES)][0], PROCESSES[idx % len(PROCESSES)][0]],
        })
    brands = [{"brand_id": bid, "brand_name": name, "description": f"DATASTRAW partner brand: {name}",
               "holiday_calendar_id": "INDIA", "status": "active"} for bid, name in BRANDS]
    processes = [{"process_id": pid, "process_name": name, "description": f"{name} operations", "status": "active"} for pid, name in PROCESSES]

    allocations = []
    for brand_index, (brand_id, _) in enumerate(BRANDS):
        # The first eight brands each have one core resource; the final two share the remaining resources.
        if brand_index < 8:
            employee_indices = [brand_index]
        else:
            first_index = 20 + (brand_index - 8) * 5
            last_index = len(EMPLOYEE_NAMES) if brand_index == len(BRANDS) - 1 else first_index + 5
            employee_indices = list(range(first_index, last_index))
        for offset, employee_index in enumerate(employee_indices):
            process_ids = [pid for i, (pid, _) in enumerate(PROCESSES) if (i + offset + brand_index) % 2 == 0]
            if brand_index < 8:
                process_ids = [pid for pid, _ in PROCESSES]
            allocations.append({"allocation_id": f"AL{brand_index+1:02d}{offset+1:02d}", "employee_id": f"EMP{employee_index+1:03d}",
                                "brand_id": brand_id, "process_ids": process_ids, "effective_from": date(2026, 1, 1),
                                "effective_to": None, "daily_capacity": 10 if brand_index < 8 or employee_index >= 20 else 3, "priority": 1, "status": "active", "approved": True})
    # Cross-brand qualified resources are shared between the two multi-resource brands.
    for index in range(5):
        allocations.append({"allocation_id": f"XBR{index+1:02d}", "employee_id": f"EMP{21+index:03d}",
            "brand_id": "BR010", "process_ids": [PROCESSES[index][0]],
                            "effective_from": date(2026, 1, 1), "effective_to": None, "daily_capacity": 10,
                            "priority": 2, "status": "active", "approved": True})

    working_rules = []
    for brand_index, (brand_id, _) in enumerate(BRANDS):
        for process_index, (process_id, _) in enumerate(PROCESSES):
            days = list(range(7)) if brand_index >= 8 and brand_index % 3 == 0 else list(range(5)) if brand_index % 3 != 1 else list(range(6))
            working_rules.append({"rule_id": f"WR{brand_index+1:02d}{process_index+1:02d}", "brand_id": brand_id,
                                  "process_id": process_id, "operating_days": days,
                                  "works_on_public_holidays": brand_index % 3 == 0 and process_index == 0,
                                  "minimum_staffing": 2 if brand_index >= 8 else 1,
                                  "maximum_staffing": 5 if brand_index >= 8 else 2,
                                  "workload_per_assignment": 1 + process_index % 2,
                                  "effective_from": date(2026, 1, 1), "effective_to": None,
                                  "special_date_overrides": []})

    availability = []
    for index, kind, date_value in [
        (0, "approved_leave", date(2027, 1, 12)), (3, "planned_leave", date(2027, 1, 15)),
        (9, "comp_off", date(2027, 1, 18)), (20, "approved_leave", date(2027, 1, 20)),
    ]:
        availability.append({"availability_id": f"AV{index+1:03d}", "employee_id": f"EMP{index+1:03d}", "date": date_value,
                             "availability_type": kind, "approval_status": "approved" if kind in {"approved_leave", "comp_off"} else "pending",
                             "reason": "Sample seed scenario"})
    holidays = [{"holiday_id": "HOL2027-01", "holiday_name": "Republic Day", "date": date(2027, 1, 26),
                 "holiday_calendar_id": "INDIA", "applicable_brand_ids": [brand_id for brand_id, _ in BRANDS]}]

    documents = {
        "pods": pods, "employees": employees, "brands": brands, "processes": processes,
        "resource_allocations": allocations, "brand_process_rules": working_rules,
        "employee_availability": availability, "public_holidays": holidays,
    }
    for collection, records in documents.items():
        route = next((key for key, value in ENTITY_COLLECTIONS.items() if value == collection), None)
        id_field = BUSINESS_ID_FIELDS[route]
        for record in records:
            stored = db[collection].find_one({id_field: record[id_field]}, {"_id": 0})
            candidate = to_mongo_compatible({**record, "created_at": now, "updated_at": now})
            if stored:
                candidate["created_at"] = stored.get("created_at", now)
                old_values = {key: value for key, value in stored.items() if key not in {"created_at", "updated_at", "_id"}}
                new_values = {key: value for key, value in candidate.items() if key not in {"created_at", "updated_at", "_id"}}
                candidate["updated_at"] = stored.get("updated_at", now) if old_values == new_values else now
            db[collection].replace_one({id_field: record[id_field]}, candidate, upsert=True)
    print(f"Seed complete: {len(employees)} employees, {len(brands)} brands, {len(pods)} pods, {len(processes)} processes, {len(allocations)} allocations, {len(working_rules)} working rules.")


if __name__ == "__main__":
    seed_database()
