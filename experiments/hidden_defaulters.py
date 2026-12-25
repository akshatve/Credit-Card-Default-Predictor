"""Question: can we find people who will default but aren't late right now?"""

import numpy as np
from sklearn.metrics import roc_auc_score

from src.data import load_data, split_data
from src.evaluation import cross_val_risk, save_results
from src.features import all_features
from src.models import make_xgboost

PROFILE_COLUMNS = [
    "LIMIT_BAL",
    "utilisation_now",
    "months_late",
    "months_since_late",
    "pay_ratio_mean",
    "months_paid_nothing",
    "paid_total_vs_limit",
]


def average_risk(make_model, X, y):
    """Average three rounds of cross-validation to get steadier predictions."""
    return np.mean([cross_val_risk(make_model, X, y, seed=seed) for seed in range(3)], axis=0)


def make_specialist():
    return make_xgboost(max_depth=3)


def main():
    development, _ = split_data(load_data())
    X = all_features(development)
    y = development["default"].to_numpy()
    not_late = (development["PAY_1"] <= 0).to_numpy()

    # A general model trained on everyone
    risk = average_risk(make_xgboost, X, y)

    # A specialist model trained only on customers who aren't late
    X_not_late = X[not_late].reset_index(drop=True)
    y_not_late = y[not_late]
    specialist_risk = average_risk(make_specialist, X_not_late, y_not_late)

    # Rank the not-late customers from riskiest to safest
    general_risk = risk[not_late]
    ranking = general_risk.argsort()[::-1]
    n = len(ranking)
    riskiest_tenth = ranking[: n // 10]
    riskiest_fifth = ranking[: n // 5]
    safest_half = ranking[n // 2 :]
    tenths = np.array_split(np.argsort(-general_risk), 10)

    save_results("hidden_defaulters", {
        "n_not_late": int(not_late.sum()),
        "not_late_default_rate": y_not_late.mean(),
        "late_default_rate": y[~not_late].mean(),
        "auc_everyone": roc_auc_score(y, risk),
        "auc_late_only": roc_auc_score(y[~not_late], risk[~not_late]),
        "auc_not_late_general_model": roc_auc_score(y_not_late, general_risk),
        "auc_not_late_specialist": roc_auc_score(y_not_late, specialist_risk),
        "decile_default_rates": [y_not_late[tenth].mean() for tenth in tenths],
        "share_of_hidden_defaults_in_top_20pct": y_not_late[riskiest_fifth].sum() / y_not_late.sum(),
        "profile_riskiest_10pct": X_not_late.iloc[riskiest_tenth][PROFILE_COLUMNS].median().to_dict(),
        "profile_safest_half": X_not_late.iloc[safest_half][PROFILE_COLUMNS].median().to_dict(),
    })


if __name__ == "__main__":
    main()
