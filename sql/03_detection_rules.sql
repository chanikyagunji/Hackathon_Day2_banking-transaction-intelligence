-- Mission 04 in SQL: the same seven rules as src/detect.py
-- Returns one row per (transaction_id, detection_rule).
USE Banking_Transaction_System;

WITH base AS (
  SELECT t.*, a.account_status,
         TIMESTAMP(transaction_date, transaction_time) AS ts,
         TIMESTAMPDIFF(SECOND, '2000-01-01', TIMESTAMP(transaction_date, transaction_time)) AS secs
  FROM Transactions t JOIN Accounts a USING (account_id)
),
velocity AS (
  SELECT transaction_id,
         COUNT(*) OVER (PARTITION BY account_id ORDER BY secs
                        RANGE BETWEEN 600 PRECEDING AND CURRENT ROW) AS in_window,
         COUNT(*) OVER (PARTITION BY account_id, transaction_date) AS in_day
  FROM base
),
logins AS (
  SELECT transaction_id, transaction_status, secs,
         SUM(transaction_status = 'Failed') OVER (PARTITION BY account_id ORDER BY secs, transaction_id
             ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS failed_before,
         LAG(secs, 3) OVER (PARTITION BY account_id ORDER BY secs, transaction_id) AS third_secs
  FROM base
),
physical AS (
  SELECT transaction_id, secs, transaction_location AS city,
         LAG(transaction_location) OVER w AS previous_city,
         LAG(secs) OVER w AS previous_secs
  FROM base
  WHERE transaction_mode IN ('ATM','Card')
    AND transaction_location IN (SELECT city FROM City_Locations)
  WINDOW w AS (PARTITION BY account_id ORDER BY secs, transaction_id)
),
travel AS (
  SELECT p.transaction_id
  FROM physical p
  JOIN City_Locations c1 ON c1.city = p.previous_city
  JOIN City_Locations c2 ON c2.city = p.city
  WHERE p.secs - p.previous_secs <= 3600
    AND 6371 * 2 * ASIN(SQRT(
          POW(SIN(RADIANS(c2.latitude - c1.latitude) / 2), 2) +
          COS(RADIANS(c1.latitude)) * COS(RADIANS(c2.latitude)) *
          POW(SIN(RADIANS(c2.longitude - c1.longitude) / 2), 2))) > 500
),
daily AS (
  SELECT account_id, transaction_date, SUM(transaction_amount) AS total
  FROM base WHERE transaction_type = 'Debit' AND transaction_status = 'Success'
  GROUP BY account_id, transaction_date
),
history AS (
  SELECT *,
         AVG(total) OVER w AS prior_avg,
         COUNT(*) OVER w AS prior_days
  FROM daily
  WINDOW w AS (PARTITION BY account_id ORDER BY transaction_date
               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)
)
SELECT transaction_id, 'R01' AS detection_rule FROM base
 WHERE transaction_status = 'Success' AND transaction_amount > 50000
UNION ALL
SELECT transaction_id, 'R02' FROM velocity WHERE in_window >= 3
UNION ALL
SELECT transaction_id, 'R03' FROM velocity WHERE in_day > 10
UNION ALL
SELECT transaction_id, 'R04' FROM travel
UNION ALL
SELECT transaction_id, 'R05' FROM logins
 WHERE transaction_status = 'Success' AND failed_before = 3 AND secs - third_secs <= 1800
UNION ALL
SELECT transaction_id, 'R06' FROM base WHERE account_status IN ('Inactive','Blocked')
UNION ALL
SELECT b.transaction_id, 'R07' FROM base b JOIN history h USING (account_id, transaction_date)
 WHERE b.transaction_type = 'Debit' AND b.transaction_status = 'Success'
   AND h.prior_days >= 5 AND h.total > 3 * h.prior_avg AND h.total > 25000
ORDER BY detection_rule, transaction_id;
