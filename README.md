![Credit Card Default Predictor](figures/banner.png)

[![Live demo](https://img.shields.io/badge/live_demo-try_it-257de0)](https://akshatve.github.io/Credit-Card-Default-Predictor/)
![Python](https://img.shields.io/badge/python-3-257de0)
![Model](https://img.shields.io/badge/model-XGBoost-257de0)
[![Data](https://img.shields.io/badge/data-CC_BY_4.0-666666)](https://doi.org/10.24432/C55S3H)

**Almost half of the people who default on their credit card weren't late the month before.** This project looks for them, asks how much a model can really know, and works out when it's worth acting on.

## [Try the live demo](https://akshatve.github.io/Credit-Card-Default-Predictor/)

- **Predict:** change a customer's details and see their risk, and exactly what moves it.
- **Play:** ten real customers, five defaulted. Can you pick them better than the model does?
- **Explore:** see every test customer as a square, find the hidden half of defaulters, then decide how many to call.

It runs entirely in your browser, with no frameworks or tracking.

[![The interactive demo](figures/demo.gif)](https://akshatve.github.io/Credit-Card-Default-Predictor/)

## What I found

| Question | Answer |
|---|---|
| Who defaults? | 48% of defaulters were not late in the latest month |
| Can they be found early? | Partly. The riskiest tenth of not-late customers default at 31%, against 14% for the group |
| How much history matters? | Up to four months. Months five and six add nothing measurable |
| Is a complex model needed? | Less than you'd think. Good inputs lift logistic regression from 0.725 to 0.777 AUC; XGBoost reaches 0.786 |
| Is it worth money? | Yes, but a simple rule gets 97% of the model's gain in the base scenario |

![Hidden defaulters](figures/1_hidden_defaulters.png)

![Who to call](figures/4_money.png)

**[Read the full report](REPORT.md)** for all eight charts, the testing method, fairness checks, an oddity in the data and the limits of the results.

## Run it

```bash
pip install -r requirements.txt
python run_all.py
```

The data downloads automatically and the full run takes a minute or two.

To rebuild the website's data and check it against the Python model:

```bash
python -m website_data.export
node website_data/check_website.mjs
```

## How it's organised

```
src/                    Code shared by every experiment
  data.py               Download, clean and split the data
  features.py           Build the model inputs
  models.py             Model settings
  evaluation.py         Scores, intervals and saving results

experiments/            One file per question
  data_check.py         What do the repayment codes mean?
  history.py            How many months of history matter?
  hidden_defaulters.py  Can we find defaulters who aren't late yet?
  explain_model.py      What drives the predictions?
  fairness.py           Who gets wrongly flagged?
  final_test.py         How well does it do on unseen customers?

make_charts.py          Draws the charts
run_all.py              Runs everything
results/, figures/      The numbers, and the charts drawn from them
website_data/           Exports the model and customers for the website
docs/                   The website
```

To run one experiment on its own: `python -m experiments.history`

For learning only, not for real credit decisions.

## Credits

Data: Yeh, I. C. (2009). *Default of Credit Card Clients*. UCI Machine Learning Repository. [doi.org/10.24432/C55S3H](https://doi.org/10.24432/C55S3H), CC BY 4.0. Original paper: Yeh & Lien (2009), *Expert Systems with Applications* 36, 2473-2480.
