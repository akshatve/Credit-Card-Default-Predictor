"""The models used in the project."""

import os

import numpy as np
from sklearn.compose import make_column_transformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

from src.data import MONTHS, RANDOM_SEED

THREADS = int(os.environ.get("THREADS", 2))

CATEGORY_COLUMNS = [f"PAY_{month}" for month in MONTHS] + ["SEX", "EDUCATION", "MARRIAGE"]


def make_xgboost(**changes):
    """The main model. Pass settings to change them, e.g. max_depth=3.

    There are no class weights on purpose, because they make the predicted
    probabilities too high (see experiments/explain_model.py).
    """
    settings = {
        "n_estimators": 300,
        "max_depth": 4,
        "learning_rate": 0.04,
        "subsample": 0.8,
        "colsample_bytree": 0.6,
        "min_child_weight": 10,
        "reg_lambda": 5,
        "eval_metric": "logloss",
        "random_state": RANDOM_SEED,
        "n_jobs": THREADS,
    }
    settings.update(changes)
    return XGBClassifier(**settings)


def make_simple_logistic():
    """Logistic regression with scaled columns and nothing else."""
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))


def signed_log(values):
    """Shrink large amounts while keeping the sign, since bills can be negative."""
    return np.sign(values) * np.log1p(np.abs(values))


def make_careful_logistic(columns):
    """Logistic regression with categories as categories and logs of money."""
    money_columns = [name for name in columns if name not in CATEGORY_COLUMNS]

    prepare_categories = OneHotEncoder(handle_unknown="ignore", min_frequency=30)
    prepare_money = make_pipeline(FunctionTransformer(signed_log), StandardScaler())

    prepare = make_column_transformer(
        (prepare_categories, CATEGORY_COLUMNS),
        (prepare_money, money_columns),
    )
    return make_pipeline(prepare, LogisticRegression(C=0.1, max_iter=2000))
