"""How many months matter, do features help, and are we at the data's ceiling?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, FunctionTransformer
from sklearn.compose import make_column_transformer
from common import SEED, full_features, load, raw_columns, save, split, xgb

dev, _ = split(load())
y = dev.default.to_numpy()
sets = {f"{m} month{'s' * (m > 1)}": dev[raw_columns(m)] for m in range(1, 7)}
sets["6 months + behaviour"] = full_features(dev)
folds = list(RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=SEED).split(dev, y))


def score(make, X):
    return np.array([roc_auc_score(y[v], make().fit(X.iloc[t], y[t]).predict_proba(X.iloc[v])[:, 1])
                     for t, v in folds])


def paired(a, b):
    """Nadeau-Bengio corrected interval: CV folds overlap, so plain SEs lie."""
    d = b - a
    half = 2.145 * np.sqrt(d.var(ddof=1) * (1 / len(d) + 0.25))  # t, 14 df
    return {"gain": d.mean(), "ci": [d.mean() - half, d.mean() + half]}


auc = {k: score(xgb, X) for k, X in sets.items()}
names = list(auc)
steps = {f"{a} -> {b}": paired(auc[a], auc[b]) for a, b in zip(names, names[1:])}
steps["1 month -> 6 months"] = paired(auc[names[0]], auc[names[5]])
steps["3 months -> 6 months"] = paired(auc[names[2]], auc[names[5]])

status = [f"PAY_{m}" for m in range(1, 7)]
cats = status + ["SEX", "EDUCATION", "MARRIAGE"]
money = [c for c in raw_columns(6) if c not in cats]


def logistic():
    """Same linear model as usual, given sensible inputs."""
    slog = FunctionTransformer(lambda v: np.sign(v) * np.log1p(np.abs(v)))
    return make_pipeline(
        make_column_transformer(
            (OneHotEncoder(handle_unknown="ignore", min_frequency=30), cats),
            (make_pipeline(slog, StandardScaler()), money)),
        LogisticRegression(C=0.1, max_iter=2000))


naive_lr = lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
raw6 = sets["6 months"]
models = {
    "Latest status only": np.array([roc_auc_score(y[v], dev.PAY_1.to_numpy()[v]) for _, v in folds]),
    "Logistic, raw inputs": score(naive_lr, raw6),
    "Logistic, careful inputs": score(logistic, raw6),
    "XGBoost, raw inputs": auc["6 months"],
    "XGBoost + behaviour": auc["6 months + behaviour"],
}

rng = np.random.default_rng(SEED)
X, curve = sets["6 months + behaviour"], []
for n in [500, 1000, 2000, 4000, 8000, 12000, 19000]:
    s = [roc_auc_score(y[v], xgb().fit(X.iloc[i], y[i]).predict_proba(X.iloc[v])[:, 1])
         for t, v in folds[:10] for i in [rng.choice(t, min(n, len(t)), replace=False)]]
    curve.append({"n": n, "auc": np.mean(s), "sd": np.std(s)})

summ = lambda d: {k: {"auc": v.mean(), "sd": v.std()} for k, v in d.items()}
save("2_history", {"windows": summ(auc), "steps": steps, "models": summ(models),
                   "careful_logistic_vs_xgb": paired(models["Logistic, careful inputs"], models["XGBoost, raw inputs"]),
                   "learning_curve": curve})
