"""Locked test set, scored once. Model choices were all made on development data.

Final model: XGBoost + behaviour features, no demographics, no class weights.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from common import auc_ci, bootstrap, full_features, load, raw_columns, save, split, xgb

dev, test = split(load())
y0, y = dev.default.to_numpy(), test.default.to_numpy()


def fit_predict(make):
    return xgb().fit(make(dev), y0).predict_proba(make(test))[:, 1]


final = lambda d: full_features(d, demographics=False)
preds = {
    "1 month": fit_predict(lambda d: d[raw_columns(1)]),
    "3 months": fit_predict(lambda d: d[raw_columns(3)]),
    "4 months": fit_predict(lambda d: d[raw_columns(4)]),
    "6 months": fit_predict(lambda d: d[raw_columns(6)]),
    "Final model": fit_predict(final),
}
p = preds["Final model"]


def gain(a, b):
    f = lambda i: roc_auc_score(y[i], preds[b][i]) - roc_auc_score(y[i], preds[a][i])
    return {"gain": f(np.arange(len(y))), "ci": bootstrap(f, len(y))}


late = (test.PAY_1 > 0).to_numpy()
hidden_order = np.argsort(-p[~late])
yh = y[~late][hidden_order]

# --- Money: who should the bank contact? Assumptions are illustrative. ---
balance = test.BILL_AMT1.clip(lower=0).to_numpy(float)
dev_late = (dev.PAY_1 > 0).to_numpy()
simple_p = np.where(late, y0[dev_late].mean(), y0[~dev_late].mean())


def profit_each(contact, cost, saved):
    return contact * (y * saved * balance - cost)


def policies(cost, saved):
    return {
        "Contact everyone": np.ones(len(y), bool),
        "Contact everyone who is late": late,
        "Model, risk above 50%": p > 0.5,
        "Simple rule: late or not x balance": simple_p * saved * balance > cost,
        "Model: risk x balance": p * saved * balance > cost,
    }


COST, SAVED = 500, 0.10
base = {k: profit_each(c, COST, SAVED) for k, c in policies(COST, SAVED).items()}
perfect = profit_each((y == 1) & (SAVED * balance > COST), COST, SAVED).sum()
a, b = base["Model: risk x balance"], base["Simple rule: late or not x balance"]
costs, saves = [100, 250, 500, 1000, 2000], [0.02, 0.05, 0.10, 0.20, 0.40]
grid = []
for s in saves:
    row = []
    for c in costs:
        q = policies(c, s)
        row.append(float((profit_each(q["Model: risk x balance"], c, s)
                          - profit_each(q["Simple rule: late or not x balance"], c, s)).sum() / len(y)))
    grid.append(row)

save("6_final", {
    "n_test": len(y),
    "auc": {k: auc_ci(y, v) for k, v in preds.items()},
    "gains": {"1 -> 3 months": gain("1 month", "3 months"), "3 -> 6 months": gain("3 months", "6 months"),
              "4 -> 6 months": gain("4 months", "6 months"), "6 months -> final": gain("6 months", "Final model")},
    "pr_auc": average_precision_score(y, p), "brier": brier_score_loss(y, p),
    "mean_predicted": p.mean(), "actual": y.mean(),
    "calibration": [{"predicted": p[c].mean(), "actual": y[c].mean()} for c in np.array_split(np.argsort(p), 10)],
    "not_late": {"n": int((~late).sum()), "share_of_defaults": y[~late].sum() / y.sum(),
                 **auc_ci(y[~late], p[~late]), "default_rate": yh.mean(),
                 "deciles": [c.mean() for c in np.array_split(yh, 10)],
                 "caught_in_top_20pct": yh[: len(yh) // 5].sum() / yh.sum()},
    "money": {"cost": COST, "saved": SAVED,
              "policies": {k: {"net_per_customer": v.mean(), "contacted": policies(COST, SAVED)[k].mean()} for k, v in base.items()},
              "perfect_foresight": perfect / len(y),
              "model_minus_simple": (a - b).mean(), "model_minus_simple_ci": bootstrap(lambda i: (a - b)[i].mean(), len(y), 2000),
              "grid_costs": costs, "grid_saves": saves, "grid_gain": grid},
})
