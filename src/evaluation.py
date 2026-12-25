"""Functions for testing models and saving results."""

import json

import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

from src.data import PROJECT_FOLDER, RANDOM_SEED

RESULTS_FOLDER = PROJECT_FOLDER / "results"


def predict_risk(model, X):
    """Predicted probability of default for each customer."""
    return model.predict_proba(X)[:, 1]


def cross_val_risk(make_model, X, y, seed=RANDOM_SEED):
    """Predict every customer using a model that wasn't trained on them."""
    risk = np.zeros(len(y))
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)

    for train_rows, test_rows in folds.split(X, y):
        model = make_model()
        model.fit(X.iloc[train_rows], y[train_rows])
        risk[test_rows] = predict_risk(model, X.iloc[test_rows])

    return risk


def bootstrap_interval(calculate, n_customers, repeats=1000):
    """95% interval, found by resampling customers and recalculating.

    `calculate` takes a list of row numbers and returns one number.
    """
    random = np.random.default_rng(0)
    values = []

    for _ in range(repeats):
        rows = random.integers(0, n_customers, n_customers)
        values.append(calculate(rows))

    low, high = np.percentile(values, [2.5, 97.5])
    return [float(low), float(high)]


def auc_with_interval(y, risk):
    """ROC-AUC and its 95% interval."""

    def auc_for(rows):
        return roc_auc_score(y[rows], risk[rows])

    return {"auc": float(roc_auc_score(y, risk)), "ci": bootstrap_interval(auc_for, len(y))}


def calibration_table(y, risk):
    """Compare predicted and actual default rates in ten groups, low to high risk."""
    table = []
    for group in np.array_split(np.argsort(risk), 10):
        table.append({"predicted": risk[group].mean(), "actual": y[group].mean()})
    return table


def save_results(name, results):
    """Save results to results/<name>.json and print them."""
    text = json.dumps(results, indent=2, default=float)
    RESULTS_FOLDER.mkdir(exist_ok=True)
    (RESULTS_FOLDER / f"{name}.json").write_text(text)
    print(name)
    print(text)
