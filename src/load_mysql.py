"""Load cleaned data into MySQL in batches, with restart support (Incident 05).

  python src/load_mysql.py --init        create tables, then load
  python src/load_mysql.py               resume after a failure
Connection settings: MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD (or MYSQL_SOCKET).
"""
import argparse
import hashlib
import os

import pandas as pd
import pymysql

from config import CITIES, PROCESSED, ROOT

DB = "Banking_Transaction_System"


def connect():
    args = {"user": os.getenv("MYSQL_USER", "root"), "password": os.getenv("MYSQL_PASSWORD", "")}
    if os.getenv("MYSQL_SOCKET"):
        args["unix_socket"] = os.environ["MYSQL_SOCKET"]
    else:
        args.update(host=os.getenv("MYSQL_HOST", "127.0.0.1"), port=int(os.getenv("MYSQL_PORT", "3306")))
    return pymysql.connect(**args)


def read(name):
    df = pd.read_csv(PROCESSED / f"{name}.csv", dtype=str, keep_default_na=False)
    return df.astype(object).where(df != "", None)


def insert(cur, table, df):
    """Idempotent insert: rows whose primary key already exists are left unchanged."""
    cols = ", ".join(df.columns)
    marks = ", ".join(["%s"] * len(df.columns))
    first = df.columns[0]
    cur.executemany(f"INSERT INTO {table} ({cols}) VALUES ({marks}) "
                    f"ON DUPLICATE KEY UPDATE {first} = {first}",
                    list(df.itertuples(index=False, name=None)))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--init", action="store_true", help="drop and recreate tables first")
    p.add_argument("--batch", type=int, default=1000)
    p.add_argument("--fail-after", type=int, help="simulate a crash after N batches")
    a = p.parse_args()

    conn = connect()
    with conn.cursor() as cur:
        if a.init:
            sql = (ROOT / "sql" / "01_schema.sql").read_text()
            lines = [ln.split("--")[0] for ln in sql.splitlines()]
            for statement in "\n".join(lines).split(";"):
                if statement.strip():
                    cur.execute(statement)
        cur.execute(f"USE {DB}")

        for table, name in [("Customers", "customers_clean"), ("Branches", "branches_clean"),
                            ("Accounts", "accounts_clean"), ("Rejected_Transactions", "transactions_rejected")]:
            insert(cur, table, read(name))
        insert(cur, "City_Locations", pd.DataFrame(
            [(c, la, lo) for c, (la, lo) in CITIES.items()], columns=["city", "latitude", "longitude"]))
        conn.commit()

        tx = read("transactions_clean")
        tx["is_reversal"] = (tx.is_reversal == "True").astype(int)
        digest = hashlib.sha256((PROCESSED / "transactions_clean.csv").read_bytes()).hexdigest()
        cur.execute("SELECT rows_loaded FROM Etl_Checkpoint WHERE file_hash = %s", (digest,))
        row = cur.fetchone()
        done = row[0] if row else 0
        if done:
            print(f"Resuming after row {done}")

        for n, start in enumerate(range(done, len(tx), a.batch), 1):
            batch = tx.iloc[start:start + a.batch]
            insert(cur, "Transactions", batch)
            # Checkpoint is committed in the same transaction as the batch
            cur.execute("INSERT INTO Etl_Checkpoint (file_hash, rows_loaded, last_transaction_id) "
                        "VALUES (%s, %s, %s) ON DUPLICATE KEY UPDATE rows_loaded = VALUES(rows_loaded), "
                        "last_transaction_id = VALUES(last_transaction_id)",
                        (digest, start + len(batch), batch.transaction_id.iat[-1]))
            conn.commit()
            if a.fail_after == n:
                raise SystemExit(f"Simulated failure after {start + len(batch)} rows. Run again to resume.")

        print("\nRecord count verification")
        ok = True
        for table, name in [("Customers", "customers_clean"), ("Branches", "branches_clean"),
                            ("Accounts", "accounts_clean"), ("Transactions", "transactions_clean"),
                            ("Rejected_Transactions", "transactions_rejected")]:
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            db, src = cur.fetchone()[0], len(read(name))
            ok &= db == src
            print(f"{table:24} file={src:<7} database={db:<7} {'OK' if db == src else 'MISMATCH'}")
        if not ok:
            raise SystemExit("Counts do not match")


if __name__ == "__main__":
    main()
