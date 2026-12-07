-- UK APP fraud early-warning: rule engine and rule performance
-- Runs on SQLite. Table `payments` is data/payments.csv loaded as-is.
-- Each rule is a 0/1 flag. A payment is held for checking when it hits the alert policy at the bottom.

-- 1. Rule flags for every payment ---------------------------------------------------------
DROP VIEW IF EXISTS rule_flags;
CREATE VIEW rule_flags AS
SELECT
    payment_id,
    amount_gbp,
    is_scam,
    scam_type,
    -- R1: first payment to a new payee of £1,000 or more
    CASE WHEN new_payee = 1 AND amount_gbp >= 1000 THEN 1 ELSE 0 END                         AS r1_new_payee_large,
    -- R2: Confirmation of Payee did not fully match the name
    CASE WHEN cop_result IN ('Close match', 'No match') THEN 1 ELSE 0 END                   AS r2_cop_mismatch,
    -- R3: payee account opened in the last 30 days
    CASE WHEN payee_account_age_days < 30 THEN 1 ELSE 0 END                                 AS r3_young_payee_account,
    -- R4: amount is more than 10 times what this customer usually pays
    CASE WHEN amount_vs_typical > 10 THEN 1 ELSE 0 END                                      AS r4_unusual_amount,
    -- R5: new payee at a crypto exchange or payment institution, £500 or more
    CASE WHEN new_payee = 1 AND amount_gbp >= 500
          AND payee_bank_type IN ('Crypto exchange', 'Payment institution (EMI)') THEN 1 ELSE 0 END AS r5_risky_payee_bank,
    -- R6: 3 or more payments to new payees in 24 hours, or a new device
    CASE WHEN new_payee_payments_24h >= 3 OR new_device = 1 THEN 1 ELSE 0 END               AS r6_velocity_or_new_device
FROM payments;

-- 2. Performance of each rule on its own (Q6) -----------------------------------------------
-- caught = scam payments the rule flags, false_alarms = genuine payments it flags
SELECT 'R1 New payee, £1,000+'         AS rule, SUM(r1_new_payee_large) AS alerts,
       SUM(r1_new_payee_large * is_scam) AS caught, SUM(r1_new_payee_large * (1 - is_scam)) AS false_alarms,
       ROUND(100.0 * SUM(r1_new_payee_large * is_scam) / SUM(is_scam), 1) AS pct_scams_caught,
       ROUND(100.0 * SUM(r1_new_payee_large * is_scam) / NULLIF(SUM(r1_new_payee_large), 0), 1) AS pct_alerts_that_are_scams
FROM rule_flags
UNION ALL
SELECT 'R2 CoP mismatch', SUM(r2_cop_mismatch), SUM(r2_cop_mismatch * is_scam), SUM(r2_cop_mismatch * (1 - is_scam)),
       ROUND(100.0 * SUM(r2_cop_mismatch * is_scam) / SUM(is_scam), 1),
       ROUND(100.0 * SUM(r2_cop_mismatch * is_scam) / NULLIF(SUM(r2_cop_mismatch), 0), 1)
FROM rule_flags
UNION ALL
SELECT 'R3 Payee account under 30 days', SUM(r3_young_payee_account), SUM(r3_young_payee_account * is_scam), SUM(r3_young_payee_account * (1 - is_scam)),
       ROUND(100.0 * SUM(r3_young_payee_account * is_scam) / SUM(is_scam), 1),
       ROUND(100.0 * SUM(r3_young_payee_account * is_scam) / NULLIF(SUM(r3_young_payee_account), 0), 1)
FROM rule_flags
UNION ALL
SELECT 'R4 Amount over 10x usual', SUM(r4_unusual_amount), SUM(r4_unusual_amount * is_scam), SUM(r4_unusual_amount * (1 - is_scam)),
       ROUND(100.0 * SUM(r4_unusual_amount * is_scam) / SUM(is_scam), 1),
       ROUND(100.0 * SUM(r4_unusual_amount * is_scam) / NULLIF(SUM(r4_unusual_amount), 0), 1)
FROM rule_flags
UNION ALL
SELECT 'R5 Crypto or EMI payee, £500+', SUM(r5_risky_payee_bank), SUM(r5_risky_payee_bank * is_scam), SUM(r5_risky_payee_bank * (1 - is_scam)),
       ROUND(100.0 * SUM(r5_risky_payee_bank * is_scam) / SUM(is_scam), 1),
       ROUND(100.0 * SUM(r5_risky_payee_bank * is_scam) / NULLIF(SUM(r5_risky_payee_bank), 0), 1)
FROM rule_flags
UNION ALL
SELECT 'R6 Velocity or new device', SUM(r6_velocity_or_new_device), SUM(r6_velocity_or_new_device * is_scam), SUM(r6_velocity_or_new_device * (1 - is_scam)),
       ROUND(100.0 * SUM(r6_velocity_or_new_device * is_scam) / SUM(is_scam), 1),
       ROUND(100.0 * SUM(r6_velocity_or_new_device * is_scam) / NULLIF(SUM(r6_velocity_or_new_device), 0), 1)
FROM rule_flags;

-- 3. Alert policy: hold the payment when 2 or more rules fire -----------------------------------
DROP VIEW IF EXISTS rule_alerts;
CREATE VIEW rule_alerts AS
SELECT *,
       (r1_new_payee_large + r2_cop_mismatch + r3_young_payee_account
        + r4_unusual_amount + r5_risky_payee_bank + r6_velocity_or_new_device) AS rules_fired,
       CASE WHEN (r1_new_payee_large + r2_cop_mismatch + r3_young_payee_account
                  + r4_unusual_amount + r5_risky_payee_bank + r6_velocity_or_new_device) >= 2
            THEN 1 ELSE 0 END AS held
FROM rule_flags;

-- 4. Policy result -------------------------------------------------------------------------------
SELECT SUM(held)                                   AS payments_held,
       SUM(held * is_scam)                         AS scams_caught,
       SUM(is_scam)                                AS scams_total,
       SUM(held * (1 - is_scam))                   AS genuine_held,
       ROUND(100.0 * SUM(held * is_scam) / SUM(is_scam), 1)           AS pct_scams_caught,
       ROUND(SUM(held * is_scam * amount_gbp), 0)                      AS scam_value_caught_gbp,
       ROUND(SUM(is_scam * amount_gbp), 0)                             AS scam_value_total_gbp
FROM rule_alerts;

-- 5. Scams caught only by one rule (Q7: which rule adds something the others miss) -----------------
SELECT 'R1' AS rule, SUM(CASE WHEN is_scam = 1 AND r1_new_payee_large = 1 AND rules_fired = 1 THEN 1 ELSE 0 END) AS only_this_rule FROM rule_alerts
UNION ALL SELECT 'R2', SUM(CASE WHEN is_scam = 1 AND r2_cop_mismatch = 1 AND rules_fired = 1 THEN 1 ELSE 0 END) FROM rule_alerts
UNION ALL SELECT 'R3', SUM(CASE WHEN is_scam = 1 AND r3_young_payee_account = 1 AND rules_fired = 1 THEN 1 ELSE 0 END) FROM rule_alerts
UNION ALL SELECT 'R4', SUM(CASE WHEN is_scam = 1 AND r4_unusual_amount = 1 AND rules_fired = 1 THEN 1 ELSE 0 END) FROM rule_alerts
UNION ALL SELECT 'R5', SUM(CASE WHEN is_scam = 1 AND r5_risky_payee_bank = 1 AND rules_fired = 1 THEN 1 ELSE 0 END) FROM rule_alerts
UNION ALL SELECT 'R6', SUM(CASE WHEN is_scam = 1 AND r6_velocity_or_new_device = 1 AND rules_fired = 1 THEN 1 ELSE 0 END) FROM rule_alerts;

-- 6. Losses by scam type (Q2) -------------------------------------------------------------------
SELECT scam_type,
       COUNT(*)                         AS scam_payments,
       ROUND(SUM(amount_gbp), 0)        AS value_gbp,
       ROUND(AVG(amount_gbp), 0)        AS avg_payment_gbp
FROM payments
WHERE is_scam = 1
GROUP BY scam_type
ORDER BY value_gbp DESC;
