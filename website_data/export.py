"""Create the data files used by the website.

docs/data/model.js      the simple model for the "Predict" section
docs/data/customers.js  the locked test customers, with the final model's risk
"""

import json

import numpy as np
from sklearn.metrics import roc_auc_score

from src.data import MONTHS, PROJECT_FOLDER, load_data, split_data
from src.evaluation import cross_val_risk, predict_risk
from src.features import all_features
from src.models import make_xgboost
from website_data.simple_model import DIRECTIONS, make_simple_model, website_features

WEBSITE_FOLDER = PROJECT_FOLDER / "docs" / "data"
START_RATE = 0.22  # the same as base_score in the simple model


def model_to_curves(model, X):
    """Turn the trees into one step curve per input.

    Each tree has one split: customers below the cut get one value, and the rest
    get another. Adding up all the trees for an input gives its curve.
    """
    first_value = {name: 0.0 for name in DIRECTIONS}
    jumps = {name: {} for name in DIRECTIONS}
    baseline = float(np.log(START_RATE / (1 - START_RATE)))

    trees = model.get_booster().trees_to_dataframe()
    for _, tree in trees.groupby("Tree"):
        split = tree.iloc[0]
        values = tree.set_index("ID")["Gain"]  # for end points, "Gain" is the value

        if split["Feature"] == "Leaf":  # a tree without a split
            baseline += split["Gain"]
            continue

        name = split["Feature"]
        cut = split["Split"]
        value_below = values[split["Yes"]]
        value_above = values[split["No"]]
        first_value[name] += value_below
        jumps[name][cut] = jumps[name].get(cut, 0) + value_above - value_below

    curves = {}
    for name in DIRECTIONS:
        cuts = sorted(jumps[name])
        values = first_value[name] + np.cumsum([0] + [jumps[name][cut] for cut in cuts])

        # Subtract the average, so 0 means "same as an average customer"
        average = values[np.searchsorted(cuts, X[name].to_numpy(), side="right")].mean()
        baseline += average
        curves[name] = {
            "cuts": [float(cut) for cut in cuts],
            "values": [round(float(value - average), 6) for value in values],
        }

    return baseline, curves


def export_simple_model(development):
    X = website_features(development)
    y = development["default"].to_numpy()

    auc = roc_auc_score(y, cross_val_risk(make_simple_model, X, y))
    model = make_simple_model().fit(X, y)
    baseline, curves = model_to_curves(model, X)
    percentiles = np.quantile(predict_risk(model, X), np.linspace(0, 1, 101))

    output = {
        "intercept": round(float(baseline), 6),
        "average": float(y.mean()),
        "cvAuc": round(float(auc), 3),
        "percentiles": [round(float(value), 4) for value in percentiles],
        "curves": curves,
    }
    text = "// Created by website_data/export.py\nconst MODEL = " + json.dumps(output) + ";\n"
    (WEBSITE_FOLDER / "model.js").write_text(text)
    print("Simple model AUC:", output["cvAuc"])

    # Save some predictions, so check_website.mjs can test the JavaScript
    sample = X.sample(2000, random_state=1)
    expected = {"rows": sample.to_dict("records"), "p": predict_risk(model, sample).tolist()}
    (PROJECT_FOLDER / "website_data" / "expected_risks.json").write_text(json.dumps(expected))


def export_customers(development, test):
    # The same final model as experiments/final_test.py
    model = make_xgboost()
    model.fit(all_features(development, use_demographics=False), development["default"].to_numpy())
    risk = predict_risk(model, all_features(test, use_demographics=False))

    # One digit per month, September first:
    # 0 = paid in full, 1 = paid part, 2 = one month late, 3 = two months late, ...
    status = test[[f"PAY_{month}" for month in MONTHS]].to_numpy() + 1
    status = np.clip(status, 0, 9)

    output = {
        "limit": test["LIMIT_BAL"].astype(int).tolist(),
        "balance": test["BILL_AMT1"].clip(lower=0).astype(int).tolist(),
        "payment": test["PAY_AMT1"].astype(int).tolist(),
        "status": ["".join(map(str, row)) for row in status],
        "risk": [round(float(value), 4) for value in risk],
        "defaulted": "".join(map(str, test["default"])),
    }
    text = (
        "// Created by website_data/export.py. Data: Yeh (2009), UCI, CC BY 4.0\n"
        "const CUSTOMERS = " + json.dumps(output, separators=(",", ":")) + ";\n"
    )
    (WEBSITE_FOLDER / "customers.js").write_text(text)
    print("Customers saved:", len(test))


def main():
    development, test = split_data(load_data())
    export_simple_model(development)
    export_customers(development, test)


if __name__ == "__main__":
    main()
