"""Run the investigation and detection SQL, save results, and cross-check SQL against Python."""
import re

import pandas as pd

from config import REPORTS, ROOT
from load_mysql import DB, connect


def fetch(cur, sql):
    cur.execute(sql)
    return pd.DataFrame(cur.fetchall(), columns=[d[0] for d in cur.description])


def main():
    out = REPORTS / "sql_results"
    out.mkdir(parents=True, exist_ok=True)
    conn = connect()
    with conn.cursor() as cur:
        cur.execute(f"USE {DB}")
        text = (ROOT / "sql" / "02_investigation_queries.sql").read_text()
        report = ["# SQL investigation report", "",
                  "First 10 rows of each query. Full results are in `sql_results/`.", ""]
        for block in re.split(r"\n(?=-- Q\d+\.)", text)[1:]:
            number, title = re.match(r"-- Q(\d+)\. (.+)", block).groups()
            sql = "\n".join(ln for ln in block.splitlines() if not ln.startswith("--"))
            df = fetch(cur, sql.strip().rstrip(";"))
            df.to_csv(out / f"q{number}.csv", index=False)
            report += [f"## Q{number}. {title} ({len(df)} rows)", "",
                       "```", df.head(10).to_string(index=False), "```", ""]
        (REPORTS / "sql_investigation_report.md").write_text("\n".join(report))

        sql = (ROOT / "sql" / "03_detection_rules.sql").read_text()
        sql = sql[sql.index("WITH base"):].strip().rstrip(";")
        found = fetch(cur, sql)
    found.to_csv(out / "detection_alerts.csv", index=False)
    python = pd.read_csv(REPORTS / "alerts_by_rule.csv")
    a = set(zip(found.transaction_id, found.detection_rule))
    b = set(zip(python.transaction_id, python.detection_rule))
    print(f"Saved 15 query results. SQL alerts={len(a)}, Python alerts={len(b)}, differences={len(a ^ b)}")
    if a != b:
        raise SystemExit(f"SQL and Python disagree: {sorted(a ^ b)[:10]}")


if __name__ == "__main__":
    main()
