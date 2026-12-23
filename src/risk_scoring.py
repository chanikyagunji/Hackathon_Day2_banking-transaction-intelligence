"""Turn alerts into Low / Medium / High risk, per transaction and per account."""
import numpy as np
import pandas as pd

import config as C

LEVELS = ["Low", "Medium", "High"]
# Rules in the same family measure the same behaviour, so together they are ONE signal
FAMILY = {"R01": "amount", "R07": "amount", "R02": "velocity", "R03": "velocity",
          "R04": "location", "R05": "failed-logins", "R06": "account-status"}
POINTS = {"High": 10, "Medium": 3, "Low": 1}


def rule_risk(rule, value, day_total=0.0):
    """Risk level of a single alert."""
    if rule == "R01":
        return "High" if value > C.R01_HIGH else "Medium" if value > C.R01_MEDIUM else "Low"
    if rule == "R02":
        return "Medium" if value >= C.R02_MEDIUM_COUNT else "Low"
    if rule == "R03":
        return "High" if value > C.R03_HIGH_LIMIT else "Medium"
    if rule in ("R04", "R05"):
        return "High"
    if rule == "R06":
        return "High" if value == "Blocked" else "Medium"
    if rule == "R07":
        return "High" if value > C.R07_HIGH_MULTIPLIER and day_total > C.R01_MEDIUM else "Medium"
    raise ValueError(f"unknown rule: {rule}")


def add_risk(alerts):
    out = alerts.copy()
    out["risk_category"] = [rule_risk(r.detection_rule, r.value, r.day_total) for r in out.itertuples()]
    return out


def classify_transactions(scored):
    """One row per transaction. Highest level wins; two independent families raise it by one."""
    rows = []
    for (tid, acc, amount), g in scored.groupby(["transaction_id", "account_id", "transaction_amount"]):
        level = max(LEVELS.index(x) for x in g.risk_category)
        if g.detection_rule.map(FAMILY).nunique() > 1:
            level = min(level + 1, 2)
        g = g.sort_values("detection_rule")
        rows.append((tid, acc, amount, ", ".join(g.detection_rule), LEVELS[level], "; ".join(g.reason)))
    return pd.DataFrame(rows, columns=["transaction_id", "account_id", "transaction_amount",
                                       "detection_rules", "risk_category", "reasons"])


def summarise_accounts(classified):
    counts = {lvl: (classified.risk_category == lvl).astype(int) for lvl in LEVELS}
    s = classified.assign(**counts).groupby("account_id").agg(
        flagged_transactions=("transaction_id", "count"), High=("High", "sum"),
        Medium=("Medium", "sum"), Low=("Low", "sum"),
        rules=("detection_rules", lambda x: ", ".join(sorted({r for v in x for r in v.split(", ")}))),
    ).reset_index()
    s["account_risk"] = np.where(s.High > 0, "High", np.where(s.Medium > 0, "Medium", "Low"))
    s["priority_score"] = sum(POINTS[lvl] * s[lvl] for lvl in LEVELS)
    return s.sort_values(["priority_score", "account_id"], ascending=[False, True])
