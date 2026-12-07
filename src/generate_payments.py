"""
Synthetic UK Faster Payments with labelled APP scams.

Real bank transaction data is never public, so this script builds a realistic
stand-in. Every assumption is written down here so anyone can check it.

What is calibrated to published figures (UK Finance Annual Fraud Report 2026, 2025 data):
  - scam type mix by number of cases (purchase scams are about 7 in 10 cases)
  - investment scams have the highest average loss, purchase scams the lowest
What is an assumption (not a published figure):
  - the scam rate. Real APP scams are a tiny fraction of payments; here it is raised
    to about 0.6% so a model has enough examples to learn from
  - how often each warning sign appears in scams and in genuine payments

Run:  python src/generate_payments.py        -> data/payments.csv
"""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
N_CUSTOMERS = 12_000
N_PAYMENTS = 120_000          # genuine payments
SCAM_CASES = 500              # each case is 1 or more payments to the same scammer
YEAR = 2025

# share of APP cases by scam type (cases, not value)
SCAM_MIX = {
    "Purchase": 0.70,
    "Impersonation (bank/police)": 0.08,
    "Investment": 0.06,
    "Advance fee": 0.07,
    "Romance": 0.03,
    "Impersonation (other)": 0.04,
    "Invoice and mandate": 0.02,
}
# typical single payment (median, GBP) and number of payments per case
SCAM_AMOUNT = {
    "Purchase": (180, (1, 1)),
    "Impersonation (bank/police)": (3_500, (1, 3)),
    "Investment": (4_500, (1, 4)),
    "Advance fee": (450, (1, 2)),
    "Romance": (1_400, (2, 5)),
    "Impersonation (other)": (900, (1, 2)),
    "Invoice and mandate": (6_000, (1, 1)),
}
AGE_BANDS = ["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]
AGE_SHARE = [0.12, 0.20, 0.19, 0.18, 0.15, 0.16]
# which age bands each scam type tends to target (relative weights)
SCAM_AGE = {
    "Purchase": [1.6, 1.4, 1.1, 0.9, 0.7, 0.5],
    "Impersonation (bank/police)": [0.6, 0.7, 0.8, 1.0, 1.3, 2.2],
    "Investment": [0.5, 0.9, 1.1, 1.3, 1.4, 1.2],
    "Advance fee": [1.5, 1.3, 1.0, 0.9, 0.8, 0.7],
    "Romance": [0.4, 0.7, 1.0, 1.3, 1.5, 1.6],
    "Impersonation (other)": [0.8, 0.9, 1.0, 1.0, 1.2, 1.5],
    "Invoice and mandate": [0.5, 1.0, 1.3, 1.3, 1.1, 0.7],
}
PAYEE_BANKS = ["High street bank", "Digital bank", "Payment institution (EMI)", "Crypto exchange"]


def _customers(rng):
    age = rng.choice(AGE_BANDS, N_CUSTOMERS, p=AGE_SHARE)
    tenure = np.clip(rng.gamma(2.2, 3.5, N_CUSTOMERS), 0.1, 40).round(1)
    typical = np.exp(rng.normal(np.log(85), 0.8, N_CUSTOMERS)).round(2)   # usual payment size
    return pd.DataFrame({
        "customer_id": [f"C{i:05d}" for i in range(N_CUSTOMERS)],
        "age_band": age,
        "tenure_years": tenure,
        "typical_amount": typical,
    })


def _timestamps(rng, n, night_bias=0.0, last_day=365):
    day = rng.integers(0, last_day, n)
    # genuine payments peak in the day and evening
    hours = rng.choice(24, n, p=_hour_profile(night_bias))
    minutes = rng.integers(0, 60, n)
    base = pd.Timestamp(f"{YEAR}-01-01")
    return base + pd.to_timedelta(day, "D") + pd.to_timedelta(hours, "h") + pd.to_timedelta(minutes, "m")


def _hour_profile(night_bias):
    w = np.array([1, .6, .4, .3, .3, .5, 1.5, 3, 4, 5, 5.5, 6, 6.5, 6, 5.5, 5.5, 6, 6.5, 7, 6.5, 5.5, 4, 3, 2], float)
    w[[0, 1, 2, 3, 4, 5, 22, 23]] *= (1 + night_bias)
    return w / w.sum()


def generate(seed=SEED):
    rng = np.random.default_rng(seed)
    cust = _customers(rng)

    # ---- genuine payments ----
    idx = rng.integers(0, N_CUSTOMERS, N_PAYMENTS)
    c = cust.iloc[idx].reset_index(drop=True)
    amount = (c["typical_amount"] * np.exp(rng.normal(0, 0.7, N_PAYMENTS))).round(2)
    big = rng.random(N_PAYMENTS) < 0.015                      # occasional big genuine payment: rent, car, deposit
    amount[big] = (amount[big] * rng.uniform(8, 60, big.sum())).round(2)
    new_payee = rng.random(N_PAYMENTS) < 0.14
    g = pd.DataFrame({
        "customer_id": c["customer_id"],
        "timestamp": _timestamps(rng, N_PAYMENTS),
        "amount_gbp": np.clip(amount, 1, 60_000),
        "new_payee": new_payee,
        "payee_bank_type": rng.choice(PAYEE_BANKS, N_PAYMENTS, p=[0.70, 0.20, 0.08, 0.02]),
        "payee_account_age_days": np.where(new_payee & (rng.random(N_PAYMENTS) < 0.04),
                                           rng.integers(1, 30, N_PAYMENTS),
                                           rng.integers(60, 4000, N_PAYMENTS)),
        "new_device": rng.random(N_PAYMENTS) < 0.03,
        "is_scam": False,
        "scam_type": "Not a scam",
        "case_id": "",
    })
    cop = rng.choice(["Match", "Close match", "No match"], N_PAYMENTS, p=[0.93, 0.05, 0.02])
    g["cop_result"] = np.where(g["new_payee"], cop, "Existing payee")

    # ---- scam payments ----
    rows = []
    types = list(SCAM_MIX)
    for k in range(SCAM_CASES):
        st = rng.choice(types, p=list(SCAM_MIX.values()))
        w = np.array(SCAM_AGE[st]) * np.array(AGE_SHARE)
        band = rng.choice(AGE_BANDS, p=w / w.sum())
        victim = cust[cust["age_band"] == band].sample(1, random_state=int(rng.integers(1e9))).iloc[0]
        med, (lo, hi) = SCAM_AMOUNT[st]
        n_pay = int(rng.integers(lo, hi + 1))
        start = _timestamps(rng, 1, night_bias=0.6, last_day=345)[0]   # leave room for follow-up payments
        payee_age = int(rng.integers(1, 45)) if rng.random() < 0.65 else int(rng.integers(45, 900))
        bank = rng.choice(PAYEE_BANKS, p=[0.30, 0.30, 0.25, 0.15] if st == "Investment" else [0.45, 0.33, 0.20, 0.02])
        # safe-account scams often use an account in the victim's own name, so CoP can show a match
        cop_p = [0.55, 0.25, 0.20] if st != "Impersonation (bank/police)" else [0.70, 0.15, 0.15]
        cop = rng.choice(["Match", "Close match", "No match"], p=cop_p)
        new_dev = rng.random() < (0.25 if st.startswith("Impersonation") else 0.08)
        for j in range(n_pay):
            amt = float(np.exp(rng.normal(np.log(med), 0.6)))
            gap_h = float(rng.exponential(10 if st.startswith("Impersonation") else 72)) if j else 0
            rows.append({
                "customer_id": victim["customer_id"],
                "timestamp": start + pd.Timedelta(hours=gap_h * j),
                "amount_gbp": round(min(max(amt, 5), 60_000), 2),
                "new_payee": j == 0 or rng.random() < 0.3,
                "payee_bank_type": bank,
                "payee_account_age_days": payee_age + int(gap_h * j / 24),
                "new_device": new_dev,
                "is_scam": True,
                "scam_type": st,
                "case_id": f"K{k:04d}",
                "cop_result": cop,
            })
    s = pd.DataFrame(rows)
    s.loc[~s["new_payee"], "cop_result"] = "Existing payee"

    s = s[s["timestamp"] < pd.Timestamp(f"{YEAR + 1}-01-01")]
    df = pd.concat([g, s], ignore_index=True)
    df = df.merge(cust, on="customer_id", how="left")
    df = df.sort_values("timestamp").reset_index(drop=True)
    df.insert(0, "payment_id", [f"P{i:06d}" for i in range(len(df))])

    # ---- features a bank could compute at the moment of payment ----
    df["amount_vs_typical"] = (df["amount_gbp"] / df["typical_amount"]).round(2)
    df["hour"] = df["timestamp"].dt.hour
    df["weekday"] = df["timestamp"].dt.day_name()
    df["month"] = df["timestamp"].dt.month
    df["night_payment"] = df["hour"].isin([0, 1, 2, 3, 4, 5, 23])
    df["scheme"] = np.where(df["amount_gbp"] >= 25_000, "CHAPS", "Faster Payments")
    # number of payments to new payees by the same customer in the 24 hours before this one
    t = df[["customer_id", "timestamp", "new_payee"]].copy()
    t["np"] = t["new_payee"].astype(int)
    t = t.set_index("timestamp")
    roll = t.groupby("customer_id")["np"].rolling("24h").sum().reset_index()
    roll = roll.rename(columns={"np": "new_payee_payments_24h"})
    df = df.merge(roll, on=["customer_id", "timestamp"], how="left")
    df = df.drop_duplicates("payment_id")
    df["new_payee_payments_24h"] = df["new_payee_payments_24h"].fillna(0).astype(int)
    df["vulnerable_flag"] = (df["age_band"] == "65+") & (rng.random(len(df)) < 0.25)

    cols = ["payment_id", "timestamp", "month", "weekday", "hour", "customer_id", "age_band", "tenure_years",
            "typical_amount", "amount_gbp", "amount_vs_typical", "scheme", "new_payee", "cop_result",
            "payee_bank_type", "payee_account_age_days", "new_device", "night_payment",
            "new_payee_payments_24h", "vulnerable_flag", "is_scam", "scam_type", "case_id"]
    return df[cols].reset_index(drop=True)


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "data" / "payments.csv"
    out.parent.mkdir(exist_ok=True)
    d = generate()
    d.to_csv(out, index=False)
    print(f"{len(d):,} payments, {d['is_scam'].sum():,} scam payments ({d['is_scam'].mean():.2%}) -> {out}")
