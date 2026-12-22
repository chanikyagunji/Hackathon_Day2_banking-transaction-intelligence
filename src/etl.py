"""Mission 01: import, profile, clean, validate and classify."""
import pandas as pd

from config import AS_OF, CITIES, MODES, PROCESSED, RAW, REPORTS, STATUSES, TYPES

COLUMNS = {
    "customers": ["customer_id", "customer_name", "email", "phone_number", "city", "state",
                  "registration_date"],
    "accounts": ["account_id", "customer_id", "account_type", "branch_name", "account_open_date",
                 "account_status", "available_balance"],
    "branches": ["branch_id", "branch_name", "city", "state", "branch_manager"],
    "transactions": ["transaction_id", "account_id", "transaction_date", "transaction_time",
                     "transaction_type", "transaction_amount", "transaction_mode", "merchant_name",
                     "transaction_location", "transaction_status"],
}
DATE_FORMATS = ["%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d %b %Y"]  # day-first only
TIME_FORMATS = ["%H:%M:%S", "%H:%M", "%I:%M:%S %p", "%I:%M %p"]


def load(name, raw=RAW):
    path = raw / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path} not found")
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    df.columns = df.columns.str.strip().str.lower()
    missing = set(COLUMNS[name]) - set(df.columns)
    if missing:
        raise ValueError(f"{path.name} is missing columns: {sorted(missing)}")
    return df[COLUMNS[name]].apply(lambda s: s.str.strip())


def parse_any(series, formats):
    out = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    for fmt in formats:
        out = out.fillna(pd.to_datetime(series, format=fmt, errors="coerce"))
    return out


def key(series):
    return series.str.lower().str.split().str.join(" ")


def clean_masters(customers, accounts, branches):
    issues = []
    for name, df, pk in [("customers", customers, "customer_id"), ("accounts", accounts, "account_id"),
                         ("branches", branches, "branch_id")]:
        dups = int(df.duplicated(pk).sum())
        issues.append((name, f"duplicate {pk} removed (first kept)", dups))
    customers = customers.drop_duplicates("customer_id").copy()
    accounts = accounts.drop_duplicates("account_id").copy()
    branches = branches.drop_duplicates("branch_id").copy()

    for df in (customers, branches):
        df["city"] = df["city"].str.title()
        df["state"] = df["state"].str.title()
    registered = parse_any(customers.registration_date, DATE_FORMATS)
    customers["registration_date"] = registered.dt.strftime("%Y-%m-%d")
    accounts["account_open_date"] = parse_any(accounts.account_open_date, DATE_FORMATS).dt.strftime("%Y-%m-%d")
    accounts["account_status"] = accounts.account_status.str.title()
    accounts["account_type"] = accounts.account_type.str.title()
    accounts["available_balance"] = pd.to_numeric(accounts.available_balance, errors="coerce")
    bad_status = ~accounts.account_status.isin(["Active", "Inactive", "Blocked"])
    issues.append(("accounts", "unknown account_status (treated as Inactive)", int(bad_status.sum())))
    accounts.loc[bad_status, "account_status"] = "Inactive"

    ids = dict(zip(key(branches.branch_name), branches.branch_id))
    names = dict(zip(branches.branch_id, branches.branch_name))
    accounts["branch_id"] = key(accounts.branch_name).map(ids)
    changed = accounts.branch_id.notna() & (accounts.branch_name != accounts.branch_id.map(names))
    issues.append(("accounts", "inconsistent branch_name standardised", int(changed.sum())))
    issues.append(("accounts", "branch_name not in Branch Master", int(accounts.branch_id.isna().sum())))
    accounts["branch_name"] = accounts.branch_id.map(names).fillna(accounts.branch_name)

    orphan = ~accounts.customer_id.isin(customers.customer_id)
    issues.append(("accounts", "missing or unknown customer reference (kept, customer left blank)",
                   int(orphan.sum())))
    accounts.loc[orphan, "customer_id"] = None
    return customers, accounts, branches, issues


def classify(tx, accounts, as_of=AS_OF):
    """Return the transaction rows with record_class, issue and normalised columns."""
    t = tx.copy()
    t.insert(0, "source_row", range(2, len(t) + 2))  # line number in the CSV
    t["transaction_type"] = t.transaction_type.str.lower().map(TYPES).fillna(t.transaction_type)
    t["transaction_mode"] = t.transaction_mode.str.lower().map(MODES).fillna(t.transaction_mode)
    t["transaction_status"] = t.transaction_status.str.lower().map(STATUSES).fillna(t.transaction_status)
    t["transaction_location"] = t.transaction_location.str.title()

    date = parse_any(t.transaction_date, DATE_FORMATS)
    time = parse_any(t.transaction_time.str.upper(), TIME_FORMATS)
    ts = pd.to_datetime(date.dt.strftime("%Y-%m-%d") + " " + time.dt.strftime("%H:%M:%S"), errors="coerce")
    amount = pd.to_numeric(t.transaction_amount.str.replace(",", ""), errors="coerce")

    t["record_class"], t["issue"], t["is_reversal"] = "Valid", "", False

    def mark(mask, cls, reason):
        mask = mask & (t.record_class == "Valid")  # first problem found wins
        t.loc[mask, ["record_class", "issue"]] = [cls, reason]

    # Duplicates are compared AFTER normalising, so format differences do not hide them
    norm = t[COLUMNS["transactions"]].copy()
    norm["transaction_date"] = date.astype(str).where(date.notna(), t.transaction_date)
    norm["transaction_time"] = time.astype(str).where(time.notna(), t.transaction_time)
    norm["transaction_amount"] = amount.astype(str).where(amount.notna(), t.transaction_amount)
    has_id = t.transaction_id != ""
    mark(has_id & norm.duplicated(), "Duplicate", "exact duplicate of an earlier row")
    distinct = norm[~norm.duplicated()]
    conflicting = distinct.transaction_id[distinct.transaction_id.duplicated()]
    mark(has_id & t.transaction_id.isin(conflicting), "Invalid",
         "same transaction_id with different details (manual review)")

    for col in ["transaction_id", "account_id", "transaction_date", "transaction_time", "transaction_type",
                "transaction_amount", "transaction_mode", "transaction_status"]:
        mark(t[col] == "", "Incomplete", f"missing {col}")
    mark(~t.account_id.isin(accounts.account_id), "Invalid", "account_id not in Account Master")
    mark(ts.isna(), "Invalid", "unreadable date or time")
    mark(ts >= pd.Timestamp(as_of) + pd.Timedelta(days=1), "Invalid", "date is in the future")
    mark(~t.transaction_type.isin(set(TYPES.values())), "Invalid", "unknown transaction_type")
    mark(~t.transaction_mode.isin(set(MODES.values())), "Invalid", "unknown transaction_mode")
    mark(~t.transaction_status.isin(set(STATUSES.values())), "Invalid", "unknown transaction_status")
    mark(amount.isna(), "Invalid", "amount is not a number")
    mark(amount == 0, "Invalid", "amount is zero")

    t["amount"], t["timestamp"] = amount, ts

    # A negative amount is a reversal only if an earlier successful debit matches it (used once)
    used = set()
    debits = t[(t.record_class == "Valid") & (t.transaction_type == "Debit")
               & (t.amount > 0) & (t.transaction_status == "Success")]
    lookup = {k: g.sort_values("timestamp") for k, g in
              debits.groupby(["account_id", "merchant_name", "amount"])}
    for i, row in t[(t.record_class == "Valid") & (t.amount < 0)].sort_values("timestamp").iterrows():
        g = lookup.get((row.account_id, row.merchant_name, -row.amount))
        match = None
        if g is not None:
            window = g[(g.timestamp < row.timestamp) & (g.timestamp >= row.timestamp - pd.Timedelta(days=30))
                       & ~g.index.isin(used)]
            match = window.index[-1] if len(window) else None
        if match is None:
            t.loc[i, ["record_class", "issue"]] = ["Invalid", "negative amount with no matching debit"]
        else:
            used.add(match)
            t.loc[i, ["transaction_type", "amount", "is_reversal", "issue"]] = [
                "Credit", -row.amount, True, f"reversal of {t.at[match, 'transaction_id']}"]
    return t


def run(raw=RAW):
    PROCESSED.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    data = {name: load(name, raw) for name in COLUMNS}

    profile = pd.DataFrame([
        (name, col, len(df), int((df[col] == "").sum()), int(df[col].nunique()))
        for name, df in data.items() for col in df.columns
    ], columns=["dataset", "column", "rows", "blank_values", "distinct_values"])
    profile.to_csv(REPORTS / "data_profile.csv", index=False)

    customers, accounts, branches, issues = clean_masters(
        data["customers"], data["accounts"], data["branches"])
    t = classify(data["transactions"], accounts)

    clean = t[t.record_class == "Valid"].copy()
    clean["transaction_date"] = clean.timestamp.dt.strftime("%Y-%m-%d")
    clean["transaction_time"] = clean.timestamp.dt.strftime("%H:%M:%S")
    clean["transaction_amount"] = clean.amount.round(2)
    cols = COLUMNS["transactions"] + ["is_reversal"]
    clean[cols].sort_values(["transaction_date", "transaction_time", "transaction_id"]).to_csv(
        PROCESSED / "transactions_clean.csv", index=False)
    t[t.record_class != "Valid"][["source_row"] + COLUMNS["transactions"] + ["record_class", "issue"]].to_csv(
        PROCESSED / "transactions_rejected.csv", index=False)
    customers.to_csv(PROCESSED / "customers_clean.csv", index=False)
    accounts.drop(columns="branch_name").to_csv(PROCESSED / "accounts_clean.csv", index=False)
    branches.to_csv(PROCESSED / "branches_clean.csv", index=False)

    quality = t[t.issue != ""].copy()
    quality["issue"] = quality.issue.str.replace(r"reversal of .*", "negative amount accepted as reversal",
                                                 regex=True)
    rows = issues + [("transactions", k, int(v)) for k, v in quality.issue.value_counts().items()]
    unknown = sorted(set(data["customers"].city.str.title()) - set(CITIES))
    rows.append(("customers", "city without coordinates", len(unknown)))
    pd.DataFrame(rows, columns=["dataset", "issue", "records"]).to_csv(
        REPORTS / "data_quality_report.csv", index=False)

    counts = t.record_class.value_counts()
    summary = pd.DataFrame(
        [("raw rows", len(t))] + [(c, int(counts.get(c, 0)))
                                  for c in ["Valid", "Invalid", "Incomplete", "Duplicate"]],
        columns=["measure", "records"])
    summary.to_csv(REPORTS / "processing_summary.csv", index=False)
    assert summary.records.iloc[1:].sum() == len(t), "rows lost during classification"
    print(summary.to_string(index=False))
    return clean


if __name__ == "__main__":
    run()
