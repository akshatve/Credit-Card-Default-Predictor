"""What drives predictions (SHAP), and can the probabilities be trusted?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import xgboost
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from common import SEED, full_features, load, out_of_fold, save, split, xgb

dev, _ = split(load())
y, X = dev.default.to_numpy(), full_features(dev)
shap = np.zeros(X.shape)
for tr, va in StratifiedKFold(5, shuffle=True, random_state=SEED).split(X, y):
    m = xgb().fit(X.iloc[tr], y[tr])
    shap[va] = m.get_booster().predict(xgboost.DMatrix(X.iloc[va]), pred_contribs=True)[:, :-1]
importance = dict(sorted(zip(X.columns, np.abs(shap).mean(0)), key=lambda t: -t[1]))
hidden = (dev.PAY_1 <= 0).to_numpy()
hidden_importance = dict(sorted(zip(X.columns, np.abs(shap[hidden]).mean(0)), key=lambda t: -t[1])[:12])


def reliability(p):
    return [{"predicted": p[c].mean(), "actual": y[c].mean()}
            for c in np.array_split(np.argsort(p), 10)]


out = {}
weight = (y == 0).sum() / (y == 1).sum()
for name, w in {"Class-weighted": weight, "Unweighted": 1}.items():
    p = out_of_fold(lambda: xgb(scale_pos_weight=w), X, y)
    out[name] = {"auc": roc_auc_score(y, p), "brier": brier_score_loss(y, p),
                 "mean_predicted": p.mean(), "bins": reliability(p)}
save("4_explain", {"shap": importance, "shap_not_late": hidden_importance,
                   "actual_rate": y.mean(), "calibration": out})
