"""Question: what drives the predictions, and can we trust the probabilities?"""

import numpy as np
import xgboost
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold

from src.data import RANDOM_SEED, load_data, split_data
from src.evaluation import calibration_table, cross_val_risk, save_results
from src.features import all_features
from src.models import make_xgboost


def shap_values(X, y):
    """How much each feature moved each customer's prediction (SHAP values)."""
    values = np.zeros(X.shape)
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)

    for train_rows, test_rows in folds.split(X, y):
        model = make_xgboost().fit(X.iloc[train_rows], y[train_rows])
        test_data = xgboost.DMatrix(X.iloc[test_rows])
        contributions = model.get_booster().predict(test_data, pred_contribs=True)
        values[test_rows] = contributions[:, :-1]  # the last column is the baseline

    return values


def rank_features(names, values):
    """Average size of each feature's effect, largest first."""
    effects = zip(names, np.abs(values).mean(axis=0))
    return sorted(effects, key=lambda item: item[1], reverse=True)


def check_calibration(X, y, class_weight):
    """Test the probabilities with a given weight on the default class."""

    def make_model():
        return make_xgboost(scale_pos_weight=class_weight)

    risk = cross_val_risk(make_model, X, y)
    return {
        "auc": roc_auc_score(y, risk),
        "brier": brier_score_loss(y, risk),
        "mean_predicted": risk.mean(),
        "bins": calibration_table(y, risk),
    }


def main():
    development, _ = split_data(load_data())
    X = all_features(development)
    y = development["default"].to_numpy()
    not_late = (development["PAY_1"] <= 0).to_numpy()

    values = shap_values(X, y)
    balanced_weight = (y == 0).sum() / (y == 1).sum()

    save_results("explain_model", {
        "shap": dict(rank_features(X.columns, values)),
        "shap_not_late": dict(rank_features(X.columns, values[not_late])[:12]),
        "actual_rate": y.mean(),
        "calibration": {
            "Class-weighted": check_calibration(X, y, balanced_weight),
            "Unweighted": check_calibration(X, y, 1),
        },
    })


if __name__ == "__main__":
    main()
