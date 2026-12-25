"""Draw the charts in figures/ using the numbers in results/."""

import json

import matplotlib

matplotlib.use("Agg")  # save images without opening a window
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

from src.data import PROJECT_FOLDER

BLUE = "#257de0"
ORANGE = "#f47230"
RED = "#dc3c3d"
GREY = "#c4c8cd"
BLACK = "#191919"
SOFT = "#666666"
GRID = "#e7e7e7"

STYLE = {
    "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"],
    "font.size": 11,
    "text.color": BLACK,
    "axes.labelcolor": SOFT,
    "xtick.color": SOFT,
    "ytick.color": SOFT,
    "axes.edgecolor": GRID,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.grid": True,
    "axes.grid.axis": "y",
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "axes.axisbelow": True,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
}


# ---------- Helpers ----------


def load_results(name):
    return json.loads((PROJECT_FOLDER / "results" / f"{name}.json").read_text())


def new_figure(title, subtitle, columns=1, size=(10, 5.2), **options):
    figure, axes = plt.subplots(1, columns, figsize=size, **options)
    figure.subplots_adjust(top=0.77, bottom=0.14, left=0.08, right=0.96, wspace=0.28)
    figure.text(0.03, 0.94, title, fontsize=17, weight="bold", va="center")
    figure.text(0.03, 0.875, subtitle, fontsize=11.5, color=SOFT, va="center")
    return figure, axes


def save_figure(figure, name):
    figure.savefig(PROJECT_FOLDER / "figures" / f"{name}.png", dpi=170, facecolor="white")
    plt.close(figure)


def add_heading(ax, text):
    ax.set_title(text, loc="left", fontsize=11.5, weight="bold", pad=10)


def draw_horizontal_bars(ax, labels, values, colors, label_format):
    ax.barh(range(len(values)), values, color=colors, height=0.55)
    ax.set_yticks(range(len(values)), labels, color=BLACK)
    ax.invert_yaxis()
    ax.grid(False)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)

    gap = (max(max(values), 0) - min(min(values), 0)) * 0.015
    for row, value in enumerate(values):
        if value >= 0:
            ax.text(value + gap, row, label_format(value), va="center", ha="left")
        else:
            ax.text(value - gap, row, label_format(value), va="center", ha="right")


def as_percent(value, position=None):
    return f"{value:.0%}"


# ---------- Charts ----------


def chart_hidden_defaulters():
    share = load_results("data_check")["share_of_defaults_not_late"] * 100
    not_late = load_results("final_test")["not_late"]

    figure, (left, right) = new_figure(
        "Almost half of defaulters weren't late the month before",
        "Left: all 29,965 customers. Right: 'not late' customers in the locked test set, ranked by the model.",
        columns=2,
    )
    figure.subplots_adjust(left=0.12)

    draw_horizontal_bars(
        left, ["Not late", "Already late"], [share, 100 - share], [ORANGE, GREY], "{:.0f}%".format
    )
    left.set_xlim(0, 62)
    add_heading(left, "Where next month's defaults come from")

    rates = np.array(not_late["deciles"]) * 100
    average = not_late["default_rate"] * 100
    right.bar(range(1, 11), rates, color=[ORANGE] + [GREY] * 9, width=0.7)
    right.axhline(average, color=BLACK, lw=1)
    right.text(10.4, average + 0.8, f"group average {average:.0f}%", ha="right", fontsize=10)
    for tenth in [1, 10]:
        rate = rates[tenth - 1]
        right.text(tenth, rate + 0.7, f"{rate:.0f}%", ha="center")
    right.set_xticks(range(1, 11))
    right.yaxis.set_major_formatter("{x:.0f}%")
    add_heading(right, "Default rate by risk tenth (1 = riskiest)")

    save_figure(figure, "1_hidden_defaulters")


def chart_history():
    results = load_results("history")
    months = [1, 2, 3, 4, 5, 6]
    scores = [score["auc"] for score in results["windows"].values()][:6]

    figure, (left, right) = new_figure(
        "History stops paying off after four months",
        "XGBoost, 15 cross-validation folds on development data.",
        columns=2,
    )

    left.plot(months, scores, color=BLUE, lw=2, marker="o", ms=8)
    left.text(1, scores[0] - 0.0025, f"{scores[0]:.3f}", ha="center")
    left.text(4, scores[3] + 0.0013, f"{scores[3]:.3f}", ha="center")
    left.text(6, scores[5] + 0.0013, f"{scores[5]:.3f}", ha="center")
    left.set_ylim(0.765, 0.795)
    left.set_xlabel("Months of history used")
    add_heading(left, "ROC-AUC (axis starts at 0.765)")

    # The first six steps add months 2 to 6, then the behaviour features
    steps = list(results["steps"].values())[:6]
    labels = [f"Add month {month}" for month in range(2, 7)] + ["Add behaviour\nfeatures"]
    for row, step in enumerate(steps):
        low, high = step["ci"]
        if row == 5:
            color = ORANGE
        elif low > 0:
            color = BLUE
        else:
            color = GREY
        right.plot([low * 1000, high * 1000], [row, row], color=color, lw=2)
        right.plot(step["gain"] * 1000, row, "o", color=color, ms=9)
    right.axvline(0, color=BLACK, lw=1)
    right.set_yticks(range(6), labels, color=BLACK)
    right.invert_yaxis()
    right.grid(False)
    right.set_xlabel("AUC gain x 1,000, with 95% interval (grey = could be zero)")
    add_heading(right, "What each step adds")

    save_figure(figure, "2_history")


def chart_model_comparison():
    results = load_results("history")
    names = list(results["models"])
    scores = [score["auc"] for score in results["models"].values()]
    curve = results["learning_curve"]

    figure, (left, right) = new_figure(
        "Careful inputs matter more than a fancier algorithm",
        "Cross-validated ROC-AUC on development data.",
        columns=2,
    )
    figure.subplots_adjust(left=0.19)

    left.plot(scores, range(5), "o", ms=11, color=BLUE)
    for row, score in enumerate(scores):
        left.text(score, row - 0.25, f"{score:.3f}", ha="center")
    left.set_yticks(range(5), names, color=BLACK)
    left.set_ylim(4.5, -0.6)
    left.set_xlim(0.675, 0.81)
    left.grid(axis="x")
    left.grid(False, axis="y")
    add_heading(left, "Model ladder")

    customers = [point["n"] for point in curve]
    curve_scores = [point["auc"] for point in curve]
    right.plot(customers, curve_scores, color=BLUE, lw=2, marker="o", ms=8)
    right.set_xlabel("Customers used for training")
    right.xaxis.set_major_formatter("{x:,.0f}")
    right.set_ylim(0.75, 0.80)
    add_heading(right, "More customers help less and less")

    save_figure(figure, "3_ceiling")


def chart_money():
    money = load_results("final_test")["money"]
    names = list(money["policies"])
    profits = [policy["net_per_customer"] for policy in money["policies"].values()]
    colors = [BLUE if name == "Model: risk x balance" else GREY for name in names]

    figure, (left, right) = new_figure(
        "Knowing who to call: risk alone is not enough",
        f"Locked test set. Illustrative: a call costs NT\\${money['cost']:,} "
        f"and saves {money['saved']:.0%} of a defaulter's balance.",
        columns=2,
        size=(11.5, 5.4),
        gridspec_kw={"width_ratios": [1.15, 1]},
    )
    figure.subplots_adjust(left=0.23, wspace=0.3)

    labels = [name.replace(": ", ":\n") for name in names]
    draw_horizontal_bars(left, labels, profits, colors, "{:+,.0f}".format)
    left.axvline(0, color=BLACK, lw=1)
    left.margins(x=0.18)
    add_heading(left, "Net gain per customer (NT\\$)")

    grid = np.array(money["grid_gain"])
    largest = np.abs(grid).max()
    red_to_blue = LinearSegmentedColormap.from_list("red_to_blue", [RED, "#efefef", BLUE])
    right.imshow(grid, cmap=red_to_blue, norm=TwoSlopeNorm(0, -largest, largest), aspect="auto")
    for row in range(5):
        for column in range(5):
            value = grid[row, column]
            text_color = "white" if abs(value) > 0.65 * largest else BLACK
            text = f"{round(value) + 0:+,d}"
            right.text(column, row, text, ha="center", va="center", color=text_color)
    right.set_xticks(range(5), [f"{cost:,}" for cost in money["grid_costs"]])
    right.set_yticks(range(5), [f"{saved:.0%}" for saved in money["grid_saves"]])
    right.set_xlabel("Cost of one call (NT\\$)")
    right.set_ylabel("Balance saved")
    right.grid(False)
    right.spines["bottom"].set_visible(False)
    add_heading(right, "Model minus simple rule (NT\\$ per customer)")

    save_figure(figure, "4_money")


def chart_calibration():
    results = load_results("explain_model")

    figure, ax = new_figure(
        "Class weights break the probabilities",
        "Each dot is a tenth of development customers. On the line, predicted risk equals reality.",
        size=(8, 6),
    )
    figure.subplots_adjust(left=0.12)

    ax.plot([0, 1], [0, 1], color=BLACK, lw=1)
    for name, color in [("Class-weighted", ORANGE), ("Unweighted", BLUE)]:
        model = results["calibration"][name]
        predicted = [group["predicted"] for group in model["bins"]]
        actual = [group["actual"] for group in model["bins"]]
        label = f"{name}: AUC {model['auc']:.3f}, average prediction {model['mean_predicted']:.0%}"
        ax.plot(predicted, actual, color=color, lw=2, marker="o", ms=8, label=label)
    ax.set_xlabel("Predicted default risk")
    ax.set_ylabel(f"Actual default rate (overall {results['actual_rate']:.0%})")
    ax.xaxis.set_major_formatter(as_percent)
    ax.yaxis.set_major_formatter(as_percent)
    ax.legend(frameon=False, loc="upper left")

    save_figure(figure, "5_calibration")


def chart_drivers():
    # Column name: (label on the chart, was it built for this project?)
    labels = {
        "months_since_late": ("Months since last late", True),
        "PAY_1": ("Latest repayment status", False),
        "worst_status": ("Worst status in 6 months", True),
        "free_credit": ("Unused credit (NT\\$)", True),
        "BILL_AMT1": ("Latest bill", False),
        "months_late": ("Number of late months", True),
        "spend_now_vs_limit": ("New spending vs limit", True),
        "pay_ratio_worst": ("Smallest share of a bill paid", True),
        "PAY_AMT2": ("Payment 2 months ago", False),
        "PAY_AMT1": ("Latest payment", False),
    }
    top_ten = list(load_results("explain_model")["shap"].items())[:10]
    names = [labels[column][0] for column, _ in top_ten]
    colors = [BLUE if labels[column][1] else GREY for column, _ in top_ten]
    effects = [effect for _, effect in top_ten]

    figure, ax = new_figure(
        "The model mostly asks: when were you last late?",
        "Average impact on predicted risk (mean |SHAP|, log-odds).",
        size=(9, 5.6),
    )
    figure.subplots_adjust(left=0.31, bottom=0.06)

    draw_horizontal_bars(ax, names, effects, colors, "{:.2f}".format)
    ax.barh([0], [0], color=BLUE, label="Feature built for this project")
    ax.barh([0], [0], color=GREY, label="Column from the raw data")
    ax.legend(frameon=False, loc="lower right")

    save_figure(figure, "6_drivers")


def chart_repayment_codes():
    results = load_results("data_check")
    month_names = ["Apr", "May", "Jun", "Jul", "Aug", "Sep"]

    figure, (left, right) = new_figure(
        "The repayment codes look inconsistent across months",
        "Customers with each status code. 'One month late' all but exists only in the latest month.",
        columns=2,
        sharey=True,
    )

    panels = [
        (left, "code_1_count_by_month", "Code 1: one month late"),
        (right, "code_2_count_by_month", "Code 2: two months late"),
    ]
    for ax, key, heading in panels:
        counts = [results[key][str(month)] for month in [6, 5, 4, 3, 2, 1]]
        ax.bar(month_names, counts, width=0.6, color=[GREY] * 5 + [ORANGE])
        for column, count in enumerate(counts):
            ax.text(column, count + 60, f"{count:,}", ha="center", fontsize=10)
        ax.yaxis.set_major_formatter("{x:,.0f}")
        add_heading(ax, heading)

    save_figure(figure, "7_code_forensics")


def chart_fairness():
    groups = load_results("fairness")["groups"]
    names = list(groups["with"])
    rows = range(len(names))
    rate_with = [groups["with"][name]["wrongly_flagged"] * 100 for name in names]
    rate_without = [groups["without"][name]["wrongly_flagged"] * 100 for name in names]

    figure, ax = new_figure(
        "Dropping demographics costs little, but gaps remain",
        "Reliable payers wrongly flagged when the riskiest 20% are flagged. Development data.",
        size=(9.5, 5.6),
    )
    figure.subplots_adjust(left=0.19, bottom=0.12)

    for row in rows:
        ax.plot([rate_with[row], rate_without[row]], [row, row], color=GREY, lw=2, zorder=1)
    ax.scatter(rate_with, rows, s=85, color=ORANGE, zorder=2, label="With sex, age, education, marriage")
    ax.scatter(rate_without, rows, s=85, color=BLUE, zorder=3, edgecolor="white", lw=1, label="Without them")
    ax.set_yticks(rows, names, color=BLACK)
    ax.invert_yaxis()
    ax.set_xlim(0, 16)
    ax.grid(axis="x")
    ax.grid(False, axis="y")
    ax.xaxis.set_major_formatter("{x:.0f}%")
    ax.legend(frameon=False, loc="lower left")

    save_figure(figure, "8_fairness")


def main():
    plt.rcParams.update(STYLE)
    chart_hidden_defaulters()
    chart_history()
    chart_model_comparison()
    chart_money()
    chart_calibration()
    chart_drivers()
    chart_repayment_codes()
    chart_fairness()
    print("Charts saved in figures/")


if __name__ == "__main__":
    main()
