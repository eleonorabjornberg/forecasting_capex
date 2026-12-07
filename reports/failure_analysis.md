# Failure analysis

Built by `python -m capex.failure` from `data/` and the cached filings in `data/raw/` (no network). The selected system is the baseline, capex / D&A (`reports/experiments.md`).

## 1. Which busts the baseline misses

Each bust firm's held-out firm-years, ranked within their own boom (1.0 is the highest score in the boom). A firm counts as missed when none of its positive firm-years reaches the top half.

| group          | firm                    |   firm_years |   first_year |   best_pct |   median_pct | missed   |
|:---------------|:------------------------|-------------:|-------------:|-----------:|-------------:|:---------|
| semi_fab       | Zilog                   |            4 |         1997 |       0.16 |         0.09 | True     |
| telecom_fiber  | WorldCom                |            3 |         1999 |       0.31 |         0.30 | True     |
| telecom_fiber  | PSINet                  |            3 |         1998 |       0.49 |         0.37 | True     |
| telecom_fiber  | McLeodUSA               |            3 |         1998 |       0.51 |         0.48 | False    |
| telecom_fiber  | Winstar                 |            2 |         1998 |       0.66 |         0.62 | False    |
| telecom_fiber  | ICG Communications      |            3 |         1997 |       0.70 |         0.57 | False    |
| telecom_fiber  | XO / Nextlink           |            3 |         1999 |       0.73 |         0.40 | False    |
| telecom_fiber  | Exodus                  |            5 |         1996 |       0.82 |         0.75 | False    |
| merchant_power | Mirant                  |            5 |         1998 |       0.84 |         0.62 | False    |
| telecom_fiber  | Metromedia Fiber        |            1 |         1999 |       0.86 |         0.86 | False    |
| merchant_power | NRG                     |            3 |         2000 |       0.91 |         0.89 | False    |
| merchant_power | Calpine                 |            1 |         2002 |       0.92 |         0.92 | False    |
| telecom_fiber  | Williams Communications |            5 |         1997 |       0.94 |         0.63 | False    |
| telecom_fiber  | Teligent                |            5 |         1996 |       0.95 |         0.60 | False    |
| telecom_fiber  | Global Crossing         |            4 |         1997 |       1.00 |         0.73 | False    |

3 of 15 bust firms are missed.

Survivors the baseline ranks highest, by boom:

| group          | firm             |   fiscal_year |   years_since_boom_start |   score |   pct_in_boom |
|:---------------|:-----------------|--------------:|-------------------------:|--------:|--------------:|
| merchant_power | Calpine          |          2000 |                        1 |   20.96 |          1.00 |
| semi_fab       | RF Micro Devices |          1997 |                        3 |   21.41 |          1.00 |
| semi_fab       | RF Micro Devices |          1996 |                        2 |    9.55 |          0.99 |
| merchant_power | Calpine          |          2001 |                        2 |   16.69 |          0.98 |
| semi_fab       | RF Micro Devices |          1999 |                        5 |    7.10 |          0.98 |
| telecom_fiber  | Metromedia Fiber |          1998 |                        3 |   74.97 |          0.98 |
| merchant_power | Calpine          |          1999 |                        0 |   10.66 |          0.97 |
| telecom_fiber  | Metromedia Fiber |          1995 |                        0 |   22.96 |          0.96 |
| telecom_fiber  | Qwest            |          1997 |                        2 |   17.07 |          0.93 |

Pooled AUC by boom stage:

| stage_bin   |   firm_years |   positives |   auc |
|:------------|-------------:|------------:|------:|
| 0 or before |       47.000 |       2.000 | 0.667 |
| 1 to 3      |      108.000 |      23.000 | 0.707 |
| 4 on        |      116.000 |      25.000 | 0.768 |

## 2. Features that change sign between booms

AUC of each feature alone within each boom (above 0.5: higher values go with more busts). Semiconductor fabs have one bust firm and are left out.

| feature                           |   telecom_fiber |   merchant_power |   semi_fab | flips   |
|:----------------------------------|----------------:|-----------------:|-----------:|:--------|
| capex_to_revenue                  |           0.691 |            0.716 |        nan | False   |
| capex_to_dna                      |           0.617 |            0.739 |        nan | False   |
| capex_growth_minus_revenue_growth |           0.554 |            0.463 |        nan | True    |
| asset_turnover                    |           0.373 |            0.396 |        nan | False   |
| implied_asset_life                |           0.349 |            0.460 |        nan | False   |
| funding_gap                       |           0.622 |            0.576 |        nan | False   |
| debt_growth                       |           0.563 |            0.368 |        nan | True    |
| roic                              |           0.385 |            0.395 |        nan | False   |
| wc_to_ta                          |           0.521 |            0.264 |        nan | True    |
| re_to_ta                          |           0.355 |            0.389 |        nan | False   |
| ebit_to_ta                        |           0.416 |            0.433 |        nan | False   |
| equity_to_liabilities             |           0.343 |            0.346 |        nan | False   |

## 3. Era break: XBRL as first filed against the latest filing

Both eras in the panel use each 10-K as filed: a year's value is the first 10-K's that reports it (decision 2026-12-07, card r18-ai-asfiled). Here every AI firm is rebuilt from the same cached facts with the latest filing's value instead, which includes restatements and reclassifications. `_latest` columns are that rebuild.

| field                             |   firm_years |   differ_over_1pct |   median_abs_change_if_differs |   only_one_rule_has_value |
|:----------------------------------|-------------:|-------------------:|-------------------------------:|--------------------------:|
| revenue                           |          178 |                  4 |                          0.161 |                         0 |
| capex                             |          178 |                  0 |                        nan     |                         0 |
| dna                               |          178 |                  4 |                          0.093 |                         0 |
| ppe_gross                         |          172 |                  2 |                          0.143 |                         0 |
| total_assets                      |          177 |                  0 |                        nan     |                         0 |
| capex_to_revenue                  |          178 |                  4 |                          0.191 |                         0 |
| capex_to_dna                      |          178 |                  4 |                          0.086 |                         0 |
| capex_growth_minus_revenue_growth |          177 |                  9 |                          0.076 |                         0 |
| asset_turnover                    |          177 |                  4 |                          0.161 |                         0 |
| implied_asset_life                |          172 |                  4 |                          0.085 |                         0 |
| funding_gap                       |          178 |                  3 |                          0.021 |                         0 |
| debt_growth                       |          161 |                  3 |                          0.039 |                         0 |
| roic                              |          176 |                  4 |                          0.065 |                         0 |

Firm-years whose capex / D&A moves by more than 1%:

| firm          |   fiscal_year |   capex |   capex_latest |     dna |   dna_latest |   capex_to_dna |   capex_to_dna_latest |
|:--------------|--------------:|--------:|---------------:|--------:|-------------:|---------------:|----------------------:|
| NRG           |          2022 |  367.00 |         367.00 |  634.00 |       720.00 |           0.58 |                  0.51 |
| NRG           |          2023 |  598.00 |         598.00 | 1127.00 |      1295.00 |           0.53 |                  0.46 |
| W.W. Grainger |          2021 |  255.00 |         255.00 |  185.00 |       187.00 |           1.38 |                  1.36 |
| W.W. Grainger |          2022 |  256.00 |         256.00 |  217.00 |       206.00 |           1.18 |                  1.24 |

H1 era AUC (no permutation test) as filed and with the AI side from the latest filing:

| layer                           |   era_auc_as_filed |   era_auc_latest |
|:--------------------------------|-------------------:|-----------------:|
| energy                          |              0.832 |            0.832 |
| chips                           |              0.764 |            0.764 |
| infrastructure                  |              0.758 |            0.758 |
| applications (negative control) |              0.975 |            0.975 |

## 4. What D&A measures

AI-era firms whose D&A source changes inside the window, or whose D&A more than doubles in a year:

| firm              | dna_sources                                                                    |   largest_yearly_ratio |
|:------------------|:-------------------------------------------------------------------------------|-----------------------:|
| C3.ai             | DepreciationDepletionAndAmortization                                           |                   2.09 |
| CoreWeave         | DepreciationDepletionAndAmortization                                           |                   8.38 |
| Equinix           | DepreciationAmortizationAndAccretionNet / DepreciationDepletionAndAmortization |                   1.09 |
| Intuit            | Depreciation + AdjustmentForAmortization                                       |                   2.06 |
| Snowflake         | DepreciationDepletionAndAmortization                                           |                   2.96 |
| Texas Instruments | Depreciation + AmortizationOfIntangibleAssets / Depreciation                   |                   1.28 |
| W.W. Grainger     | DepreciationAndAmortization / DepreciationDepletionAndAmortization             |                   1.28 |

## 5. Boom start moved by one year

The scorer places a firm among past builders at the same stage. With each AI layer's boom start one year earlier (-1) or later (+1):

| group           |   start |   shift |   firm_years |   spearman |   mean_abs_change |   max_abs_change |
|:----------------|--------:|--------:|-------------:|-----------:|------------------:|-----------------:|
| ai_applications |    2022 |      -1 |           45 |      0.902 |             0.043 |            0.252 |
| ai_applications |    2022 |       1 |           45 |      0.935 |             0.027 |            0.143 |
| ai_chips        |    2017 |      -1 |           20 |      0.972 |             0.106 |            0.458 |
| ai_chips        |    2017 |       1 |           20 |      0.921 |             0.112 |            0.414 |
| ai_datacenter   |    2023 |      -1 |           38 |      0.872 |             0.084 |            0.178 |
| ai_datacenter   |    2023 |       1 |           38 |      0.946 |             0.085 |            0.156 |
| ai_energy       |    2022 |      -1 |           15 |      0.440 |             0.073 |            0.202 |
| ai_energy       |    2022 |       1 |           15 |      0.555 |             0.036 |            0.134 |

