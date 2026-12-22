"""Mission 04: seven detection rules, risk levels and account-level indicators."""
from collections import deque

import numpy as np
import pandas as pd

import config as C

LEVELS = ["Low", "Medium", "High"]
FAMILY = {"R01": "amount", "R07": "amount", "R02": "velocity", "R03": "velocity",
          "R04": "location", "R05": "failed-logins", "R06": "account-status"}


def km(a, b):
    (la1, lo1), (la2, lo2) = np.radians(C.CITIES[a]), np.radians(C.CITIES[b])
    h = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return float(6371 * 2 * np.arcsin(np.sqrt(h)))


def detect(tx, accounts):
    """tx: cleaned transactions; accounts: account_id, account_status."""
    t = tx.copy()
    t["ts"] = pd.to_datetime(t.transaction_date + " " + t.transaction_time)
    t = t.sort_values(["account_id", "ts", "transaction_id"]).reset_index(drop=True)
    status_of = dict(zip(accounts.account_id, accounts.account_status))
    alerts = []

    def flag(r, rule, risk, reason):
        alerts.append((r.transaction_id, r.account_id, r.transaction_amount, rule, risk, reason))

    for r in t[(t.transaction_status == "Success") & (t.transaction_amount > C.R01_LOW)].itertuples():
        amt = r.transaction_amount
        risk = "High" if amt > C.R01_HIGH else "Medium" if amt > C.R01_MEDIUM else "Low"
        flag(r, "R01", risk, f"Amount Rs {amt:,.0f} is above Rs {C.R01_LOW:,}")

    for _, g in t.groupby("account_id", sort=False):
        secs = (g.ts - pd.Timestamp("2000-01-01")).dt.total_seconds().to_numpy()
        rows = list(g.itertuples())
        recent = np.searchsorted(secs, secs, "right") - np.searchsorted(secs, secs - C.R02_WINDOW_SEC, "left")
        history, physical = deque(maxlen=C.R05_FAILS), None
        for r, now, n in zip(rows, secs, recent):
            if n >= C.R02_MIN_COUNT:
                flag(r, "R02", "Medium" if n >= C.R02_MEDIUM_COUNT else "Low",
                     f"{n} transactions within {C.R02_WINDOW_SEC // 60} minutes")
            if (r.transaction_status == "Success" and len(history) == C.R05_FAILS
                    and all(s == "Failed" for s, _ in history) and now - history[0][1] <= C.R05_WINDOW_SEC):
                flag(r, "R05", "High", f"Success after {C.R05_FAILS} failures in "
                                       f"{(now - history[0][1]) / 60:.0f} minutes")
            history.append((r.transaction_status, now))
            if r.transaction_mode in C.R04_PHYSICAL_MODES and r.transaction_location in C.CITIES:
                if physical and now - physical[1] <= C.R04_WINDOW_SEC:
                    dist = km(physical[0], r.transaction_location)
                    if dist > C.R04_DISTANCE_KM:
                        flag(r, "R04", "High", f"{physical[0]} to {r.transaction_location} ({dist:.0f} km) "
                                               f"in {(now - physical[1]) / 60:.0f} minutes")
                physical = (r.transaction_location, now)
            status = status_of.get(r.account_id)
            if status in ("Blocked", "Inactive"):
                flag(r, "R06", "High" if status == "Blocked" else "Medium",
                     f"{r.transaction_status} transaction on {status.lower()} account")

    for _, g in t.groupby(["account_id", "transaction_date"], sort=False):
        if len(g) > C.R03_DAILY_LIMIT:
            risk = "High" if len(g) > C.R03_HIGH_LIMIT else "Medium"
            for r in g.itertuples():
                flag(r, "R03", risk, f"{len(g)} transactions on {r.transaction_date}")

    debit = t[(t.transaction_type == "Debit") & (t.transaction_status == "Success")]
    daily = debit.groupby(["account_id", "transaction_date"], as_index=False).transaction_amount.sum()
    daily["prior_avg"] = daily.groupby("account_id").transaction_amount.transform(
        lambda s: s.shift().expanding().mean())
    daily["prior_days"] = daily.groupby("account_id").cumcount()
    spikes = daily[(daily.prior_days >= C.R07_MIN_HISTORY_DAYS)
                   & (daily.transaction_amount > C.R07_MULTIPLIER * daily.prior_avg)
                   & (daily.transaction_amount > C.R07_MIN_AMOUNT)]
    for s in spikes.itertuples():
        ratio = s.transaction_amount / s.prior_avg
        risk = ("High" if ratio > C.R07_HIGH_MULTIPLIER and s.transaction_amount > C.R01_MEDIUM
                else "Medium")
        for r in debit[(debit.account_id == s.account_id)
                       & (debit.transaction_date == s.transaction_date)].itertuples():
            flag(r, "R07", risk, f"Day's debits Rs {s.transaction_amount:,.0f} are {ratio:.1f}x "
                                 f"the earlier daily average")

    return pd.DataFrame(alerts, columns=["transaction_id", "account_id", "transaction_amount",
                                         "detection_rule", "risk_category", "reason"])


def combine(alerts):
    """One row per flagged transaction. Two or more independent signal families raise the level by one."""
    rows = []
    for (tid, acc, amt), g in alerts.groupby(["transaction_id", "account_id", "transaction_amount"]):
        level = max(LEVELS.index(x) for x in g.risk_category)
        if g.detection_rule.map(FAMILY).nunique() > 1:
            level = min(level + 1, 2)
        g = g.sort_values("detection_rule")
        rows.append((tid, acc, amt, ", ".join(g.detection_rule), LEVELS[level], "; ".join(g.reason)))
    return pd.DataFrame(rows, columns=["transaction_id", "account_id", "transaction_amount",
                                       "detection_rules", "risk_category", "reasons"])


def account_summary(flagged):
    f = flagged.assign(**{lvl: (flagged.risk_category == lvl).astype(int) for lvl in LEVELS})
    s = f.groupby("account_id").agg(
        flagged_transactions=("transaction_id", "count"), High=("High", "sum"),
        Medium=("Medium", "sum"), Low=("Low", "sum"),
        rules=("detection_rules", lambda x: ", ".join(sorted({r for v in x for r in v.split(", ")}))),
    ).reset_index()
    s["account_risk"] = np.where(s.High > 0, "High", np.where(s.Medium > 0, "Medium", "Low"))
    s["priority_score"] = 10 * s.High + 3 * s.Medium + s.Low
    return s.sort_values(["priority_score", "account_id"], ascending=[False, True])


def run():
    tx = pd.read_csv(C.PROCESSED / "transactions_clean.csv", dtype={"merchant_name": str},
                     keep_default_na=False)
    accounts = pd.read_csv(C.PROCESSED / "accounts_clean.csv")
    alerts = detect(tx, accounts)
    flagged = combine(alerts)
    alerts.to_csv(C.REPORTS / "alerts_by_rule.csv", index=False)
    flagged.to_csv(C.REPORTS / "suspicious_transactions.csv", index=False)
    account_summary(flagged).to_csv(C.REPORTS / "account_risk_report.csv", index=False)
    print("\nAlerts per rule:\n" + alerts.detection_rule.value_counts().sort_index().to_string())
    print("\nFlagged transactions by risk:\n" + flagged.risk_category.value_counts().to_string())
    return alerts


if __name__ == "__main__":
    run()
