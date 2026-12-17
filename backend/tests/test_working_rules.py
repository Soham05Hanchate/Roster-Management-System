from datetime import date

from app.models.working_rule import WorkingRule
from app.services.roster.demand_builder import build_demand
from tests.test_scheduler import build_problem


def test_working_rule_validates_calendar_and_staffing():
    base = dict(rule_id="WR1", brand_id="BR1", process_id="CS", effective_from=date(2027, 1, 1))
    assert WorkingRule(**base, operating_days=[0, 2, 6], minimum_staffing=1, maximum_staffing=2)
    assert WorkingRule(**base, shift_id="AM", shift_start="09:00", shift_end="13:00")
    for invalid in ({"operating_days": [7]}, {"minimum_staffing": 3, "maximum_staffing": 2}, {"shift_start": "09:00"}, {"shift_start": "14:00", "shift_end": "12:00"}):
        values = {**base, **invalid}
        try:
            WorkingRule(**values)
        except ValueError:
            continue
        raise AssertionError(f"invalid working rule accepted: {invalid}")


def test_holiday_closure_and_special_date_override():
    problem = build_problem()
    holiday = {"holiday_id": "H1", "holiday_name": "Test Holiday", "date": date(2027, 6, 7),
               "holiday_calendar_id": "INDIA", "applicable_brand_ids": ["BR001"]}
    problem["holidays"] = [holiday]
    assert ("BR001", "CS", date(2027, 6, 7)) not in build_demand(problem)
    problem["rules"][0]["special_date_overrides"] = [{"date": date(2027, 6, 7), "operating": True, "minimum_staffing": 1}]
    assert build_demand(problem)[("BR001", "CS", date(2027, 6, 7))]["minimum"] == 1
    problem["rules"][0]["special_date_overrides"] = []
    problem["rules"][0]["works_on_public_holidays"] = True
    assert ("BR001", "CS", date(2027, 6, 7)) in build_demand(problem)
