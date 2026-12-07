# Memo: APP fraud early warning

**To:** Head of Fraud
**From:** Deepak Chavan, Business & Data Analyst
**Subject:** Hold fewer payments, catch more scams, cut reimbursement costs

## The problem

Since October 2024 we must reimburse most APP scam victims, up to £85,000 per claim, and share the cost 50:50 with the receiving bank. Every scam we miss is now our cost. Our current rules hold payments when 2 of 6 checks fire. They catch fewer than half of scam payments.

## What I found (October to December test, 30,488 payments, 140 scams)

1. **Without checks, scams cost us £102,667 in the quarter.** The current rules bring that to £48,173.
2. **A scoring model does better on the same workload.** Holding the same 178 payments, it catches 85 scams to the rules' 66.
3. **At its cost-optimal setting the model costs £42,691.** It holds 1.4% of payments and catches 81% of scam payments. That is 58% cheaper than no checks and £5,482 a quarter cheaper than the rules.
4. **New payee accounts are the strongest warning sign.** 41% of scam payments go to accounts under 30 days old, against 0.6% of genuine payments.
5. **A few scam types cost the most.** Investment and bank or police impersonation scams are 16% of cases but 76% of losses.
6. **Small purchase scams are cheaper to reimburse than to chase.** 126 scam payments cost us less than £18 each, the cost of one false alarm.
7. **The result holds under different cost assumptions.** The model was cheaper than the rules in all 27 scenarios I tested.
8. **We do not need customer age.** A version without age costs £522 less per quarter and catches more scams, so we avoid using a protected characteristic.

## Recommendations

1. **Replace the 2-rule policy with the model score**, holding payments above the cost-optimal threshold. Review the threshold every quarter as costs change.
2. **Ask receiving banks for payee account age** at the time of payment. It is our strongest signal, and they share the cost of every scam too.
3. **Put the most experienced analysts on investment and impersonation alerts**, where each case averages £7,500 to £14,000.
4. **Accept that some small purchase scams will be reimbursed** rather than holding many genuine payments to catch them. Use customer warnings instead.
5. **Show analysts the top 3 reasons for every alert**, so calls are quicker and every decision can be explained to the customer and the regulator.
6. **Remove age from the model** and report catch rates and genuine payments held by customer group every month, as evidence for Consumer Duty.
7. **Monitor score drift monthly** and retrain when the stability index passes 0.25.

## Caveats

The data is synthetic and calibrated to UK Finance's published scam mix and losses. Review cost (£12), friction cost (£6) and the share of held scams stopped (70%) are assumptions. All three can be changed in the notebook and on the simulator. Before going live, the model should be retrained and tested on our own transaction history.
