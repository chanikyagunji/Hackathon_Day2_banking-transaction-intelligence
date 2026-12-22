# Banking Transaction Intelligence

Cleans bank transaction data, loads it into MySQL, flags unusual activity and shows it on a dashboard.

> **The data in this repository is synthetic sample data**, created by `src/generate_data.py`
> with problems and suspicious scenarios planted on purpose. It is not real bank data.
> A flag is an alert for investigation, **not proof of fraud**.

## Workflow
Receive data → Clean and validate → Load into MySQL → Analyse → Detect → Alert → Dashboard

## Results on the sample data
| Measure | Value |
|---|---|
| Raw rows | 12,095 |
| Valid / Invalid / Incomplete / Duplicate | 11,872 / 160 / 40 / 23 |
| Flagged transactions | 79 (31 High, 45 Medium, 3 Low) |

![Dashboard](docs/dashboard.png)

The image is a LibreOffice render. December is a partial month (data ends 21 December).

## Run it (Python 3.10+)
```bash
pip install -r requirements.txt
python src/generate_data.py   # skip if you have real files in data/raw/
python src/run_pipeline.py    # clean, detect, build dashboard
python -m pytest
```

### MySQL (8.0+, or MariaDB 10.6+)
```bash
export MYSQL_USER=root MYSQL_PASSWORD=yourpassword   # Windows PowerShell: $env:MYSQL_PASSWORD="..."
python src/load_mysql.py --init   # creates Banking_Transaction_System and loads it
python src/run_sql.py             # 15 queries + SQL-vs-Python rule check
```
`--init` drops and recreates the project tables. This project was tested on MariaDB, not on Oracle MySQL.

### Restart after a failure
```bash
python src/load_mysql.py --init --fail-after 3   # simulated crash
python src/load_mysql.py                         # resumes from the checkpoint
```

## Using the bank's own files
Put `customers.csv`, `accounts.csv`, `branches.csv` and `transactions.csv` in `data/raw/`, using the
column names in the brief, then run the commands above without `generate_data.py`.
Dates are read day-first (`YYYY-MM-DD`, `DD-MM-YYYY`, `DD/MM/YYYY`, `DD Mon YYYY`).
Add any new cities to `CITIES` and set `AS_OF` in `src/config.py`.

## Folders
| Path | Contents |
|---|---|
| `src/` | Data generator, ETL, detection engine, MySQL loader, dashboard builder |
| `sql/` | Schema, investigation queries, detection rules |
| `data/` | Raw and cleaned datasets, rejected records |
| `reports/` | Data quality, processing summary, risk reports, SQL results |
| `dashboard/` | Excel dashboard |
| `docs/` | Detection rules, incidents and questions, execution log |
| `tests/` | Automated tests |
