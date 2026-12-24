# Credit Card Default Predictor

### The defaulters nobody sees coming

**Almost half of the people who default on their credit card weren't late the month before.** This project looks for them, asks how much a model can really know, and works out when it's worth acting on.

Data: 30,000 credit card customers in Taiwan, April to September 2005 ([UCI](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients)).

![Hidden defaulters](figures/1_hidden_defaulters.png)

## What I found

| Question | Answer |
|---|---|
| Who defaults? | 48% of defaulters were not late in the latest month |
| Can they be found early? | Partly. The riskiest tenth of not-late customers default at 31%, against 14% for the group |
| How much history matters? | Up to four months. Months five and six add nothing measurable |
| Is a complex model needed? | Less than you'd think. Good inputs lift logistic regression from 0.725 to 0.777 AUC; XGBoost reaches 0.786 |
| Is it worth money? | Yes, but a simple rule gets 97% of the model's gain in the base scenario |

**Locked test set (5,993 customers, scored once):** ROC-AUC 0.778 (95% interval 0.762 to 0.792), PR-AUC 0.560, average predicted risk 22.0% against an actual 22.1%.

## 1. The hidden defaulters

A model looks good overall partly because customers who are already late are easy to spot. On customers who are *not* late, test AUC falls from 0.778 to 0.680. A specialist model trained only on this group did no better (0.696 against 0.698 in cross-validation), which suggests the limit is the data and not the model.

What gives them away is memory: the typical high-risk customer in this group was late about three months ago and has since caught up. Flagging the riskiest 20% of them catches 37% of the hidden defaults.

## 2. How much history is enough?

![History](figures/2_history.png)

Each month up to the fourth adds a small, reliable gain. After that, nothing. On the test set, going from one to three months adds 0.014 AUC (0.009 to 0.020); going from three to six adds 0.003, which could be zero.

I also built 15 behaviour features, such as months since last late, share of each bill paid and implied new spending. They added 0.005 AUC in cross-validation, but the test gain was 0.002 with an interval that includes zero. Treat that as promising, not proven.

## 3. Inputs beat algorithms

![Ceiling](figures/3_ceiling.png)

Treating repayment status as categories and taking logs of money amounts closes most of the gap between logistic regression and XGBoost. The learning curve is flattening, so more customers of the same kind would help only slightly. New kinds of data, such as income, would probably help more.

## 4. Who should the bank call?

![Money](figures/4_money.png)

A risk score isn't a decision. The bank should call when *risk x balance x share saved* is more than the cost of calling. If a call costs NT$500 and saves 10% of a defaulter's balance:

- Calling only those above 50% risk earns **less than calling everyone**, because it ignores the balance.
- A simple rule using late-or-not and balance earns NT$816 per customer.
- The model earns NT$843, which is NT$28 more (95% interval 17 to 38).

The cost and the saving are **my assumptions, not bank data**, so the grid shows how the answer changes. The model is worth most when calls are expensive.

## 5. Class weights break the probabilities

![Calibration](figures/5_calibration.png)

Class weighting is a common fix for imbalanced data. Here it left AUC unchanged but pushed the average prediction to 41% when the true rate is 22%. The decision rule above needs honest probabilities, so the final model uses no weights.

## 6. What drives the predictions

![Drivers](figures/6_drivers.png)

## 7. Something is odd in the data

![Forensics](figures/7_code_forensics.png)

"One month late" appears 3,667 times in September and 34 times in the other five months combined. 991 customers go from not late to *two* months late in a single month, and 1,154 are marked one month late with no bill owed the month before. The latest month seems to be recorded differently from the rest, so a model trained on it may not carry over to other months.

Codes -2 and 0 aren't in the official documentation. The payments suggest a meaning:

| Code | Paid last bill in full | Typical share paid | Likely meaning |
|---|---|---|---|
| -2 | 93% | 100% | Little use, paid off |
| -1 | 78% | 100% | Paid in full (documented as "paid duly") |
| 0 | 4% | 6% | Paid the minimum, carrying debt |

## 8. Fairness

![Fairness](figures/8_fairness.png)

Removing sex, age, education and marriage costs about 0.0015 AUC, so the final model doesn't use them. This doesn't remove the gaps: reliable payers whose highest education is high school are still wrongly flagged at 14%, against 8% for graduate school. Other columns, such as credit limit, may carry the same information.

## How it was tested

- 35 duplicate customers were removed so that none could appear in both training and test data.
- 20% of customers were locked away. Modelling choices used cross-validation on the other 80%. The descriptive counts in sections 1 and 7 use all customers.
- Gains are compared fold by fold, with intervals corrected for overlapping folds (Nadeau-Bengio).

**Limits:** one bank, one country and one month of outcomes, during Taiwan's 2005 card debt crisis. There is no later period to test on, so performance over time is unknown. SHAP shows what the model uses, not what causes default.

## Run it

```bash
pip install -r requirements.txt
python run_all.py
```

The data downloads automatically. `common.py` holds the shared code, `experiments/` has one script per question, and the numbers behind every chart are in `results/`.

## Credits

Data: Yeh, I. C. (2009). *Default of Credit Card Clients*. UCI Machine Learning Repository. [doi.org/10.24432/C55S3H](https://doi.org/10.24432/C55S3H), CC BY 4.0. Original paper: Yeh & Lien (2009), *Expert Systems with Applications* 36, 2473-2480.
