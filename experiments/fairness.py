"""Question: does the model need demographics, and who is wrongly flagged?"""

import numpy as np
from sklearn.metrics import roc_auc_score

from src.data import load_data, split_data
from src.evaluation import cross_val_risk, save_results
from src.features import all_features
from src.models import make_xgboost


def make_groups(df):
    return {
        "Women": df["SEX"] == 2,
        "Men": df["SEX"] == 1,
        "Under 30": df["AGE"] < 30,
        "30 to 49": df["AGE"].between(30, 49),
        "50 and over": df["AGE"] >= 50,
        "Graduate school": df["EDUCATION"] == 1,
        "University": df["EDUCATION"] == 2,
        "High school": df["EDUCATION"] == 3,
    }


def describe_groups(groups, y, risk):
    """Flag the riskiest 20% of customers, then compare the groups."""
    flagged = risk >= np.quantile(risk, 0.8)
    results = {}

    for name, members in groups.items():
        members = members.to_numpy()
        results[name] = {
            "n": int(members.sum()),
            "default_rate": y[members].mean(),
            "mean_predicted": risk[members].mean(),
            "wrongly_flagged": flagged[members & (y == 0)].mean(),
            "caught": flagged[members & (y == 1)].mean(),
        }

    return results


def main():
    development, _ = split_data(load_data())
    y = development["default"].to_numpy()
    groups = make_groups(development)

    aucs = {}
    group_results = {}

    for name, use_demographics in [("with", True), ("without", False)]:
        X = all_features(development, use_demographics)
        risks = [cross_val_risk(make_xgboost, X, y, seed=seed) for seed in range(3)]
        aucs[name] = np.array([roc_auc_score(y, risk) for risk in risks])
        group_results[name] = describe_groups(groups, y, np.mean(risks, axis=0))

    save_results("fairness", {
        "auc_with": aucs["with"].mean(),
        "auc_without": aucs["without"].mean(),
        "auc_gain_from_demographics_by_seed": list(aucs["with"] - aucs["without"]),
        "groups": group_results,
    })


if __name__ == "__main__":
    main()
