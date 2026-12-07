# Model card: APP fraud early-warning score

A model card is the short document banks keep for every model, so anyone can see what it does, how well it works, and where it should not be used.

| | |
|---|---|
| **Model** | Logistic regression, 15 features, class-weighted |
| **Owner** | Deepak Chavan |
| **Version** | 1.0, December 2026 |
| **Status** | Portfolio project. Not used on real customers. |

## Intended use

- **What it does:** scores each outgoing Faster Payment or CHAPS payment for the risk that it is an authorised push payment (APP) scam.
- **How the score is used:** payments above the cost-optimal threshold (0.937) are held for an analyst to call the customer.
- **Who uses it:** fraud operations analysts. Every alert comes with its top 3 reasons.
- **Out of scope:** unauthorised fraud such as card theft or account takeover, business payments, and any automatic decision to refuse a payment without a person reviewing it.

## Data

- **Training:** January to September 2025. **Testing:** October to December 2025 (30,488 payments, 140 scams).
- **Source:** synthetic UK payments from `src/generate_payments.py`. The scam mix and losses are calibrated to the UK Finance Annual Fraud Report 2026.
- **External check:** PaySim (6.36 million public synthetic mobile money transactions), with balance columns excluded because they leak the answer.

## Features

Amount and amount compared with the customer's usual; new payee; Confirmation of Payee result; payee account age; payee bank type; new device; night-time payment; payments to new payees in the last 24 hours; customer tenure; two age-group flags.

## Performance (test period)

| Measure | Result |
|---|---|
| Scams caught at the chosen threshold | 113 of 140 (81%) |
| Payments held | 1.4% |
| Genuine payments held | 10.3 per 1,000 |
| Cost to the bank | £42,691 against £102,667 with no checks, and £48,173 with the rules |
| Same workload as the rules | 85 scams caught against 66 |

## External test (PaySim)

Same approach, no balance columns, time split. Test period: 124,630 payments, 2,652 fraud. Reviewing the top 1%:

| Method | Fraud caught | Share of fraud value | Alerts that are fraud |
|---|---|---|---|
| PaySim built-in rule | 10 | 1.2% | 100% |
| Logistic regression | 654 | 45.0% | 52.5% |
| Gradient boosting | 855 | 67.1% | 68.6% |

On PaySim the gap between the two models is larger than on the UK data. If a bank's own data shows the same gap, gradient boosting with a separate explanation method (such as SHAP) is worth testing.

## Robustness

The review cost, friction cost and stop rate were each tested at half, as assumed and double, giving 27 combinations. The model was cheaper than the rules in all 27. The best share of payments to hold stayed between 0.7% and 2.4%.

## Fairness (Consumer Duty and Equality Act)

- **Scams caught:** between 75% and 85% in every age group.
- **Genuine payments held:** 7 to 12 per 1,000 across age groups, lowest for customers aged 55 and over.
- **Age as a feature:** age is a protected characteristic. A version **without age** costs £522 less per quarter and catches 126 scams instead of 113, but holds more genuine payments (11 to 18 per 1,000). Recommendation: remove age from the model and set the threshold again.

## Monitoring

- **Score drift:** the Population Stability Index (PSI) compares each month's scores with the training period. All test months were under 0.01 (stable).
- **Thresholds for action:** watch at 0.10, investigate and retrain at 0.25.
- **Also tracked monthly:** catch rate, genuine payments held per 1,000, and reimbursement cost.

## Limitations

- **Synthetic data:** the training data is synthetic, and the scam rate is raised to 0.5% so the model can learn. Real rates are lower, so precision would be lower.
- **Cost assumptions:** review cost, friction cost and stop rate are assumptions and should be replaced with the bank's own figures.
- **Scammer adaptation:** fraudsters adapt. Signals such as payee account age only work if receiving banks keep sharing them.
- **Before any live use:** the model would need retraining on the bank's own history, an independent validation, and sign-off under the bank's model risk policy.
