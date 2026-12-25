"""Question: what do the undocumented repayment codes mean, and are they consistent?"""

from src.data import MONTHS, load_data
from src.evaluation import save_results


def describe_code(df, code):
    """Summarise the customers who have this code in September."""
    group = df[df["PAY_1"] == code]
    has_bill = group[group["BILL_AMT2"] > 0]
    paid_in_full = has_bill["PAY_AMT1"] >= 0.99 * has_bill["BILL_AMT2"]
    share_paid = has_bill["PAY_AMT1"] / has_bill["BILL_AMT2"]

    return {
        "code": code,
        "customers": len(group),
        "default_rate": group["default"].mean(),
        "median_previous_bill": group["BILL_AMT2"].median(),
        "paid_in_full": paid_in_full.mean(),
        "median_share_paid": share_paid.median(),
    }


def count_code_by_month(df, code):
    return {month: int((df[f"PAY_{month}"] == code).sum()) for month in MONTHS}


def main():
    df = load_data()
    total_defaults = df["default"].sum()

    late_now = df["PAY_1"] > 0
    status_columns = [f"PAY_{month}" for month in MONTHS]
    never_late = df[status_columns].max(axis=1) <= 0

    sudden_jump = (df["PAY_2"] <= 0) & (df["PAY_1"] == 2)
    late_without_bill = (df["PAY_1"] == 1) & (df["BILL_AMT2"] <= 0)

    save_results("data_check", {
        "rows": len(df),
        "default_rate": df["default"].mean(),
        "codes": [describe_code(df, code) for code in [-2, -1, 0, 1, 2, 3]],
        "code_1_count_by_month": count_code_by_month(df, 1),
        "code_2_count_by_month": count_code_by_month(df, 2),
        "not_late_to_2_months_late_in_one_month": int(sudden_jump.sum()),
        "one_month_late_but_no_previous_bill": int(late_without_bill.sum()),
        "not_late_customers": int((~late_now).sum()),
        "share_of_defaults_not_late": 1 - df[late_now]["default"].sum() / total_defaults,
        "never_late_in_6m": int(never_late.sum()),
        "share_of_defaults_never_late": df[never_late]["default"].sum() / total_defaults,
    })


if __name__ == "__main__":
    main()
