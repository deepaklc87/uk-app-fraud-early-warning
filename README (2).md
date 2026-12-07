# UK APP Fraud Early-Warning System

Which payments should a UK bank hold for checking, so it catches the most scams without annoying genuine customers, and how much does that save?

Since 7 October 2024, UK banks must pay back most victims of authorised push payment (APP) scams, up to £85,000 per claim, with the cost split 50:50 between the sending and receiving bank. Every scam that gets through now has a direct cost. This project builds a rules engine in SQL and a scoring model in Python, then chooses the alert threshold that costs the bank the least.

**Try the live simulator:** [deepaklaxmanchavan.com](https://deepaklaxmanchavan.com)

## Results (test period: October to December 2025, 30,488 payments, 140 scams)

| Approach | Payments held | Scams caught | Cost to the bank |
|---|---|---|---|
| No checks | 0 | 0 of 140 | £102,667 |
| 6 SQL rules, hold when 2 or more fire | 178 | 66 (47%) | £48,173 |
| Logistic regression at the cost-optimal threshold | 1.4% of payments | 113 (81%) | **£42,691** |

- Holding 1.4% of payments cuts the bank's fraud and review costs by **58%** compared with no checks, and by 11% compared with the rules.
- Holding the same 178 payments as the rules, the model catches 85 scams against the rules' 66.
- A newly opened payee account is the strongest single warning sign: 41% of scam payments go to an account under 30 days old, against 0.6% of genuine ones.
- Investment and bank or police impersonation scams are 16% of cases but 76% of the money lost.
- 126 small scam payments, nearly all purchase scams, cost the bank less than one false alarm (£18). Chasing every one of them is not worth it.
- The model beats the rules in **all 27** cost scenarios tested, and it does not need customer age: a version without age is £522 cheaper per quarter.
- On the public PaySim dataset (6.36 million transactions), reviewing just 1% of payments catches **67% of the fraud value**, against 1.2% for PaySim's built-in rule.

![Cost curve](images/q12_cost_curve.png)

## The 18 business questions

| | Question | Where |
|---|---|---|
| **A** | **Understanding the fraud** | |
| Q1 | What share of payments are scams, by count and by value? | Notebook |
| Q2 | Which scam types cause the most losses? | Notebook, SQL |
| Q3 | How do scam payments differ in amount and timing? | Notebook |
| Q4 | Which warning signs show up most in scams? | Notebook |
| Q5 | Which customers are hit hardest? | Notebook |
| **B** | **Catching it** | |
| Q6 | How well does each rule perform on its own? | SQL |
| Q7 | Which rules overlap, and which catch scams no other rule catches? | SQL, Notebook |
| Q8 | Does a model beat the rules? | Notebook |
| Q9 | Why did the model flag a payment? (top 3 reasons per alert) | Notebook |
| **C** | **The money** | |
| Q10 | What does a missed scam cost the bank? | Notebook |
| Q11 | What does a false alarm cost? | Notebook |
| Q12 | Which alert threshold gives the lowest total cost? | Notebook |
| Q13 | If the team can review only 1% of payments, which come first? | Notebook |
| **D** | **Checking the work** | |
| Q14 | Do the results hold if my cost assumptions are wrong? (27 scenarios) | Notebook |
| Q15 | Does the model treat every customer group fairly? (Consumer Duty, Equality Act) | Notebook |
| Q16 | Would we notice if the model started to go stale? (drift monitoring) | Notebook |
| Q17 | Does the approach work on data I did not create? (PaySim) | Notebook |
| **E** | **The recommendation** | |
| Q18 | What should the Head of Fraud change first? | [docs/memo.md](docs/memo.md) |

## The data

Real bank transaction data is never public, so `src/generate_payments.py` builds 120,636 synthetic UK Faster Payments for 2025 from 12,000 customers, including 636 scam payments across 500 scam cases. Fixed random seed, so everyone gets the same data.

Calibrated to the UK Finance Annual Fraud Report 2026 (2025 data):
- Scam mix by cases: purchase scams about 7 in 10, then impersonation, investment, advance fee, romance, invoice and mandate.
- Average loss per case: £2,207 here, against £2,284 reported. Investment scams have the highest loss per case.

My assumptions, stated openly:
- The scam rate is raised to 0.5% of payments so the model has enough examples. Real rates are much lower.
- How often each warning sign appears in scams and genuine payments.
- Operating costs: £12 to review a held payment, £6 friction for holding a genuine customer, and 70% of held scams stopped after a call. These are set at the top of the notebook and can be changed.

Reimbursement rules used (Payment Systems Regulator): £85,000 maximum per claim, optional £100 excess (not for vulnerable customers), 50:50 cost split, and 88% of claimed losses reimbursed.

## How it works

1. **Rules (SQL).** Six rules in `sql/fraud_rules.sql`: new payee and £1,000+, Confirmation of Payee mismatch, payee account under 30 days old, amount over 10 times the customer's usual, a crypto or payment-institution payee, and velocity or a new device. A payment is held when 2 or more fire.
2. **Model (Python).** Logistic regression trained on January to September and tested on October to December, so it scores payments it has never seen. Gradient boosting is compared too: it ranks scams better but is harder to explain. At the best threshold it is only £744 cheaper per quarter (under 2%), so the explainable model is used.
3. **Reasons.** Every alert lists its top 3 reasons, for example "Payee account opened recently", "Much bigger than usual for this customer" or "Name does not match (CoP)".
4. **Cost model.** Missed scams cost the bank's share of reimbursement. Held payments cost review time, plus friction if genuine. The threshold with the lowest total wins.

## Checking the work

These are the checks a bank's model risk and compliance teams would ask for before using a model. The full write-up is in [docs/model_card.md](docs/model_card.md).

- **Robustness:** review cost, friction cost and stop rate were each set at half, as assumed and double. The model was cheaper than the rules in all 27 combinations.
- **Fairness:** the model catches 75% to 85% of scams in every age group and holds 7 to 12 genuine payments per 1,000. Age is a protected characteristic, so I tested a version without it. It costs less, so the recommendation is to remove age.
- **Drift monitoring:** the Population Stability Index compares each month's scores with the training period. All test months were stable (under 0.01).
- **External test on PaySim:** the same approach is run on PaySim, a public dataset of 6.36 million synthetic mobile money transactions (Lopez-Rojas, Elmir and Axelsson, on Kaggle as `ealaxi/paysim1`). It uses a time split (hours 1 to 500 train, 501 to 743 test) and is compared with PaySim's own over-200,000 rule. Balance columns are left out on purpose: fraudulent transactions were cancelled in PaySim, so those columns leak the answer, which is why many PaySim projects report near-perfect scores.

PaySim test period: 124,630 TRANSFER and CASH_OUT payments, 2,652 of them fraud. The team reviews 1% of payments.

| Method | Reviewed | Fraud caught | Share of fraud value caught | Alerts that are fraud | PR-AUC |
|---|---|---|---|---|---|
| PaySim built-in rule (over 200,000) | 10 | 10 | 1.2% | 100% | n/a |
| Logistic regression, top 1% | 1,246 | 654 | 45.0% | 52.5% | 0.360 |
| Gradient boosting, top 1% | 1,246 | 855 | 67.1% | 68.6% | 0.514 |

Reviewing 1% of payments, gradient boosting catches two-thirds of the fraud money, against 1.2% for PaySim's own rule. As in the UK data, gradient boosting ranks fraud better and logistic regression is easier to explain.

![Fairness by age](images/q15_fairness.png)

## Repository

```
data/payments.csv                  synthetic payments (created by src/generate_payments.py)
src/generate_payments.py           data generator with every assumption documented
sql/fraud_rules.sql                rule engine and rule performance queries (SQLite)
notebooks/fraud_early_warning.ipynb  the 18 questions, model, cost analysis and checks
outputs/                           files for Power BI and the website simulator
images/                            charts
docs/memo.md                       one-page recommendation to the Head of Fraud
docs/model_card.md                 model card: use, data, performance, fairness, monitoring, limits
docs/powerbi_guide.md              how the dashboard is built, with DAX measures
powerbi/                           Power BI file and dashboard screenshot
```

## Run it

Google Colab: open `notebooks/fraud_early_warning.ipynb` and choose **Runtime > Run all**. The first cell clones this repository. For the PaySim test (Q17), the notebook tries to download the dataset from Kaggle. If that fails, download it from [Kaggle](https://www.kaggle.com/datasets/ealaxi/paysim1), upload it as `data/paysim.csv`, and run that cell again. The file is 494 MB, so it is not stored in this repository.

On your own computer:
```
pip install -r requirements.txt
python src/generate_payments.py
jupyter notebook notebooks/fraud_early_warning.ipynb
```

## Tools

Python (pandas, scikit-learn, matplotlib), SQL (SQLite), Power BI.

## Author

Deepak Laxman Chavan, Business & Data Analyst, Cardiff. [Portfolio](https://deepaklaxmanchavan.com) · [LinkedIn](https://www.linkedin.com/in/deepak-chavan87) · [GitHub](https://github.com/deepaklc87)
