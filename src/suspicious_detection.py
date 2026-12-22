"""Detection rules R01-R07. This module only decides WHAT is unusual; risk_scoring decides HOW risky.

Each alert carries `value` (the measured number behind it) and `day_total` (used by R07).
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

import config as C

ALERT_COLUMNS = ["transaction_id", "account_id", "transaction_amount", "detection_rule",
                 "value", "day_total", "reason"]


@dataclass(frozen=True)
class Thresholds:
    r01_amount: float = C.R01_LOW
    r02_count: int = C.R02_MIN_COUNT
    r02_window_sec: int = C.R02_WINDOW_SEC
    r03_daily_limit: int = C.R03_DAILY_LIMIT
    r04_distance_km: float = C.R04_DISTANCE_KM
    r04_window_sec: int = C.R04_WINDOW_SEC
    r05_fails: int = C.R05_FAILS
    r05_window_sec: int = C.R05_WINDOW_SEC
    r07_multiplier: float = C.R07_MULTIPLIER
    r07_min_amount: float = C.R07_MIN_AMOUNT
    r07_min_history_days: int = C.R07_MIN_HISTORY_DAYS


def distance_km(city_a, city_b):
    """Great-circle (haversine) distance between two cities in config.CITIES."""
    (la1, lo1), (la2, lo2) = np.radians(C.CITIES[city_a]), np.radians(C.CITIES[city_b])
    h = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return float(6371 * 2 * np.arcsin(np.sqrt(h)))


def prepare(tx):
    """Add a timestamp and seconds column, sorted per account in time order."""
    t = tx.copy()
    t["transaction_amount"] = t.transaction_amount.astype(float)
    ts = pd.to_datetime(t.transaction_date + " " + t.transaction_time)
    t["secs"] = (ts - pd.Timestamp("2000-01-01")).dt.total_seconds()
    return t.sort_values(["account_id", "secs", "transaction_id"]).reset_index(drop=True)


def alert(row, rule, value, reason, day_total=0.0):
    return (row.transaction_id, row.account_id, row.transaction_amount, rule, value, day_total, reason)


def r01_high_value(t, th):
    hits = t[(t.transaction_status == "Success") & (t.transaction_amount > th.r01_amount)]
    return [alert(r, "R01", r.transaction_amount,
                  f"Amount Rs {r.transaction_amount:,.0f} is above Rs {th.r01_amount:,.0f}")
            for r in hits.itertuples()]


def r02_rapid(t, th):
    out = []
    for _, g in t.groupby("account_id", sort=False):
        secs = g.secs.to_numpy()
        counts = (np.searchsorted(secs, secs, "right")
                  - np.searchsorted(secs, secs - th.r02_window_sec, "left"))
        out += [alert(r, "R02", int(n), f"{n} transactions within {th.r02_window_sec // 60} minutes")
                for r, n in zip(g.itertuples(), counts) if n >= th.r02_count]
    return out


def r03_daily_count(t, th):
    out = []
    for _, g in t.groupby(["account_id", "transaction_date"], sort=False):
        if len(g) > th.r03_daily_limit:
            out += [alert(r, "R03", len(g), f"{len(g)} transactions on {r.transaction_date}")
                    for r in g.itertuples()]
    return out


def r04_distant_locations(t, th):
    out = []
    cards = t[t.transaction_mode.isin(C.R04_PHYSICAL_MODES) & t.transaction_location.isin(C.CITIES)]
    for _, g in cards.groupby("account_id", sort=False):
        previous = None
        for r in g.itertuples():
            if previous is not None and r.secs - previous.secs <= th.r04_window_sec:
                km = distance_km(previous.transaction_location, r.transaction_location)
                if km > th.r04_distance_km:
                    out.append(alert(r, "R04", km, (
                        f"{previous.transaction_location} to {r.transaction_location} ({km:.0f} km) "
                        f"in {(r.secs - previous.secs) / 60:.0f} minutes")))
            previous = r
    return out


def r05_fail_then_success(t, th):
    out = []
    for _, g in t.groupby("account_id", sort=False):
        rows = list(g.itertuples())
        for i in range(th.r05_fails, len(rows)):
            now, before = rows[i], rows[i - th.r05_fails:i]
            if (now.transaction_status == "Success"
                    and all(b.transaction_status == "Failed" for b in before)
                    and now.secs - before[0].secs <= th.r05_window_sec):
                out.append(alert(now, "R05", th.r05_fails, (
                    f"Success after {th.r05_fails} failures in "
                    f"{(now.secs - before[0].secs) / 60:.0f} minutes")))
    return out


def r06_account_status(t, accounts):
    status = dict(zip(accounts.account_id, accounts.account_status))
    return [alert(r, "R06", status[r.account_id],
                  f"{r.transaction_status} transaction on {status[r.account_id].lower()} account")
            for r in t.itertuples() if status.get(r.account_id) in ("Inactive", "Blocked")]


def r07_unusual_debit(t, th):
    debit = t[(t.transaction_type == "Debit") & (t.transaction_status == "Success")]
    daily = debit.groupby(["account_id", "transaction_date"], as_index=False).transaction_amount.sum()
    # Average of EARLIER debit days only, so today's spike does not inflate its own baseline
    daily["prior_avg"] = daily.groupby("account_id").transaction_amount.transform(
        lambda s: s.shift().expanding().mean())
    daily["prior_days"] = daily.groupby("account_id").cumcount()
    spikes = daily[(daily.prior_days >= th.r07_min_history_days)
                   & (daily.transaction_amount > th.r07_multiplier * daily.prior_avg)
                   & (daily.transaction_amount > th.r07_min_amount)]
    by_day = dict(tuple(debit.groupby(["account_id", "transaction_date"])))
    out = []
    for s in spikes.itertuples():
        ratio = s.transaction_amount / s.prior_avg
        reason = (f"Day's debits Rs {s.transaction_amount:,.0f} are {ratio:.1f}x "
                  f"the earlier daily average")
        out += [alert(r, "R07", ratio, reason, s.transaction_amount)
                for r in by_day[(s.account_id, s.transaction_date)].itertuples()]
    return out


def detect(tx, accounts, thresholds=Thresholds()):
    """Return one row per (transaction, rule)."""
    t = prepare(tx)
    rows = []
    for rule in (r01_high_value, r02_rapid, r03_daily_count, r04_distant_locations,
                 r05_fail_then_success, r07_unusual_debit):
        rows += rule(t, thresholds)
    rows += r06_account_status(t, accounts)
    found = pd.DataFrame(rows, columns=ALERT_COLUMNS)
    return found.sort_values(["detection_rule", "transaction_id"]).reset_index(drop=True)
