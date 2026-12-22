"""Create SAMPLE (synthetic) data containing every problem listed in the brief.

Skip this script if you have the bank's real files: put them in data/raw/.
"""
import numpy as np
import pandas as pd

from config import CITIES, RAW

rng = np.random.default_rng(42)
STATE = {"Hyderabad": "Telangana", "Kurnool": "Andhra Pradesh", "Vijayawada": "Andhra Pradesh",
         "Bengaluru": "Karnataka", "Chennai": "Tamil Nadu", "Mumbai": "Maharashtra",
         "Delhi": "Delhi", "Kolkata": "West Bengal"}
CITY_NAMES = list(CITIES)
MERCHANTS = ["Amazon", "Flipkart", "Swiggy", "Zomato", "BigBazaar", "IRCTC", "Electricity Board",
             "Fuel Station", "Medical Store", "Salary", "Rent", "Self"]
MODE_NAMES = ["UPI", "ATM", "NEFT", "IMPS", "Card"]


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    branches = pd.DataFrame([
        (f"B{i:02d}", f"{c} Main", c, STATE[c], f"Manager {i}")
        for i, c in enumerate(CITY_NAMES, 1)
    ], columns=["branch_id", "branch_name", "city", "state", "branch_manager"])

    customers = []
    for i in range(1, 201):
        city = CITY_NAMES[rng.integers(len(CITY_NAMES))]
        customers.append((f"C{i:04d}", f"Sample Customer {i}", f"customer{i}@example.com",
                          f"90000{i:05d}", city, STATE[city],
                          str(pd.Timestamp("2020-01-01") + pd.Timedelta(days=int(rng.integers(1500))))[:10]))
    customers = pd.DataFrame(customers, columns=["customer_id", "customer_name", "email",
                                                 "phone_number", "city", "state", "registration_date"])
    home = dict(zip(customers.customer_id, customers.city))

    accounts = []
    for i in range(1, 301):
        cust = f"C{(i - 1) % 200 + 1:04d}"
        status = "Blocked" if i in (21, 22) else "Inactive" if i in (23, 24) else "Active"
        accounts.append((f"A{i:05d}", cust, rng.choice(["Savings", "Current"]),
                         f"{home[cust]} Main", "2024-06-15", status,
                         round(float(rng.uniform(1_000, 400_000)), 2)))
    accounts = pd.DataFrame(accounts, columns=["account_id", "customer_id", "account_type", "branch_name",
                                               "account_open_date", "account_status", "available_balance"])

    rows = []

    def add(acc, when, amount, ttype="Debit", mode="UPI", status="Success", merchant=None, city=None):
        cust = accounts.customer_id.iat[int(acc[1:]) - 1]
        rows.append([f"T{len(rows) + 1:07d}", acc, when, ttype, round(float(amount), 2), mode,
                     merchant or str(rng.choice(MERCHANTS)), city or home[cust], status])

    # Normal activity. Accounts 21-24 are inactive/blocked; 281-300 never transact.
    normal = [f"A{i:05d}" for i in range(1, 281) if i not in (21, 22, 23, 24)]
    start = pd.Timestamp("2026-07-01")
    for _ in range(12_000):
        when = start + pd.Timedelta(days=int(rng.integers(174)),
                                    seconds=int(rng.integers(7 * 3600, 23 * 3600)))
        add(str(rng.choice(normal)), when, min(rng.lognormal(7.5, 1.0), 45_000),
            "Credit" if rng.random() < 0.35 else "Debit", str(rng.choice(MODE_NAMES)),
            str(rng.choice(["Success", "Failed", "Pending"], p=[0.94, 0.04, 0.02])))

    t = pd.Timestamp
    # Planted scenarios, one or more per rule
    for acc, amt in [("A00001", 75_000), ("A00002", 180_000), ("A00003", 750_000)]:
        add(acc, t("2026-12-05 11:00"), amt, mode="NEFT")                       # R01
    for k in range(5):
        add("A00004", t("2026-12-06 14:00") + pd.Timedelta(minutes=k), 900)     # R02
    for k in range(25):
        add("A00005", t("2026-12-07 09:00") + pd.Timedelta(minutes=20 * k), 1_200)  # R03
    add("A00006", t("2026-12-08 10:00"), 4_000, mode="ATM", city="Delhi")       # R04
    add("A00006", t("2026-12-08 10:30"), 4_000, mode="ATM", city="Chennai")
    for k in range(3):
        add("A00007", t("2026-12-09 01:00") + pd.Timedelta(minutes=k), 20_000,
            mode="Card", status="Failed")                                       # R05
    add("A00007", t("2026-12-09 01:05"), 20_000, mode="Card")
    add("A00021", t("2026-12-10 12:00"), 5_000)                                 # R06 blocked
    add("A00023", t("2026-12-10 13:00"), 3_000, status="Failed")                # R06 inactive
    for k in range(8):
        add("A00008", t("2026-11-01 10:00") + pd.Timedelta(days=k * 3), 8_000)  # R07 history
    add("A00008", t("2026-12-12 10:00"), 95_000, mode="IMPS")
    # A genuine reversal: debit, then the same merchant returns it as a negative debit
    add("A00009", t("2026-12-13 10:00"), 2_500, merchant="Amazon", mode="Card")
    add("A00009", t("2026-12-14 10:00"), -2_500, merchant="Amazon", mode="Card")

    cols = ["transaction_id", "account_id", "when", "transaction_type", "transaction_amount",
            "transaction_mode", "merchant_name", "transaction_location", "transaction_status"]
    tx = pd.DataFrame(rows, columns=cols)

    # Inconsistent date and time formats (day always before month)
    date_fmt = rng.choice(["%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d %b %Y"], len(tx), p=[.7, .1, .1, .1])
    time_fmt = rng.choice(["%H:%M:%S", "%I:%M:%S %p"], len(tx), p=[.85, .15])
    tx.insert(2, "transaction_date", [w.strftime(f) for w, f in zip(tx["when"], date_fmt)])
    tx.insert(3, "transaction_time", [w.strftime(f) for w, f in zip(tx["when"], time_fmt)])
    tx = tx.drop(columns="when").astype({"transaction_amount": object})

    # Data problems, injected only into normal rows (never into planted scenarios)
    bad = rng.choice(np.arange(12_000), 260, replace=False)
    g = [bad[i:i + 20] for i in range(0, 260, 20)]
    tx.loc[g[0], "account_id"] = "A99999"          # unknown account
    tx.loc[g[1], "account_id"] = ""                # missing account
    tx.loc[g[2], "transaction_amount"] = -999.0    # negative, no matching debit
    tx.loc[g[3], "transaction_amount"] = 0
    tx.loc[g[4], "transaction_amount"] = "abc"
    tx.loc[g[5], "transaction_type"] = "Transfer"  # unknown type
    tx.loc[g[6], "transaction_date"] = "31-02-2026"
    tx.loc[g[7], "transaction_amount"] = ""        # incomplete
    tx.loc[g[8], "transaction_status"] = tx.loc[g[8], "transaction_status"].str.upper()  # fixable
    tx.loc[g[9], "transaction_mode"] = " " + tx.loc[g[9], "transaction_mode"].str.lower()  # fixable
    exact = tx.loc[g[10]]                                  # exact duplicates
    triple = tx.loc[g[10][:3]]                             # same ID three times
    conflict = tx.loc[g[11]].assign(transaction_amount=1234.0)  # same ID, different data
    tx = pd.concat([tx, exact, triple, conflict], ignore_index=True)

    # Inconsistent customer / branch information
    accounts.loc[30:34, "branch_name"] = accounts.loc[30:34, "branch_name"].str.upper()
    accounts.loc[40:44, "branch_name"] = "  " + accounts.loc[40:44, "branch_name"].str.lower()
    accounts.loc[[284, 285], "customer_id"] = ["", "C9999"]
    customers.loc[5:9, "city"] = customers.loc[5:9, "city"].str.upper()
    customers = pd.concat([customers, customers.iloc[[0, 1]]], ignore_index=True)

    for name, df in [("customers", customers), ("accounts", accounts),
                     ("branches", branches), ("transactions", tx)]:
        df.to_csv(RAW / f"{name}.csv", index=False)
    print(f"Sample data written to {RAW}: {len(tx)} transaction rows")


if __name__ == "__main__":
    main()
