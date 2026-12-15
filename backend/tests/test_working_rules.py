from datetime import date

from app.models.working_rule import WorkingRule


def test_working_rule_validates_calendar_and_staffing():
    base = dict(rule_id="WR1", brand_id="BR1", process_id="CS", effective_from=date(2027, 1, 1))
    assert WorkingRule(**base, operating_days=[0, 2, 6], minimum_staffing=1, maximum_staffing=2)
    for invalid in ({"operating_days": [7]}, {"minimum_staffing": 3, "maximum_staffing": 2}):
        values = {**base, **invalid}
        try:
            WorkingRule(**values)
        except ValueError:
            continue
        raise AssertionError(f"invalid working rule accepted: {invalid}")
