# Execution log (MariaDB, sample data)
```
$ python src/generate_data.py
Sample data written to data/raw: 12095 transaction rows
$ python src/run_pipeline.py
   measure  records
  raw rows    12095
     Valid    11872
   Invalid      160
Incomplete       40
 Duplicate       23

Alerts per rule:
detection_rule
R01     4
R02     5
R03    26
R04     1
R05     1
R06     2
R07    70

Flagged transactions by risk:
risk_category
Medium    45
High      31
Low        3
Dashboard saved: dashboard/banking_dashboard.xlsx
$ python src/load_mysql.py --init --fail-after 3
Simulated failure after 3000 rows. Run again to resume.
$ python src/load_mysql.py
Resuming after row 3000

Record count verification
Customers                file=200     database=200     OK
Branches                 file=8       database=8       OK
Accounts                 file=300     database=300     OK
Transactions             file=11872   database=11872   OK
Rejected_Transactions    file=223     database=223     OK
$ python src/run_sql.py
Saved 15 query results. SQL alerts=109, Python alerts=109, differences=0
$ python -m pytest
.........                                                                [100%]
9 passed in 0.62s
```
