"""Question: how many months of history matter, and does a complex model help?"""

import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold

from src.data import RANDOM_SEED, load_data, split_data
from src.evaluation import predict_risk, save_results
from src.features import all_features, raw_features
from src.models import make_careful_logistic, make_simple_logistic, make_xgboost


def score_each_fold(make_model, X, y, folds):
    """Train and test the model once per fold. Returns one AUC per fold."""
    scores = []
    for train_rows, test_rows in folds:
        model = make_model()
        model.fit(X.iloc[train_rows], y[train_rows])
        risk = predict_risk(model, X.iloc[test_rows])
        scores.append(roc_auc_score(y[test_rows], risk))
    return np.array(scores)


def compare(scores_before, scores_after):
    """Average gain between two sets of fold scores, with a 95% interval.

    The folds share training data, so a normal interval would be too narrow.
    The Nadeau-Bengio correction (the 0.25 = test size / training size) fixes that.
    """
    gains = scores_after - scores_before
    t_value = 2.145  # 95% interval with 15 folds
    margin = t_value * np.sqrt(gains.var(ddof=1) * (1 / len(gains) + 0.25))
    return {"gain": gains.mean(), "ci": [gains.mean() - margin, gains.mean() + margin]}


def average_scores(scores_by_name):
    return {
        name: {"auc": scores.mean(), "sd": scores.std()}
        for name, scores in scores_by_name.items()
    }


def learning_curve(X, y, folds):
    """How much does the model improve with more customers to learn from?"""
    random = np.random.default_rng(RANDOM_SEED)
    curve = []

    for size in [500, 1000, 2000, 4000, 8000, 12000, 19000]:
        scores = []
        for train_rows, test_rows in folds[:10]:
            sample = random.choice(train_rows, min(size, len(train_rows)), replace=False)
            model = make_xgboost().fit(X.iloc[sample], y[sample])
            risk = predict_risk(model, X.iloc[test_rows])
            scores.append(roc_auc_score(y[test_rows], risk))
        curve.append({"n": size, "auc": np.mean(scores), "sd": np.std(scores)})

    return curve


def main():
    development, _ = split_data(load_data())
    y = development["default"].to_numpy()

    splitter = RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=RANDOM_SEED)
    folds = list(splitter.split(development, y))

    # Part 1: add one month of history at a time, then the behaviour features
    feature_sets = {"1 month": raw_features(development, months=1)}
    for months in range(2, 7):
        feature_sets[f"{months} months"] = raw_features(development, months=months)
    feature_sets["6 months + behaviour"] = all_features(development)

    scores = {}
    for name, X in feature_sets.items():
        scores[name] = score_each_fold(make_xgboost, X, y, folds)

    comparisons = [
        ("1 month", "2 months"),
        ("2 months", "3 months"),
        ("3 months", "4 months"),
        ("4 months", "5 months"),
        ("5 months", "6 months"),
        ("6 months", "6 months + behaviour"),
        ("1 month", "6 months"),
        ("3 months", "6 months"),
    ]
    steps = {}
    for before, after in comparisons:
        steps[f"{before} -> {after}"] = compare(scores[before], scores[after])

    # Part 2: compare simple and complex models on the same six months
    six_months = feature_sets["6 months"]
    latest_status = development["PAY_1"].to_numpy()

    def careful_logistic():
        return make_careful_logistic(six_months.columns)

    model_scores = {
        "Latest status only": np.array(
            [roc_auc_score(y[test_rows], latest_status[test_rows]) for _, test_rows in folds]
        ),
        "Logistic, raw inputs": score_each_fold(make_simple_logistic, six_months, y, folds),
        "Logistic, careful inputs": score_each_fold(careful_logistic, six_months, y, folds),
        "XGBoost, raw inputs": scores["6 months"],
        "XGBoost + behaviour": scores["6 months + behaviour"],
    }

    save_results("history", {
        "windows": average_scores(scores),
        "steps": steps,
        "models": average_scores(model_scores),
        "careful_logistic_vs_xgb": compare(
            model_scores["Logistic, careful inputs"], model_scores["XGBoost, raw inputs"]
        ),
        "learning_curve": learning_curve(feature_sets["6 months + behaviour"], y, folds),
    })


if __name__ == "__main__":
    main()
