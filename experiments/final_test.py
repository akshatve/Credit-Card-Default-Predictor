"""Final test on the locked customers, and who the bank should call.

Every choice was made on the development data before running this. The final
model is XGBoost with behaviour features and without demographics.
"""

import numpy as np
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

from src.data import load_data, split_data
from src.evaluation import (
    auc_with_interval,
    bootstrap_interval,
    calibration_table,
    predict_risk,
    save_results,
)
from src.features import all_features, raw_features
from src.models import make_xgboost

# Made-up numbers for the money example, not real bank figures
CALL_COST = 500  # NT$ per call
SHARE_SAVED = 0.10  # share of a defaulter's balance that a call saves

SIMPLE_RULE = "Simple rule: late or not x balance"
MODEL_RULE = "Model: risk x balance"


def predict_test(development, test):
    """Train each model on the development data and predict the test customers."""
    y = development["default"].to_numpy()
    risks = {}

    for name, months in [("1 month", 1), ("3 months", 3), ("4 months", 4), ("6 months", 6)]:
        model = make_xgboost().fit(raw_features(development, months), y)
        risks[name] = predict_risk(model, raw_features(test, months))

    model = make_xgboost().fit(all_features(development, use_demographics=False), y)
    risks["Final model"] = predict_risk(model, all_features(test, use_demographics=False))
    return risks


def auc_gain(y, risk_before, risk_after):
    """Improvement in AUC between two models, with a 95% interval."""

    def gain_for(rows):
        after = roc_auc_score(y[rows], risk_after[rows])
        before = roc_auc_score(y[rows], risk_before[rows])
        return after - before

    everyone = np.arange(len(y))
    return {"gain": gain_for(everyone), "ci": bootstrap_interval(gain_for, len(y))}


def study_not_late(y, risk, late):
    """How well does the model do on customers who aren't late?"""
    y_not_late = y[~late]
    risk_not_late = risk[~late]
    riskiest_first = y_not_late[np.argsort(-risk_not_late)]
    top_fifth = riskiest_first[: len(riskiest_first) // 5]

    return {
        "n": int((~late).sum()),
        "share_of_defaults": y_not_late.sum() / y.sum(),
        **auc_with_interval(y_not_late, risk_not_late),
        "default_rate": riskiest_first.mean(),
        "deciles": [tenth.mean() for tenth in np.array_split(riskiest_first, 10)],
        "caught_in_top_20pct": top_fifth.sum() / riskiest_first.sum(),
    }


def choose_calls(risk, simple_risk, late, balance, cost, saved):
    """Who each policy would call (True or False for every customer)."""
    return {
        "Contact everyone": np.ones(len(risk), bool),
        "Contact everyone who is late": late,
        "Model, risk above 50%": risk > 0.5,
        SIMPLE_RULE: simple_risk * saved * balance > cost,
        MODEL_RULE: risk * saved * balance > cost,
    }


def profit(called, y, balance, cost, saved):
    """Money gained or lost on each customer."""
    return called * (y * saved * balance - cost)


def study_money(y, risk, simple_risk, late, balance):
    """Compare the calling policies, then vary the cost and the saving."""
    calls = choose_calls(risk, simple_risk, late, balance, CALL_COST, SHARE_SAVED)
    profits = {}
    policies = {}
    for name, called in calls.items():
        profits[name] = profit(called, y, balance, CALL_COST, SHARE_SAVED)
        policies[name] = {
            "net_per_customer": profits[name].mean(),
            "contacted": called.mean(),
        }

    worth_calling = (y == 1) & (SHARE_SAVED * balance > CALL_COST)
    perfect_profit = profit(worth_calling, y, balance, CALL_COST, SHARE_SAVED)

    advantage = profits[MODEL_RULE] - profits[SIMPLE_RULE]

    def advantage_for(rows):
        return advantage[rows].mean()

    costs = [100, 250, 500, 1000, 2000]
    savings = [0.02, 0.05, 0.10, 0.20, 0.40]
    grid = []
    for saved in savings:
        row = []
        for cost in costs:
            calls = choose_calls(risk, simple_risk, late, balance, cost, saved)
            model_profit = profit(calls[MODEL_RULE], y, balance, cost, saved)
            simple_profit = profit(calls[SIMPLE_RULE], y, balance, cost, saved)
            row.append(float((model_profit - simple_profit).sum() / len(y)))
        grid.append(row)

    return {
        "cost": CALL_COST,
        "saved": SHARE_SAVED,
        "policies": policies,
        "perfect_foresight": perfect_profit.sum() / len(y),
        "model_minus_simple": advantage.mean(),
        "model_minus_simple_ci": bootstrap_interval(advantage_for, len(y), repeats=2000),
        "grid_costs": costs,
        "grid_saves": savings,
        "grid_gain": grid,
    }


def main():
    development, test = split_data(load_data())
    y = test["default"].to_numpy()
    late = (test["PAY_1"] > 0).to_numpy()
    balance = test["BILL_AMT1"].clip(lower=0).to_numpy(float)

    risks = predict_test(development, test)
    risk = risks["Final model"]

    # The simple rule only knows the average default rate of late and not-late customers
    was_late = development["PAY_1"] > 0
    late_rate = development[was_late]["default"].mean()
    not_late_rate = development[~was_late]["default"].mean()
    simple_risk = np.where(late, late_rate, not_late_rate)

    save_results("final_test", {
        "n_test": len(y),
        "auc": {name: auc_with_interval(y, values) for name, values in risks.items()},
        "gains": {
            "1 -> 3 months": auc_gain(y, risks["1 month"], risks["3 months"]),
            "3 -> 6 months": auc_gain(y, risks["3 months"], risks["6 months"]),
            "4 -> 6 months": auc_gain(y, risks["4 months"], risks["6 months"]),
            "6 months -> final": auc_gain(y, risks["6 months"], risks["Final model"]),
        },
        "pr_auc": average_precision_score(y, risk),
        "brier": brier_score_loss(y, risk),
        "mean_predicted": risk.mean(),
        "actual": y.mean(),
        "calibration": calibration_table(y, risk),
        "not_late": study_not_late(y, risk, late),
        "money": study_money(y, risk, simple_risk, late, balance),
    })


if __name__ == "__main__":
    main()
