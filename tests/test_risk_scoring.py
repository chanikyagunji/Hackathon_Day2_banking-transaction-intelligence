import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from risk_scoring import classify_transactions, rule_risk, summarise_accounts  # noqa: E402


@pytest.mark.parametrize("rule,value,day_total,expected", [
    ("R01", 60_000, 0, "Low"), ("R01", 200_000, 0, "Medium"), ("R01", 600_000, 0, "High"),
    ("R02", 3, 0, "Low"), ("R02", 5, 0, "Medium"),
    ("R03", 11, 0, "Medium"), ("R03", 21, 0, "High"),
    ("R04", 900, 0, "High"), ("R05", 3, 0, "High"),
    ("R06", "Blocked", 0, "High"), ("R06", "Inactive", 0, "Medium"),
    ("R07", 8, 50_000, "Medium"), ("R07", 8, 150_000, "High"),
])
def test_rule_risk(rule, value, day_total, expected):
    assert rule_risk(rule, value, day_total) == expected


def scored(*rules, level="Medium"):
    return pd.DataFrame([("T1", "A1", 1.0, r, level, "x") for r in rules],
                        columns=["transaction_id", "account_id", "transaction_amount",
                                 "detection_rule", "risk_category", "reason"])


def test_same_family_does_not_escalate():
    assert classify_transactions(scored("R02", "R03")).risk_category.iat[0] == "Medium"


def test_independent_signals_escalate():
    assert classify_transactions(scored("R01", "R03")).risk_category.iat[0] == "High"


def test_account_priority_score():
    s = summarise_accounts(classify_transactions(scored("R01")))
    assert (s.priority_score.iat[0], s.account_risk.iat[0]) == (3, "Medium")
