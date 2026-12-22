# Detection rules and thresholds

| Rule | Condition | Risk |
|---|---|---|
| R01 | Successful transaction over ₹50,000 | Low; over ₹1 lakh Medium; over ₹5 lakh High |
| R02 | 3 or more attempts in 10 minutes (flags the 3rd onwards) | Low; 5 or more Medium |
| R03 | More than 10 transactions in one day | Medium; more than 20 High |
| R04 | ATM/Card use in cities over 500 km apart within 60 minutes | High |
| R05 | 3 consecutive failures, then success, within 30 minutes of the first | High |
| R06 | Any attempt on an inactive or blocked account | Inactive Medium; Blocked High |
| R07 | Day's successful debits over 3× the earlier average of debit days, over ₹25,000, with 5+ earlier days | Medium; over 5× and over ₹1 lakh High |

**Combining rules.** A transaction takes its highest level. It goes up one level only if *independent*
signals agree. R01 and R07 both measure amount, and R02 and R03 both measure speed, so each pair counts once.

**Account priority score** = 10 × High + 3 × Medium + 1 × Low flagged transactions.

**Limitations**
- Account status is today's status, so R06 cannot tell whether the account was blocked at the time.
- R04 ignores UPI/NEFT/IMPS, where location may not show where the customer was.
- R07 averages only days with debits, and can fire on ordinary large purchases by low-spending accounts.
  Review these thresholds with investigators on real data.
