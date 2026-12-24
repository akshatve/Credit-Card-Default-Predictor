"""Shared data loading, features, models and metrics."""
import json
import os
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, train_test_split
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
URL = "https://archive.ics.uci.edu/static/public/350/default+of+credit+card+clients.zip"
SEED = 42
THREADS = int(os.environ.get("THREADS", 2))
MONTHS = range(1, 7)  # 1 = September 2005 (latest), 6 = April 2005 (oldest)
DEMOGRAPHICS = ["SEX", "EDUCATION", "MARRIAGE", "AGE"]


def load():
    """UCI data, cleaned. PAY_0 is renamed PAY_1 so every month lines up."""
    path = ROOT / "data" / "default of credit card clients.xls"
    if not path.exists():
        archive = ROOT / "data" / "uci.zip"
        if not archive.exists():
            print("Downloading data from UCI...")
            urllib.request.urlretrieve(URL, archive)
        with zipfile.ZipFile(archive) as z:
            path.write_bytes(z.read(path.name))
    df = pd.read_excel(path, header=1).rename(
        columns={"PAY_0": "PAY_1", "default payment next month": "default"}
    )
    # Identical customers could land on both sides of a split, so drop them.
    df = df.drop(columns="ID").drop_duplicates().reset_index(drop=True)
    df["EDUCATION"] = df["EDUCATION"].replace({0: 4, 5: 4, 6: 4})
    df["MARRIAGE"] = df["MARRIAGE"].replace({0: 3})
    return df


def split(df):
    """80% development, 20% locked test. Test is only used by 6_final_test.py."""
    dev, test = train_test_split(
        df, test_size=0.2, random_state=SEED, stratify=df["default"]
    )
    return dev.reset_index(drop=True), test.reset_index(drop=True)


def raw_columns(months=6, demographics=True):
    cols = ["LIMIT_BAL"] + (DEMOGRAPHICS if demographics else [])
    for m in range(1, months + 1):
        cols += [f"PAY_{m}", f"BILL_AMT{m}", f"PAY_AMT{m}"]
    return cols


def behaviour_features(df):
    """Features describing how a customer moves, not just where they are.

    A payment made in month m settles the statement from the month before
    (m + 1 in this numbering), so ratios compare PAY_AMT[m] to BILL_AMT[m+1].
    """
    status = df[[f"PAY_{m}" for m in MONTHS]].to_numpy()
    bill = df[[f"BILL_AMT{m}" for m in MONTHS]].to_numpy(float)
    paid = df[[f"PAY_AMT{m}" for m in MONTHS]].to_numpy(float)
    limit = df["LIMIT_BAL"].to_numpy(float)
    late, out = status > 0, {}
    out["months_late"] = late.sum(1)
    out["worst_status"] = status.max(1)
    out["status_change"] = status[:, 0] - status[:, 1:].mean(1)
    out["months_since_late"] = np.where(late.any(1), late.argmax(1), 6)
    util = bill / limit[:, None]
    out["utilisation_now"] = util[:, 0]
    out["utilisation_max"] = util.max(1)
    out["utilisation_trend"] = util[:, 0] - util[:, 3:].mean(1)
    previous = bill[:, 1:]
    ratio = np.where(previous > 0, paid[:, :5] / np.where(previous > 0, previous, 1), 1)
    ratio = ratio.clip(0, 2)
    out["pay_ratio_now"] = ratio[:, 0]
    out["pay_ratio_mean"] = ratio.mean(1)
    out["pay_ratio_worst"] = ratio.min(1)
    out["months_paid_nothing"] = ((paid[:, :5] == 0) & (previous > 0)).sum(1)
    spend = bill[:, :5] - previous + paid[:, :5]  # implied new charges
    out["spend_now_vs_limit"] = spend[:, 0] / limit
    out["spend_change"] = (spend[:, 0] - spend[:, 1:].mean(1)) / limit
    out["paid_total_vs_limit"] = paid.sum(1) / limit
    out["free_credit"] = limit - bill[:, 0]
    return pd.DataFrame(out, index=df.index)


def full_features(df, demographics=True):
    return pd.concat(
        [df[raw_columns(6, demographics)], behaviour_features(df)], axis=1
    )


def xgb(**overrides):
    """No class weights on purpose: they wreck the predicted probabilities."""
    params = dict(
        n_estimators=300, max_depth=4, learning_rate=0.04, subsample=0.8,
        colsample_bytree=0.6, min_child_weight=10, reg_lambda=5,
        eval_metric="logloss", random_state=SEED, n_jobs=THREADS,
    )
    return XGBClassifier(**{**params, **overrides})


def out_of_fold(make_model, X, y, folds=5, seed=SEED):
    p = np.zeros(len(y))
    for tr, va in StratifiedKFold(folds, shuffle=True, random_state=seed).split(X, y):
        p[va] = make_model().fit(X.iloc[tr], y[tr]).predict_proba(X.iloc[va])[:, 1]
    return p


def bootstrap(fn, n, repeats=1000, seed=0):
    """Percentile 95% interval for fn(row_indices)."""
    rng = np.random.default_rng(seed)
    vals = [fn(rng.integers(0, n, n)) for _ in range(repeats)]
    return [float(v) for v in np.percentile(vals, [2.5, 97.5])]


def auc_ci(y, p):
    return {"auc": float(roc_auc_score(y, p)),
            "ci": bootstrap(lambda i: roc_auc_score(y[i], p[i]), len(y))}


def save(name, obj):
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"{name}.json").write_text(json.dumps(obj, indent=2, default=float))
    print(f"[{name}]\n" + json.dumps(obj, indent=1, default=float))
