"""Can we find people who default with no current warning sign?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from sklearn.metrics import roc_auc_score
from common import full_features, load, out_of_fold, save, split, xgb

dev, _ = split(load())
y, X = dev.default.to_numpy(), full_features(dev)
hidden = (dev.PAY_1 <= 0).to_numpy()
p_all = np.mean([out_of_fold(xgb, X, y, seed=s) for s in range(3)], axis=0)
Xh, yh = X[hidden].reset_index(drop=True), y[hidden]
p_spec = np.mean([out_of_fold(lambda: xgb(max_depth=3), Xh, yh, seed=s) for s in range(3)], axis=0)


def deciles(y, p):
    order = np.argsort(-p)
    return [float(y[c].mean()) for c in np.array_split(order, 10)]


# Profile: riskiest 10% of the not-late group against the safest half.
rank = p_all[hidden].argsort()[::-1]
top, safe = rank[: len(rank) // 10], rank[len(rank) // 2:]
cols = ["LIMIT_BAL", "utilisation_now", "months_late", "months_since_late", "pay_ratio_mean",
        "months_paid_nothing", "paid_total_vs_limit"]
save("3_hidden", {
    "n_not_late": int(hidden.sum()), "not_late_default_rate": yh.mean(),
    "late_default_rate": y[~hidden].mean(),
    "auc_everyone": roc_auc_score(y, p_all),
    "auc_late_only": roc_auc_score(y[~hidden], p_all[~hidden]),
    "auc_not_late_general_model": roc_auc_score(yh, p_all[hidden]),
    "auc_not_late_specialist": roc_auc_score(yh, p_spec),
    "decile_default_rates": deciles(yh, p_all[hidden]),
    "share_of_hidden_defaults_in_top_20pct": yh[rank[: len(rank) // 5]].sum() / yh.sum(),
    "profile_riskiest_10pct": Xh.iloc[top][cols].median().to_dict(),
    "profile_safest_half": Xh.iloc[safe][cols].median().to_dict(),
})
