"""What do the undocumented repayment codes mean, and are they consistent?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import MONTHS, load, save

df = load()
codes = []
for code in [-2, -1, 0, 1, 2, 3]:
    r = df[df.PAY_1 == code]
    owed = r[r.BILL_AMT2 > 0]
    codes.append({
        "code": code, "customers": len(r), "default_rate": r.default.mean(),
        "median_previous_bill": r.BILL_AMT2.median(),
        "paid_in_full": (owed.PAY_AMT1 >= 0.99 * owed.BILL_AMT2).mean(),
        "median_share_paid": (owed.PAY_AMT1 / owed.BILL_AMT2).median(),
    })
late = df[df.PAY_1 > 0]
jump = df[(df.PAY_2 <= 0) & (df.PAY_1 == 2)]
save("1_forensics", {
    "rows": len(df), "default_rate": df.default.mean(), "codes": codes,
    "code_1_count_by_month": {m: int((df[f"PAY_{m}"] == 1).sum()) for m in MONTHS},
    "code_2_count_by_month": {m: int((df[f"PAY_{m}"] == 2).sum()) for m in MONTHS},
    "not_late_to_2_months_late_in_one_month": len(jump),
    "one_month_late_but_no_previous_bill": int(((df.PAY_1 == 1) & (df.BILL_AMT2 <= 0)).sum()),
    "not_late_customers": int((df.PAY_1 <= 0).sum()),
    "share_of_defaults_not_late": 1 - late.default.sum() / df.default.sum(),
    "never_late_in_6m": int((df[[f"PAY_{m}" for m in MONTHS]].max(axis=1) <= 0).sum()),
    "share_of_defaults_never_late": df[df[[f"PAY_{m}" for m in MONTHS]].max(axis=1) <= 0].default.sum() / df.default.sum(),
})
