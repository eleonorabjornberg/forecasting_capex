# Experiments

Built by `python -m capex.model` from `data/panel.csv`, following `docs/experiment_plan.md`.

Held out: 271 builder firm-years in three booms, 50 positive. Controls are in every training fold and never held out.

Selected system: **B0**.

## Experiment table

| model   | description                                    |   pooled_auc | auc_ci90    |   minus_baseline | minus_baseline_ci90   |   auc_telecom_fiber |   auc_merchant_power | auc_semi_fab              | c_by_fold                              |   neg_control_apps_median |   neg_control_l13_median | neg_control_holds   | accepted   | selected   |
|:--------|:-----------------------------------------------|-------------:|:------------|-----------------:|:----------------------|--------------------:|---------------------:|:--------------------------|:---------------------------------------|--------------------------:|-------------------------:|:--------------------|:-----------|:-----------|
| B0      | capex / D&A, higher is riskier, no fitting     |        0.722 | 0.612-0.818 |            0     | +0.000 to +0.000      |               0.617 |                0.739 | pos. percentile 0.02-0.16 |                                        |                     0.461 |                    1.677 | True                | False      | True       |
| M1      | logistic, build features                       |        0.649 | 0.537-0.755 |           -0.074 | -0.179 to +0.030      |               0.571 |                0.681 | pos. percentile 0.06-0.52 | telecom:0.01, merchant:1.0, semi:0.1   |                     0.251 |                    0.386 | True                | False      | False      |
| M2      | logistic, build + credit                       |        0.452 | 0.355-0.559 |           -0.27  | -0.425 to -0.094      |               0.451 |                0.739 | pos. percentile 0.03-0.80 | telecom:10.0, merchant:0.01, semi:0.01 |                     0.256 |                    0.338 | True                | False      | False      |
| M3      | logistic, build + credit + stage               |        0.444 | 0.351-0.547 |           -0.278 | -0.423 to -0.116      |               0.451 |                0.739 | pos. percentile 0.03-0.72 | telecom:10.0, merchant:0.01, semi:0.1  |                     0.254 |                    0.337 | True                | False      | False      |
| M4      | gradient-boosted trees, build + credit + stage |        0.671 | 0.600-0.744 |           -0.051 | -0.156 to +0.067      |               0.6   |                0.692 | pos. percentile 0.15-0.82 |                                        |                     0.059 |                    0.02  | False               | False      | False      |
| M5      | M3 without implied asset life                  |        0.456 | 0.362-0.564 |           -0.266 | -0.418 to -0.095      |               0.464 |                0.687 | pos. percentile 0.05-0.84 | telecom:10.0, merchant:0.01, semi:0.01 |                     0.243 |                    0.333 | True                | False      | False      |

`auc_<boom>` is the AUC within the held-out boom where it has 3 or more positive firms; otherwise the percentile range of its positive firm-years among that boom's held-out scores. Intervals: 90%, firm bootstrap, 2,000 draws. The negative control compares the final model's median AI-era score for AI applications with that for AI layers 1-3.
