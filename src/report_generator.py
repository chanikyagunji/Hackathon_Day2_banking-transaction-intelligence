"""Run detection and write Member 4's four reports.

  python src/report_generator.py
Needs data/processed/transactions_clean.csv and accounts_clean.csv (from the ETL step).
"""
from dataclasses import replace

import pandas as pd

import config as C
from risk_scoring import add_risk, classify_transactions, summarise_accounts
from suspicious_detection import Thresholds, detect

# (rule, setting, values to try). The current value is included for comparison.
TUNING = [
    ("R01", "r01_amount", [25_000, 50_000, 100_000]),
    ("R02", "r02_count", [2, 3, 5]),
    ("R03", "r03_daily_limit", [5, 10, 20]),
    ("R04", "r04_distance_km", [200, 500, 1000]),
    ("R05", "r05_fails", [2, 3, 4]),
    ("R07", "r07_multiplier", [2, 3, 5]),
    ("R07", "r07_min_amount", [10_000, 25_000, 50_000]),
]


def tuning_report(tx, accounts):
    """Change one threshold at a time and count what that rule flags (Incident 07)."""
    rows = []
    for rule, setting, values in TUNING:
        current = getattr(Thresholds(), setting)
        for value in values:
            found = detect(tx, accounts, replace(Thresholds(), **{setting: value}))
            found = add_risk(found[found.detection_rule == rule])
            rows.append((rule, setting, value, value == current, len(found),
                         found.account_id.nunique(), int((found.risk_category == "High").sum())))
    return pd.DataFrame(rows, columns=["rule", "setting", "value", "is_current", "alerts",
                                       "accounts", "high_risk_alerts"])


def generate(tx, accounts, out=C.REPORTS):
    scored = add_risk(detect(tx, accounts))
    classified = classify_transactions(scored)
    reports = {
        "suspicious_activity_report": scored[["transaction_id", "account_id", "transaction_amount",
                                              "detection_rule", "risk_category", "reason"]],
        "risk_classification_report": classified,
        "account_risk_summary": summarise_accounts(classified),
        "threshold_tuning_report": tuning_report(tx, accounts),
    }
    out.mkdir(parents=True, exist_ok=True)
    for name, df in reports.items():
        df.to_csv(out / f"{name}.csv", index=False)
    return reports


def main():
    tx = pd.read_csv(C.PROCESSED / "transactions_clean.csv", keep_default_na=False)
    accounts = pd.read_csv(C.PROCESSED / "accounts_clean.csv")
    reports = generate(tx, accounts)
    print("Alerts per rule:")
    print(reports["suspicious_activity_report"].detection_rule.value_counts().sort_index().to_string())
    print("\nFlagged transactions by risk:")
    print(reports["risk_classification_report"].risk_category.value_counts().to_string())
    print("\nThreshold tuning:")
    print(reports["threshold_tuning_report"].to_string(index=False))


if __name__ == "__main__":
    main()
