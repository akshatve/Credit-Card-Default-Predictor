"""Does the model need demographics, and who bears its mistakes?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from sklearn.metrics import roc_auc_score
from common import full_features, load, out_of_fold, save, split, xgb

dev, _ = split(load())
y = dev.default.to_numpy()
runs = {"with": True, "without": False}
P = {k: [out_of_fold(xgb, full_features(dev, d), y, seed=s) for s in range(3)] for k, d in runs.items()}
diff = [roc_auc_score(y, a) - roc_auc_score(y, b) for a, b in zip(P["with"], P["without"])]
groups = {
    "Women": dev.SEX == 2, "Men": dev.SEX == 1,
    "Under 30": dev.AGE < 30, "30 to 49": dev.AGE.between(30, 49), "50 and over": dev.AGE >= 50,
    "Graduate school": dev.EDUCATION == 1, "University": dev.EDUCATION == 2, "High school": dev.EDUCATION == 3,
}
rows = {}
for k, ps in P.items():
    p = np.mean(ps, axis=0)
    flag = p >= np.quantile(p, 0.8)  # flag the riskiest 20% overall
    rows[k] = {g: {"n": int(m.sum()), "default_rate": y[m].mean(), "mean_predicted": p[m].mean(),
                   "wrongly_flagged": flag[m & (y == 0)].mean(), "caught": flag[m & (y == 1)].mean()}
               for g, m in ((g, m.to_numpy()) for g, m in groups.items())}
save("5_fairness", {"auc_with": np.mean([roc_auc_score(y, p) for p in P["with"]]),
                    "auc_without": np.mean([roc_auc_score(y, p) for p in P["without"]]),
                    "auc_gain_from_demographics_by_seed": diff, "groups": rows})
