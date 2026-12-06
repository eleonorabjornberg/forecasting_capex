# Experiments

Built by `python -m capex.model` from `data/panel.csv`, following `docs/experiment_plan.md`.

Held out: 271 builder firm-years in three booms, 50 positive. Controls are in every training fold and never held out.

Selected system: **B0**.

## Experiment table

| model   | description                                    |   pooled_auc | auc_ci90    |   minus_baseline | minus_baseline_ci90   |   auc_telecom_fiber |   auc_merchant_power | auc_semi_fab              | c_by_fold                              |   neg_control_apps_median |   neg_control_l13_median | neg_control_holds   | accepted   | selected   |
|:--------|:-----------------------------------------------|-------------:|:------------|-----------------:|:----------------------|--------------------:|---------------------:|:--------------------------|:---------------------------------------|--------------------------:|-------------------------:|:--------------------|:-----------|:-----------|
| B0      | capex / D&A, higher is riskier, no fitting     |        0.682 | 0.556-0.800 |            0     | +0.000 to +0.000      |               0.563 |                0.739 | pos. percentile 0.02-0.16 |                                        |                     0.461 |                    1.677 | True                | False      | True       |
| M1      | logistic, build features                       |        0.7   | 0.608-0.789 |            0.018 | -0.089 to +0.137      |               0.565 |                0.703 | pos. percentile 0.10-0.94 | telecom:0.01, merchant:0.01, semi:0.01 |                     0.251 |                    0.397 | True                | False      | False      |
| M2      | logistic, build + credit                       |        0.473 | 0.385-0.571 |           -0.21  | -0.375 to -0.023      |               0.471 |                0.715 | pos. percentile 0.35-0.95 | telecom:10.0, merchant:0.01, semi:0.01 |                     0.258 |                    0.332 | True                | False      | False      |
| M3      | logistic, build + credit + stage               |        0.474 | 0.390-0.567 |           -0.209 | -0.366 to -0.037      |               0.47  |                0.713 | pos. percentile 0.23-0.93 | telecom:10.0, merchant:0.01, semi:0.1  |                     0.254 |                    0.331 | True                | False      | False      |
| M4      | gradient-boosted trees, build + credit + stage |        0.654 | 0.578-0.729 |           -0.028 | -0.160 to +0.111      |               0.598 |                0.653 | pos. percentile 0.16-0.96 |                                        |                     0.082 |                    0.02  | False               | False      | False      |
| M5      | M3 without implied asset life                  |        0.495 | 0.408-0.593 |           -0.187 | -0.358 to +0.002      |               0.488 |                0.661 | pos. percentile 0.38-0.95 | telecom:10.0, merchant:0.01, semi:0.01 |                     0.245 |                    0.328 | True                | False      | False      |

`auc_<boom>` is the AUC within the held-out boom where it has 3 or more positive firms; otherwise the percentile range of its positive firm-years among that boom's held-out scores. Intervals: 90%, firm bootstrap, 2,000 draws. The negative control compares the final model's median AI-era score for AI applications with that for AI layers 1-3.
