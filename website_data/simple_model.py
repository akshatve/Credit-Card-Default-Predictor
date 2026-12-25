"""The small model behind the "Predict" section of the website.

Every tree has only one split, so a prediction is a simple sum with one part per
input. That lets the website show exactly how much each input adds to the risk.
"""

import numpy as np
import pandas as pd

from src.models import make_xgboost

# How each input may affect risk:
# 1 = risk can only go up, -1 = risk can only go down, 0 = no rule
DIRECTIONS = {
    "limit": -1,
    "balance": 0,
    "usage": 1,
    "payment": -1,
    "latest": 0,
    "earlier_late": 1,
    "since_late": -1,
}


def website_features(df):
    """The inputs a visitor can change on the website."""
    status = df["PAY_1"].to_numpy()
    earlier_months = df[[f"PAY_{month}" for month in range(2, 7)]].to_numpy()
    was_late = earlier_months > 0
    balance = df["BILL_AMT1"].clip(lower=0)

    features = pd.DataFrame()
    features["limit"] = df["LIMIT_BAL"].astype(float)
    features["balance"] = balance.astype(float)
    features["usage"] = balance / df["LIMIT_BAL"]
    features["payment"] = df["PAY_AMT1"].astype(float)

    # 0 = paid in full, 1 = paid part, 2 = one month late, 3 = two or more months late
    features["latest"] = np.select([status < 0, status == 0, status == 1], [0.0, 1.0, 2.0], 3.0)

    # Number of late months before this one, and how long ago the last one was (6 = never)
    features["earlier_late"] = was_late.sum(axis=1).astype(float)
    months_ago = was_late.argmax(axis=1) + 1
    features["since_late"] = np.where(was_late.any(axis=1), months_ago, 6).astype(float)

    return features


def make_simple_model():
    return make_xgboost(
        max_depth=1,
        n_estimators=500,
        learning_rate=0.08,
        colsample_bytree=1.0,
        base_score=0.22,
        monotone_constraints=tuple(DIRECTIONS.values()),
    )
