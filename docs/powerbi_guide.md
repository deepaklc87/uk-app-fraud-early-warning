# Power BI dashboard guide

Three pages: **Overview**, **Rules vs Model** and **Cost trade-off**, plus an optional fourth page for the checks. Build it in Power BI Desktop and save it as `powerbi/uk_app_fraud_dashboard.pbix`.

## 1. Load the data

**Home > Get data > Text/CSV**, then load these four files from the `outputs` folder:

| File | What it holds |
|---|---|
| `scored_test_payments.csv` | 30,488 test payments with fraud score, rule result and top 3 reasons |
| `threshold_costs.csv` | cost at each alert threshold |
| `rule_performance.csv` | how each SQL rule performs |
| `scam_types.csv` | cases and losses by scam type |

In Power Query, check these types:
- `is_scam`, `rules_held`, `new_payee`, `new_device`, `night_payment`: **True/False**
- `amount_gbp`, `cost_if_missed`, `fraud_score`: **Decimal number**
- `timestamp`: **Date/Time**

## 2. Settings table (what-if parameters)

**Modeling > New parameter > Numeric range** three times:

| Name | Min | Max | Step | Default |
|---|---|---|---|---|
| Threshold | 0.50 | 0.999 | 0.001 | 0.937 |
| Review cost | 0 | 50 | 1 | 12 |
| Stop rate | 0 | 1 | 0.05 | 0.7 |

Each one creates a slicer and a measure such as `[Threshold Value]`.

## 3. Measures

Create these in the `scored_test_payments` table (**Modeling > New measure**):

```DAX
Payments = COUNTROWS(scored_test_payments)

Scam Payments = CALCULATE([Payments], scored_test_payments[is_scam] = TRUE())

Scam Value £ = CALCULATE(SUM(scored_test_payments[amount_gbp]), scored_test_payments[is_scam] = TRUE())

Held (Model) = CALCULATE([Payments], scored_test_payments[fraud_score] >= [Threshold Value])

Scams Caught (Model) =
CALCULATE([Payments], scored_test_payments[is_scam] = TRUE(), scored_test_payments[fraud_score] >= [Threshold Value])

Genuine Held (Model) = [Held (Model)] - [Scams Caught (Model)]

Catch Rate (Model) = DIVIDE([Scams Caught (Model)], [Scam Payments])

Alert Precision (Model) = DIVIDE([Scams Caught (Model)], [Held (Model)])

Held (Rules) = CALCULATE([Payments], scored_test_payments[rules_held] = TRUE())

Scams Caught (Rules) = CALCULATE([Payments], scored_test_payments[is_scam] = TRUE(), scored_test_payments[rules_held] = TRUE())

Catch Rate (Rules) = DIVIDE([Scams Caught (Rules)], [Scam Payments])

Exposure Missed £ =
CALCULATE(SUM(scored_test_payments[cost_if_missed]), scored_test_payments[fraud_score] < [Threshold Value])

Exposure Held £ =
CALCULATE(SUM(scored_test_payments[cost_if_missed]), scored_test_payments[fraud_score] >= [Threshold Value])

Fraud Cost £ = [Exposure Missed £] + (1 - [Stop rate Value]) * [Exposure Held £]

Ops Cost £ = [Held (Model)] * [Review cost Value] + [Genuine Held (Model)] * 6

Total Cost £ = [Fraud Cost £] + [Ops Cost £]

No Checks Cost £ = SUM(scored_test_payments[cost_if_missed])

Saving vs No Checks £ = [No Checks Cost £] - [Total Cost £]
```

With the defaults (threshold 0.937, review £12, stop rate 0.7), **Total Cost £** should show about **£42,691** and **No Checks Cost £** about **£102,667**. If they match, the measures are right.

## 4. Page 1: Overview

- **KPI cards:** Payments, Scam Payments, Scam Value £, No Checks Cost £
- **Clustered bar:** `scam_types` table, `scam_type` by `value_gbp`, sorted largest first
- **Clustered bar:** scam_type by `cases`, to show that purchase scams are frequent but cheap
- **Line chart:** Scam Payments by `hour`
- **Slicers:** `age_band`, `payee_bank_type`

Title: *"Investment and impersonation scams are 16% of cases but 76% of losses"*

## 5. Page 2: Rules vs Model

- **Table:** `rule_performance` with rule, alerts, caught, false_alarms, pct_scams_caught, pct_alerts_that_are_scams. Use conditional formatting (data bars) on pct_scams_caught.
- **KPI cards:** Catch Rate (Rules) against Catch Rate (Model)
- **Table:** top alerts, with payment_id, amount_gbp, fraud_score, reason_1, reason_2, reason_3, is_scam. Filter to Held (Model) and sort by fraud_score, descending.
- **Donut:** reason_1 count for held payments, showing which signals trigger most alerts

Title: *"Same workload, more scams caught"*

## 6. Page 3: Cost trade-off

- **Slicers:** Threshold, Review cost, Stop rate (the what-if parameters)
- **KPI cards:** Total Cost £, Saving vs No Checks £, Catch Rate (Model), Held (Model)
- **Line chart:** `threshold_costs` table, `share_held` on the X axis; `total_cost`, `fraud_cost` and `ops_cost` as lines. Set the X axis to logarithmic.
- **Stacked column:** Fraud Cost £ and Ops Cost £

Title: *"Holding 1.4% of payments cuts the cost of scams by 58%"*

## 7. Page 4 (optional): Checks

Load `fairness_by_age.csv`, `robustness.csv` and `drift_monitoring.csv` from the outputs folder.
- **Clustered column:** age_band by scams_caught_pct, and age_band by genuine_held_per_1000
- **Table:** robustness with review_cost, friction_cost, stop_rate, rules, model. Add conditional formatting so the cheaper column is green.
- **Line chart:** drift_monitoring with month on the X axis and score_psi on the Y axis. Add a constant line at 0.10.

Title: *"Cheaper than the rules in all 27 scenarios, and fair across age groups"*

## 8. Style

- Background `#FFFFFF`, text `#222222`, accent red `#D6202F` for scams and costs, grey `#9A9A9A` for genuine payments
- Each page title states the finding, not just the topic
- Export a screenshot of each page to `powerbi/` (for example `page1_overview.png`) for the README and your website
