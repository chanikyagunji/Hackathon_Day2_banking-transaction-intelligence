-- Mission 03: investigation queries (numbers match the brief)
USE Banking_Transaction_System;

-- Q21. Total transactions per account
SELECT account_id, COUNT(*) AS transactions
FROM Transactions GROUP BY account_id ORDER BY transactions DESC, account_id;

-- Q22. Top 10 accounts by transaction count
SELECT account_id, COUNT(*) AS transactions
FROM Transactions GROUP BY account_id ORDER BY transactions DESC, account_id LIMIT 10;

-- Q23. Total successful debit per customer
SELECT c.customer_id, c.customer_name, SUM(t.transaction_amount) AS total_debit
FROM Customers c JOIN Accounts a USING (customer_id) JOIN Transactions t USING (account_id)
WHERE t.transaction_type = 'Debit' AND t.transaction_status = 'Success'
GROUP BY c.customer_id, c.customer_name ORDER BY total_debit DESC;

-- Q24. Total successful credit per customer
SELECT c.customer_id, c.customer_name, SUM(t.transaction_amount) AS total_credit
FROM Customers c JOIN Accounts a USING (customer_id) JOIN Transactions t USING (account_id)
WHERE t.transaction_type = 'Credit' AND t.transaction_status = 'Success'
GROUP BY c.customer_id, c.customer_name ORDER BY total_credit DESC;

-- Q25. Activity by payment mode
SELECT transaction_mode, COUNT(*) AS transactions, SUM(transaction_status = 'Success') AS successful,
       SUM(IF(transaction_status = 'Success', transaction_amount, 0)) AS successful_value
FROM Transactions GROUP BY transaction_mode ORDER BY transactions DESC;

-- Q26. Branch-wise activity
SELECT COALESCE(b.branch_name, 'Unmapped') AS branch, COUNT(*) AS transactions,
       SUM(IF(t.transaction_status = 'Success', t.transaction_amount, 0)) AS successful_value
FROM Transactions t JOIN Accounts a USING (account_id) LEFT JOIN Branches b USING (branch_id)
GROUP BY branch ORDER BY transactions DESC;

-- Q27. Failed transactions by account
SELECT account_id, COUNT(*) AS failed
FROM Transactions WHERE transaction_status = 'Failed'
GROUP BY account_id ORDER BY failed DESC, account_id;

-- Q28. Unusually high daily debit (over Rs 50,000)
SELECT account_id, transaction_date, SUM(transaction_amount) AS daily_debit
FROM Transactions WHERE transaction_type = 'Debit' AND transaction_status = 'Success'
GROUP BY account_id, transaction_date HAVING daily_debit > 50000 ORDER BY daily_debit DESC;

-- Q29. Accounts without any transactions
SELECT a.account_id, a.account_status
FROM Accounts a LEFT JOIN Transactions t USING (account_id)
WHERE t.transaction_id IS NULL ORDER BY a.account_id;

-- Q30. Daily transaction trend
SELECT transaction_date, COUNT(*) AS transactions,
       SUM(IF(transaction_status = 'Success', transaction_amount, 0)) AS successful_value
FROM Transactions GROUP BY transaction_date ORDER BY transaction_date;

-- Q31. Monthly transaction trend
SELECT DATE_FORMAT(transaction_date, '%Y-%m') AS month, COUNT(*) AS transactions,
       SUM(IF(transaction_status = 'Success', transaction_amount, 0)) AS successful_value
FROM Transactions GROUP BY month ORDER BY month;

-- Q32. Most active customers
SELECT c.customer_id, c.customer_name, COUNT(*) AS transactions
FROM Customers c JOIN Accounts a USING (customer_id) JOIN Transactions t USING (account_id)
GROUP BY c.customer_id, c.customer_name ORDER BY transactions DESC, c.customer_id LIMIT 10;

-- Q33. Transactions by location
SELECT transaction_location, COUNT(*) AS transactions, COUNT(DISTINCT account_id) AS accounts
FROM Transactions GROUP BY transaction_location ORDER BY transactions DESC;

-- Q34. Accounts with repeated failures (3 or more in one day)
SELECT account_id, transaction_date, COUNT(*) AS failed
FROM Transactions WHERE transaction_status = 'Failed'
GROUP BY account_id, transaction_date HAVING failed >= 3 ORDER BY failed DESC;

-- Q35. Accounts with more activity than the previous calendar month
-- Note: the latest month may be partial, so compare it with care.
WITH monthly AS (
  SELECT account_id, CAST(DATE_FORMAT(transaction_date, '%Y-%m-01') AS DATE) AS month_start,
         COUNT(*) AS transactions
  FROM Transactions GROUP BY account_id, month_start
), compared AS (
  SELECT *, LAG(transactions) OVER w AS previous_count, LAG(month_start) OVER w AS previous_month
  FROM monthly WINDOW w AS (PARTITION BY account_id ORDER BY month_start)
)
SELECT account_id, month_start, previous_count, transactions AS current_count
FROM compared
WHERE previous_month = month_start - INTERVAL 1 MONTH AND transactions > previous_count
ORDER BY month_start DESC, transactions - previous_count DESC, account_id;
