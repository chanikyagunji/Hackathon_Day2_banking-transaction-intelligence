import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import detect  # noqa: E402
import etl  # noqa: E402

ACCOUNTS = pd.DataFrame({"account_id": ["A1", "A2"], "account_status": ["Active", "Blocked"]})


def raw(*rows):
    base = dict(transaction_id="T1", account_id="A1", transaction_date="2026-12-01",
                transaction_time="10:00:00", transaction_type="Debit", transaction_amount="100",
                transaction_mode="UPI", merchant_name="Shop", transaction_location="Kurnool",
                transaction_status="Success")
    return pd.DataFrame([{**base, **r} for r in rows])


def classes(*rows):
    return list(etl.classify(raw(*rows), ACCOUNTS).record_class)


def test_duplicate_found_despite_different_date_format():
    assert classes({}, {"transaction_date": "01/12/2026"}) == ["Valid", "Duplicate"]


def test_conflicting_ids_are_held_for_review():
    assert classes({}, {"transaction_amount": "200"}) == ["Invalid", "Invalid"]


def test_unknown_and_missing_account():
    assert classes({"account_id": "A9"}, {"transaction_id": "T2", "account_id": ""}) == ["Invalid", "Incomplete"]


def test_negative_amount_needs_matching_debit():
    t = etl.classify(raw({}, {"transaction_id": "T2", "transaction_date": "2026-12-02",
                              "transaction_amount": "-100"},
                         {"transaction_id": "T3", "transaction_date": "2026-12-03",
                          "transaction_amount": "-100"}), ACCOUNTS)
    assert list(t.record_class) == ["Valid", "Valid", "Invalid"]  # one debit reverses only once
    assert t.transaction_type.iat[1] == "Credit" and t.amount.iat[1] == 100


def alerts(*rows):
    t = raw(*[{"transaction_id": f"T{i}", **r} for i, r in enumerate(rows)])
    t["transaction_amount"] = t.transaction_amount.astype(float)
    return detect.detect(t, ACCOUNTS)


def test_threshold_is_exclusive():
    assert alerts({"transaction_amount": "50000"}).empty
    assert list(alerts({"transaction_amount": "50001"}).detection_rule) == ["R01"]


def test_ten_a_day_is_allowed_eleven_is_not():
    rows = [{"transaction_time": f"{h:02d}:00:00"} for h in range(8, 19)]
    assert alerts(*rows[:10]).empty
    assert set(alerts(*rows).detection_rule) == {"R03"}


def test_failures_then_success():
    rows = [{"transaction_time": f"10:0{i * 4}:00", "transaction_status": "Failed"} for i in range(3)]
    found = alerts(*rows[:2], {"transaction_time": "10:20:00"})
    assert "R05" not in set(found.detection_rule)
    assert "R05" in set(alerts(*rows, {"transaction_time": "10:12:00"}).detection_rule)


def test_blocked_account():
    assert list(alerts({"account_id": "A2"}).risk_category) == ["High"]


def test_related_rules_do_not_escalate():
    a = pd.DataFrame([("T1", "A1", 1.0, r, "Medium", "x") for r in ("R02", "R03")],
                     columns=["transaction_id", "account_id", "transaction_amount",
                              "detection_rule", "risk_category", "reason"])
    assert detect.combine(a).risk_category.iat[0] == "Medium"
    a.loc[1, "detection_rule"] = "R01"
    assert detect.combine(a).risk_category.iat[0] == "High"
