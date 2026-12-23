import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from suspicious_detection import detect  # noqa: E402

ACCOUNTS = pd.DataFrame({"account_id": ["A1", "A2"], "account_status": ["Active", "Blocked"]})


def rules(*rows):
    base = dict(account_id="A1", transaction_date="2026-12-01", transaction_time="10:00:00",
                transaction_type="Debit", transaction_amount=100, transaction_mode="UPI",
                transaction_location="Kurnool", transaction_status="Success")
    tx = pd.DataFrame([{**base, "transaction_id": f"T{i}", **r} for i, r in enumerate(rows)])
    return list(detect(tx, ACCOUNTS).detection_rule)


def at(*times, **extra):
    return [{"transaction_time": t, **extra} for t in times]


def test_r01_threshold_is_exclusive():
    assert rules({"transaction_amount": 50_000}) == []
    assert rules({"transaction_amount": 50_001}) == ["R01"]


def test_r02_three_within_ten_minutes():
    assert rules(*at("10:00:00", "10:05:00", "10:10:00")) == ["R02"]
    assert rules(*at("10:00:00", "10:05:00", "10:10:01")) == []


def test_r03_eleventh_transaction_in_a_day():
    hours = [f"{h:02d}:00:00" for h in range(8, 19)]
    assert rules(*at(*hours[:10])) == []
    assert rules(*at(*hours)) == ["R03"] * 11


def test_r04_distant_card_use():
    far = [{"transaction_mode": "ATM", "transaction_location": "Delhi"},
           {"transaction_mode": "ATM", "transaction_location": "Chennai", "transaction_time": "10:30:00"}]
    assert rules(*far) == ["R04"]
    assert rules(*[{**r, "transaction_mode": "UPI"} for r in far]) == []


def test_r05_needs_three_failures():
    fails = at("10:00:00", "10:04:00", "10:08:00", transaction_status="Failed")
    success = {"transaction_time": "10:20:00"}
    assert "R05" in rules(*fails, success)
    assert "R05" not in rules(*fails[:2], success)


def test_r06_blocked_account():
    assert rules({"account_id": "A2"}) == ["R06"]


def test_r07_spike_against_own_history():
    history = [{"transaction_date": f"2026-11-0{d}", "transaction_amount": 5_000} for d in range(1, 6)]
    assert rules(*history, {"transaction_amount": 30_000}) == ["R07"]
    assert rules(*history[:4], {"transaction_amount": 30_000}) == []  # not enough history
