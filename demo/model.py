"""Small additive model for the browser demo.

Trees of depth 1 make the model a sum of one curve per input, so the page can
show exactly how much each input adds. Uses only what a visitor can type in.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from common import xgb

# +1: risk may only rise with the input, -1: only fall, 0: free
FEATURES = {"limit": -1, "balance": 0, "usage": 1, "payment": -1, "latest": 0,
            "earlier_late": 1, "since_late": -1}


def demo_features(df):
    s = df["PAY_1"].to_numpy()
    earlier = df[[f"PAY_{m}" for m in range(2, 7)]].to_numpy() > 0
    return pd.DataFrame({
        "limit": df["LIMIT_BAL"].astype(float),
        "balance": df["BILL_AMT1"].clip(lower=0).astype(float),
        "usage": (df["BILL_AMT1"].clip(lower=0) / df["LIMIT_BAL"]).astype(float),
        "payment": df["PAY_AMT1"].astype(float),
        # 0 paid in full, 1 paid part, 2 one month late, 3 two or more months late
        "latest": np.select([s < 0, s == 0, s == 1], [0, 1, 2], 3).astype(float),
        "earlier_late": earlier.sum(1).astype(float),
        # months since the last late month before the latest one; 6 = none
        "since_late": np.where(earlier.any(1), earlier.argmax(1) + 1, 6).astype(float),
    })


def demo_model(depth=1, trees=500):
    return xgb(max_depth=depth, n_estimators=trees, learning_rate=0.08, colsample_bytree=1.0,
               base_score=0.22, monotone_constraints=tuple(FEATURES.values()))
