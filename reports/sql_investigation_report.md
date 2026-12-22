# SQL investigation report

First 10 rows of each query. Full results are in `sql_results/`.

## Q21. Total transactions per account (278 rows)

```
account_id  transactions
    A00005            65
    A00191            60
    A00019            59
    A00150            58
    A00227            58
    A00222            57
    A00230            57
    A00261            57
    A00083            56
    A00136            56
```

## Q22. Top 10 accounts by transaction count (10 rows)

```
account_id  transactions
    A00005            65
    A00191            60
    A00019            59
    A00150            58
    A00227            58
    A00222            57
    A00230            57
    A00261            57
    A00083            56
    A00136            56
```

## Q23. Total successful debit per customer (200 rows)

```
customer_id      customer_name total_debit
      C0003  Sample Customer 3   966804.78
      C0002  Sample Customer 2   388661.32
      C0008  Sample Customer 8   342992.04
      C0001  Sample Customer 1   274856.70
      C0019 Sample Customer 19   253611.09
      C0050 Sample Customer 50   243451.58
      C0032 Sample Customer 32   230056.02
      C0036 Sample Customer 36   228796.66
      C0073 Sample Customer 73   222452.39
      C0010 Sample Customer 10   207051.00
```

## Q24. Total successful credit per customer (200 rows)

```
customer_id      customer_name total_credit
      C0074 Sample Customer 74    158716.94
      C0015 Sample Customer 15    151186.49
      C0016 Sample Customer 16    135822.77
      C0019 Sample Customer 19    130128.45
      C0006  Sample Customer 6    129458.64
      C0049 Sample Customer 49    125912.60
      C0030 Sample Customer 30    125220.78
      C0027 Sample Customer 27    120321.49
      C0060 Sample Customer 60    116292.66
      C0072 Sample Customer 72    113295.59
```

## Q25. Activity by payment mode (5 rows)

```
transaction_mode  transactions successful successful_value
             UPI          2435       2284       6757724.75
             ATM          2384       2244       6611286.29
            Card          2363       2220       6492528.17
            IMPS          2355       2182       6641806.82
            NEFT          2335       2206       7756869.50
```

## Q26. Branch-wise activity (8 rows)

```
         branch  transactions successful_value
     Delhi Main          1738       4863198.63
 Bengaluru Main          1610       5268827.12
Vijayawada Main          1567       4058034.50
    Mumbai Main          1523       4811301.73
   Chennai Main          1481       4150665.92
 Hyderabad Main          1406       4097201.59
   Kolkata Main          1301       3510455.13
   Kurnool Main          1246       3500530.91
```

## Q27. Failed transactions by account (231 rows)

```
account_id  failed
    A00011       6
    A00055       6
    A00008       5
    A00036       5
    A00084       5
    A00174       5
    A00186       5
    A00206       5
    A00007       4
    A00039       4
```

## Q28. Unusually high daily debit (over Rs 50,000) (4 rows)

```
account_id transaction_date daily_debit
    A00003       2026-12-05   750000.00
    A00002       2026-12-05   180000.00
    A00008       2026-12-12    95000.00
    A00001       2026-12-05    75000.00
```

## Q29. Accounts without any transactions (22 rows)

```
account_id account_status
    A00022        Blocked
    A00024       Inactive
    A00281         Active
    A00282         Active
    A00283         Active
    A00284         Active
    A00285         Active
    A00286         Active
    A00287         Active
    A00288         Active
```

## Q30. Daily transaction trend (174 rows)

```
transaction_date  transactions successful_value
      2026-07-01            75        150515.53
      2026-07-02            69        241479.30
      2026-07-03            69        218100.95
      2026-07-04            50        168731.30
      2026-07-05            56        110419.03
      2026-07-06            66        188773.48
      2026-07-07            60        166816.56
      2026-07-08            64        169119.14
      2026-07-09            68        223768.01
      2026-07-10            67        222795.03
```

## Q31. Monthly transaction trend (6 rows)

```
  month  transactions successful_value
2026-07          2051       5801235.82
2026-08          2129       5891849.88
2026-09          2038       5857944.58
2026-10          2170       6252770.90
2026-11          1976       5295480.52
2026-12          1508       5160933.83
```

## Q32. Most active customers (10 rows)

```
customer_id      customer_name  transactions
      C0027 Sample Customer 27           112
      C0019 Sample Customer 19           109
      C0005  Sample Customer 5           103
      C0070 Sample Customer 70           101
      C0065 Sample Customer 65            99
      C0073 Sample Customer 73            99
      C0004  Sample Customer 4            98
      C0010 Sample Customer 10            98
      C0036 Sample Customer 36            98
      C0002  Sample Customer 2            96
```

## Q33. Transactions by location (8 rows)

```
transaction_location  transactions  accounts
               Delhi          1739        41
           Bengaluru          1610        38
          Vijayawada          1567        35
              Mumbai          1523        36
             Chennai          1480        34
           Hyderabad          1406        34
             Kolkata          1301        31
             Kurnool          1246        30
```

## Q34. Accounts with repeated failures (3 or more in one day) (1 rows)

```
account_id transaction_date  failed
    A00007       2026-12-09       3
```

## Q35. Accounts with more activity than the previous calendar month (559 rows)

```
account_id month_start  previous_count  current_count
    A00005  2026-12-01               6             30
    A00052  2026-12-01               2             10
    A00180  2026-12-01               3             10
    A00071  2026-12-01               2              8
    A00159  2026-12-01               3              9
    A00087  2026-12-01               4              9
    A00115  2026-12-01               2              7
    A00135  2026-12-01               3              8
    A00138  2026-12-01               4              9
    A00216  2026-12-01               5             10
```
