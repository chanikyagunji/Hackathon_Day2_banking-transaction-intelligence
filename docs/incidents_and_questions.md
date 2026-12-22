# Live incidents
1. **Duplicate ID:** identical rows (after normalising formats) are kept once. The same ID with different
   details is held for manual review. The primary key blocks repeats in the database.
2. **Unknown account:** not deleted. Saved in `Rejected_Transactions` with the reason and counted in the quality report.
3. **Negative amount:** accepted as a reversal (stored as a positive Credit, `is_reversal`) only if an earlier
   successful debit on the same account, merchant and amount exists within 30 days. Each debit reverses once.
4. **25 transactions in a day:** R03 (High above 20); R02 and R07 may also apply.
5. **ETL failure:** each batch and its checkpoint commit together. Rerun to resume; the primary key prevents duplicates.
6. **25,000 vs 23,800:** check dashboard filters, stale data, inner joins dropping unmatched rows and date
   conversion. Compare counts by day and branch, then list IDs present in one side only.
7. **Too many High alerts:** review alerts per rule, raise the noisiest thresholds, use account baselines and
   escalate only on independent signals. (R07 here was tightened for this reason.)

# Investigation questions
46. Compare the whole record, not just the ID. Same content under different IDs is not removed.
47. Match it to an earlier debit. Without a reference number this is an inference.
48. `LAG()` or `COUNT(*) OVER (... RANGE BETWEEN 600 PRECEDING AND CURRENT ROW)`; see `sql/03_detection_rules.sql`.
49. `SELECT account_id, AVG(transaction_amount) FROM Transactions WHERE transaction_status='Success' GROUP BY account_id;`
50. They define what is normal for each account, so sharp changes stand out (R07).
51. Look at the three attempts before each success (R05).
52. R06 flags every attempt. Exclude them from "normal activity" figures by joining on `account_status`.
53. An alert means "investigate". Fraud is confirmed only by evidence from that investigation.
54. Read in chunks, bulk load, load only new data, partition by date and compute rules inside the database.
55. Reconcile row counts and totals across file, database and dashboard, compare SQL with Python alerts,
    run tests and hand-check a sample of flags.

# Optional: Power BI
Connect to `Banking_Transaction_System`, import the tables and `reports/suspicious_transactions.csv`,
relate on `account_id` and `transaction_id`, then add cards, line and bar charts and slicers for date,
branch, mode and risk category.
