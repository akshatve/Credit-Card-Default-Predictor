"""Draw every chart in figures/ from results/*.json."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import TwoSlopeNorm, LinearSegmentedColormap

ROOT = Path(__file__).resolve().parent
R = {p.stem: json.loads(p.read_text()) for p in (ROOT / "results").glob("*.json")}
BLUE, ORANGE, GREY, INK, SOFT, GRID = "#257de0", "#f47230", "#c4c8cd", "#191919", "#666666", "#e7e7e7"
plt.rcParams.update({
    "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "text.color": INK,
    "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "axes.edgecolor": GRID,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.axisbelow": True, "xtick.major.size": 0, "ytick.major.size": 0,
})


def canvas(title, subtitle, cols=1, size=(10, 5.2), **kw):
    fig, ax = plt.subplots(1, cols, figsize=size, **kw)
    fig.subplots_adjust(top=0.77, bottom=0.14, left=0.08, right=0.96, wspace=0.28)
    fig.text(0.03, 0.94, title, fontsize=17, weight="bold", va="center")
    fig.text(0.03, 0.875, subtitle, fontsize=11.5, color=SOFT, va="center")
    return fig, ax


def finish(fig, name):
    fig.savefig(ROOT / "figures" / f"{name}.png", dpi=170, facecolor="white")
    plt.close(fig)


def sub(ax, text):
    ax.set_title(text, loc="left", fontsize=11.5, weight="bold", pad=10)


def hbars(ax, labels, vals, colors, fmt):
    ax.barh(range(len(vals)), vals, color=colors, height=0.55)
    ax.set_yticks(range(len(vals)), labels, color=INK)
    ax.invert_yaxis()
    ax.grid(False)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    span = max(max(vals), 0) - min(min(vals), 0)
    for i, v in enumerate(vals):
        ax.text(v + span * 0.015 * (1 if v >= 0 else -1), i, fmt(v), va="center", ha="left" if v >= 0 else "right")


# 1. Hidden defaulters
f1, f6 = R["1_forensics"], R["6_final"]
fig, ax = canvas("Almost half of defaulters weren't late the month before",
                 "Left: all 29,965 customers. Right: 'not late' customers in the locked test set, ranked by the model.", 2)
fig.subplots_adjust(left=0.12)
s = f1["share_of_defaults_not_late"]
hbars(ax[0], ["Not late", "Already late"], [s * 100, 100 - s * 100], [ORANGE, GREY], "{:.0f}%".format)
sub(ax[0], "Where next month's defaults come from")
ax[0].set_xlim(0, 62)
d = np.array(f6["not_late"]["deciles"]) * 100
ax[1].bar(range(1, 11), d, color=[ORANGE] + [GREY] * 9, width=0.7)
avg = f6["not_late"]["default_rate"] * 100
ax[1].axhline(avg, color=INK, lw=1)
ax[1].text(10.4, avg + 0.8, f"group average {avg:.0f}%", ha="right", fontsize=10)
for i in (0, 9):
    ax[1].text(i + 1, d[i] + 0.7, f"{d[i]:.0f}%", ha="center")
sub(ax[1], "Default rate by risk tenth (1 = riskiest)")
ax[1].set_xticks(range(1, 11))
ax[1].yaxis.set_major_formatter("{x:.0f}%")
finish(fig, "1_hidden_defaulters")

# 2. History
h = R["2_history"]
w = h["windows"]
fig, ax = canvas("History stops paying off after four months",
                 "XGBoost, 15 cross-validation folds on development data.", 2)
v = [w[k]["auc"] for k in list(w)[:6]]
ax[0].plot(range(1, 7), v, color=BLUE, lw=2, marker="o", ms=8)
for i in (0, 3, 5):
    ax[0].text(i + 1, v[i] + (0.0013 if i else -0.0025), f"{v[i]:.3f}", ha="center")
ax[0].set_ylim(0.765, 0.795)
ax[0].set_xlabel("Months of history used")
sub(ax[0], "ROC-AUC (axis starts at 0.765)")
st = [(k, h["steps"][k]) for k in list(h["steps"])[:5]] + [("behaviour features", h["steps"]["6 months -> 6 months + behaviour"])]
labs = ["Add month 2", "Add month 3", "Add month 4", "Add month 5", "Add month 6", "Add behaviour\nfeatures"]
for i, (_, x) in enumerate(st):
    c = ORANGE if i == 5 else (BLUE if x["ci"][0] > 0 else GREY)
    ax[1].plot([a * 1000 for a in x["ci"]], [i, i], color=c, lw=2)
    ax[1].plot(x["gain"] * 1000, i, "o", color=c, ms=9)
ax[1].axvline(0, color=INK, lw=1)
ax[1].set_yticks(range(6), labs, color=INK)
ax[1].invert_yaxis()
ax[1].grid(False)
ax[1].set_xlabel("AUC gain x 1,000, with 95% interval (grey = could be zero)")
sub(ax[1], "What each step adds")
finish(fig, "2_history")

# 3. Ceiling
fig, ax = canvas("Careful inputs matter more than a fancier algorithm",
                 "Cross-validated ROC-AUC on development data.", 2)
m = h["models"]
mv = [x["auc"] for x in m.values()]
ax[0].plot(mv, range(5), "o", ms=11, color=BLUE)
for i, a in enumerate(mv):
    ax[0].text(a, i - 0.25, f"{a:.3f}", ha="center")
ax[0].set_yticks(range(5), list(m), color=INK)
ax[0].set_ylim(4.5, -0.6)
ax[0].set_xlim(0.675, 0.81)
ax[0].grid(axis="x")
ax[0].grid(False, axis="y")
sub(ax[0], "Model ladder")
fig.subplots_adjust(left=0.19)
lc = h["learning_curve"]
ax[1].plot([c["n"] for c in lc], [c["auc"] for c in lc], color=BLUE, lw=2, marker="o", ms=8)
ax[1].set_xlabel("Customers used for training")
ax[1].xaxis.set_major_formatter("{x:,.0f}")
ax[1].set_ylim(0.75, 0.80)
sub(ax[1], "More customers help less and less")
finish(fig, "3_ceiling")

# 4. Money
mo = f6["money"]
fig, ax = canvas("Knowing who to call: risk alone is not enough",
                 f"Locked test set. Illustrative: a call costs NT\\${mo['cost']:,} and saves {mo['saved']:.0%} of a defaulter's balance.",
                 2, size=(11.5, 5.4), gridspec_kw={"width_ratios": [1.15, 1]})
fig.subplots_adjust(left=0.23, wspace=0.3)
names = list(mo["policies"])
hbars(ax[0], [n.replace(": ", ":\n") for n in names], [mo["policies"][n]["net_per_customer"] for n in names],
      [BLUE if n == "Model: risk x balance" else GREY for n in names], lambda v: f"{v:+,.0f}")
ax[0].axvline(0, color=INK, lw=1)
ax[0].margins(x=0.18)
sub(ax[0], "Net gain per customer (NT\\$)")
g = np.array(mo["grid_gain"])
cm = LinearSegmentedColormap.from_list("d", ["#dc3c3d", "#efefef", "#257de0"])
lim = np.abs(g).max()
ax[1].imshow(g, cmap=cm, norm=TwoSlopeNorm(0, -lim, lim), aspect="auto")
for i in range(5):
    for j in range(5):
        ax[1].text(j, i, f"{round(g[i, j]) + 0:+,d}", ha="center", va="center", color="white" if abs(g[i, j]) > 0.65 * lim else INK)
ax[1].set_xticks(range(5), [f"{c:,}" for c in mo["grid_costs"]])
ax[1].set_yticks(range(5), [f"{x:.0%}" for x in mo["grid_saves"]])
ax[1].set_xlabel("Cost of one call (NT\\$)")
ax[1].set_ylabel("Balance saved")
ax[1].grid(False)
ax[1].spines["bottom"].set_visible(False)
sub(ax[1], "Model minus simple rule (NT\\$ per customer)")
finish(fig, "4_money")

# 5. Calibration
c4 = R["4_explain"]["calibration"]
fig, ax = canvas("Class weights break the probabilities",
                 "Each dot is a tenth of development customers. On the line, predicted risk equals reality.", size=(8, 6))
ax.plot([0, 1], [0, 1], color=INK, lw=1)
for name, col in (("Class-weighted", ORANGE), ("Unweighted", BLUE)):
    b = c4[name]["bins"]
    ax.plot([x["predicted"] for x in b], [x["actual"] for x in b], color=col, lw=2, marker="o", ms=8,
            label=f"{name}: AUC {c4[name]['auc']:.3f}, average prediction {c4[name]['mean_predicted']:.0%}")
ax.set_xlabel("Predicted default risk")
ax.set_ylabel(f"Actual default rate (overall {R['4_explain']['actual_rate']:.0%})")
ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
ax.legend(frameon=False, loc="upper left")
fig.subplots_adjust(left=0.12)
finish(fig, "5_calibration")

# 6. Drivers
NICE = {"months_since_late": "Months since last late", "PAY_1": "Latest repayment status", "worst_status": "Worst status in 6 months",
        "free_credit": "Unused credit (NT\\$)", "BILL_AMT1": "Latest bill", "months_late": "Number of late months",
        "spend_now_vs_limit": "New spending vs limit", "pay_ratio_worst": "Smallest share of a bill paid",
        "PAY_AMT1": "Latest payment", "PAY_AMT2": "Payment 2 months ago"}
sh = list(R["4_explain"]["shap"].items())[:10]
eng = {"months_since_late", "worst_status", "free_credit", "months_late", "spend_now_vs_limit", "pay_ratio_worst"}
fig, ax = canvas("The model mostly asks: when were you last late?",
                 "Average impact on predicted risk (mean |SHAP|, log-odds).", size=(9, 5.6))
fig.subplots_adjust(left=0.31, bottom=0.06)
hbars(ax, [NICE.get(k, k) for k, _ in sh], [x for _, x in sh], [BLUE if k in eng else GREY for k, _ in sh], "{:.2f}".format)
for lab, col in (("Feature built for this project", BLUE), ("Column from the raw data", GREY)):
    ax.barh([0], [0], color=col, label=lab)
ax.legend(frameon=False, loc="lower right")
finish(fig, "6_drivers")

# 7. Forensics
fig, ax = canvas("The repayment codes look inconsistent across months",
                 "Customers with each status code. 'One month late' all but exists only in the latest month.", 2, sharey=True)
mon = ["Apr", "May", "Jun", "Jul", "Aug", "Sep"]
for a, code, lab in ((ax[0], "code_1_count_by_month", "Code 1: one month late"), (ax[1], "code_2_count_by_month", "Code 2: two months late")):
    v = [f1[code][str(k)] for k in range(6, 0, -1)]
    a.bar(mon, v, width=0.6, color=[GREY] * 5 + [ORANGE])
    for i, x in enumerate(v):
        a.text(i, x + 60, f"{x:,}", ha="center", fontsize=10)
    sub(a, lab)
    a.yaxis.set_major_formatter("{x:,.0f}")
finish(fig, "7_code_forensics")

# 8. Fairness
fr = R["5_fairness"]
fig, ax = canvas("Dropping demographics costs little, but gaps remain",
                 "Reliable payers wrongly flagged when the riskiest 20% are flagged. Development data.", size=(9.5, 5.6))
fig.subplots_adjust(left=0.19, bottom=0.12)
gs = list(fr["groups"]["with"])
A = [fr["groups"]["with"][k]["wrongly_flagged"] * 100 for k in gs]
B = [fr["groups"]["without"][k]["wrongly_flagged"] * 100 for k in gs]
for i, (a_, b_) in enumerate(zip(A, B)):
    ax.plot([a_, b_], [i, i], color=GREY, lw=2, zorder=1)
ax.scatter(A, range(len(gs)), s=85, color=ORANGE, label="With sex, age, education, marriage", zorder=2)
ax.scatter(B, range(len(gs)), s=85, color=BLUE, label="Without them", zorder=3, edgecolor="white", lw=1)
ax.set_yticks(range(len(gs)), gs, color=INK)
ax.invert_yaxis()
ax.set_xlim(0, 16)
ax.grid(axis="x")
ax.grid(False, axis="y")
ax.xaxis.set_major_formatter("{x:.0f}%")
ax.legend(frameon=False, loc="lower left")
finish(fig, "8_fairness")
print("Charts written to figures/")
