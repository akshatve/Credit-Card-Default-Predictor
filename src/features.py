"""Build the inputs for the models."""

import numpy as np
import pandas as pd

from src.data import MONTHS

DEMOGRAPHICS = ["SEX", "EDUCATION", "MARRIAGE", "AGE"]


def raw_features(df, months=6, use_demographics=True):
    """Original columns, using only the latest few months of history."""
    columns = ["LIMIT_BAL"]

    if use_demographics:
        columns += DEMOGRAPHICS

    for month in range(1, months + 1):
        columns += [f"PAY_{month}", f"BILL_AMT{month}", f"PAY_AMT{month}"]

    return df[columns]


def behaviour_features(df):
    """New features that describe how each customer behaves over time."""
    # Each table has one row per customer and one column per month, latest first.
    status = df[[f"PAY_{month}" for month in MONTHS]].to_numpy()
    bills = df[[f"BILL_AMT{month}" for month in MONTHS]].to_numpy(float)
    payments = df[[f"PAY_AMT{month}" for month in MONTHS]].to_numpy(float)
    limit = df["LIMIT_BAL"].to_numpy(float)

    features = pd.DataFrame(index=df.index)

    # Late payments
    is_late = status > 0
    ever_late = is_late.any(axis=1)
    features["months_late"] = is_late.sum(axis=1)
    features["worst_status"] = status.max(axis=1)
    features["status_change"] = status[:, 0] - status[:, 1:].mean(axis=1)
    features["months_since_late"] = np.where(ever_late, is_late.argmax(axis=1), 6)

    # How much of the credit limit is used
    utilisation = bills / limit[:, None]
    features["utilisation_now"] = utilisation[:, 0]
    features["utilisation_max"] = utilisation.max(axis=1)
    features["utilisation_trend"] = utilisation[:, 0] - utilisation[:, 3:].mean(axis=1)

    # Share of each bill that was paid. A payment settles the bill from the
    # month before, so September's payment is compared with August's bill.
    previous_bills = bills[:, 1:]
    recent_payments = payments[:, :5]
    has_bill = previous_bills > 0
    safe_bills = np.where(has_bill, previous_bills, 1)  # avoids dividing by zero
    share_paid = np.where(has_bill, recent_payments / safe_bills, 1)
    share_paid = share_paid.clip(0, 2)
    features["pay_ratio_now"] = share_paid[:, 0]
    features["pay_ratio_mean"] = share_paid.mean(axis=1)
    features["pay_ratio_worst"] = share_paid.min(axis=1)
    features["months_paid_nothing"] = ((recent_payments == 0) & has_bill).sum(axis=1)

    # New spending = change in the bill + what was paid off
    spending = bills[:, :5] - previous_bills + recent_payments
    average_spending = spending[:, 1:].mean(axis=1)
    features["spend_now_vs_limit"] = spending[:, 0] / limit
    features["spend_change"] = (spending[:, 0] - average_spending) / limit

    features["paid_total_vs_limit"] = payments.sum(axis=1) / limit
    features["free_credit"] = limit - bills[:, 0]

    return features


def all_features(df, use_demographics=True):
    """Six months of original columns plus the behaviour features."""
    raw = raw_features(df, months=6, use_demographics=use_demographics)
    return pd.concat([raw, behaviour_features(df)], axis=1)
