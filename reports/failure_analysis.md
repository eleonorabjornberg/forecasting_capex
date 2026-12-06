# Failure analysis

Built by `python -m capex.failure` from `data/` and the cached filings in `data/raw/` (no network). The selected system is the baseline, capex / D&A (`reports/experiments.md`).

## 1. Which busts the baseline misses

Each bust firm's held-out firm-years, ranked within their own boom (1.0 is the highest score in the boom). A firm counts as missed when none of its positive firm-years reaches the top half.

| group          | firm                    |   firm_years |   first_year |   best_pct |   median_pct | missed   |
|:---------------|:------------------------|-------------:|-------------:|-----------:|-------------:|:---------|
| semi_fab       | Zilog                   |            4 |         1997 |       0.16 |         0.09 | True     |
| telecom_fiber  | WorldCom                |            3 |         1999 |       0.34 |         0.33 | True     |
| telecom_fiber  | Global Crossing         |            4 |         1997 |       0.49 |         0.06 | True     |
| telecom_fiber  | PSINet                  |            3 |         1998 |       0.52 |         0.40 | False    |
| telecom_fiber  | McLeodUSA               |            3 |         1998 |       0.53 |         0.51 | False    |
| telecom_fiber  | Winstar                 |            2 |         1998 |       0.69 |         0.64 | False    |
| telecom_fiber  | ICG Communications      |            3 |         1997 |       0.72 |         0.59 | False    |
| telecom_fiber  | XO / Nextlink           |            3 |         1999 |       0.76 |         0.42 | False    |
| telecom_fiber  | Exodus                  |            5 |         1996 |       0.84 |         0.77 | False    |
| merchant_power | Mirant                  |            5 |         1998 |       0.84 |         0.62 | False    |
| telecom_fiber  | Metromedia Fiber        |            1 |         1999 |       0.88 |         0.88 | False    |
| merchant_power | NRG                     |            3 |         2000 |       0.91 |         0.89 | False    |
| merchant_power | Calpine                 |            1 |         2002 |       0.92 |         0.92 | False    |
| telecom_fiber  | Williams Communications |            5 |         1997 |       0.96 |         0.65 | False    |
| telecom_fiber  | Teligent                |            5 |         1996 |       0.98 |         0.63 | False    |

3 of 15 bust firms are missed.

Survivors the baseline ranks highest, by boom:

| group          | firm             |   fiscal_year |   years_since_boom_start |   score |   pct_in_boom |
|:---------------|:-----------------|--------------:|-------------------------:|--------:|--------------:|
| telecom_fiber  | Metromedia Fiber |          1998 |                        3 |   74.97 |          1.00 |
| merchant_power | Calpine          |          2000 |                        1 |   20.96 |          1.00 |
| semi_fab       | RF Micro Devices |          1997 |                        3 |   21.41 |          1.00 |
| semi_fab       | RF Micro Devices |          1996 |                        2 |    9.55 |          0.99 |
| telecom_fiber  | Metromedia Fiber |          1995 |                        0 |   22.96 |          0.99 |
| merchant_power | Calpine          |          2001 |                        2 |   16.69 |          0.98 |
| semi_fab       | RF Micro Devices |          1999 |                        5 |    7.10 |          0.98 |
| merchant_power | Calpine          |          1999 |                        0 |   10.66 |          0.97 |
| telecom_fiber  | Qwest            |          1997 |                        2 |   17.07 |          0.95 |

Pooled AUC by boom stage:

| stage_bin   |   firm_years |   positives |   auc |
|:------------|-------------:|------------:|------:|
| 0 or before |       47.000 |       2.000 | 0.667 |
| 1 to 3      |      108.000 |      23.000 | 0.621 |
| 4 on        |      116.000 |      25.000 | 0.768 |

## 2. Features that change sign between booms

AUC of each feature alone within each boom (above 0.5: higher values go with more busts). Semiconductor fabs have one bust firm and are left out.

| feature                           |   telecom_fiber |   merchant_power |   semi_fab | flips   |
|:----------------------------------|----------------:|-----------------:|-----------:|:--------|
| capex_to_revenue                  |           0.670 |            0.716 |        nan | False   |
| capex_to_dna                      |           0.563 |            0.739 |        nan | False   |
| capex_growth_minus_revenue_growth |           0.573 |            0.463 |        nan | True    |
| asset_turnover                    |           0.373 |            0.396 |        nan | False   |
| implied_asset_life                |           0.349 |            0.460 |        nan | False   |
| funding_gap                       |           0.631 |            0.576 |        nan | False   |
| debt_growth                       |           0.563 |            0.368 |        nan | True    |
| roic                              |           0.385 |            0.395 |        nan | False   |
| wc_to_ta                          |           0.521 |            0.264 |        nan | True    |
| re_to_ta                          |           0.355 |            0.389 |        nan | False   |
| ebit_to_ta                        |           0.416 |            0.433 |        nan | False   |
| equity_to_liabilities             |           0.343 |            0.346 |        nan | False   |

## 3. Era break: XBRL as first filed against the latest filing

The past era uses each 10-K as filed. The panel's AI era takes the latest filing for each year, which includes restatements and reclassifications. Here every AI firm is rebuilt from the same cached facts with the first filing's value instead.

| field                             |   firm_years |   differ_over_1pct |   median_abs_change_if_differs |   only_one_rule_has_value |
|:----------------------------------|-------------:|-------------------:|-------------------------------:|--------------------------:|
| revenue                           |          178 |                  4 |                          0.191 |                         0 |
| capex                             |          178 |                  0 |                        nan     |                         0 |
| dna                               |          178 |                  4 |                          0.086 |                         0 |
| ppe_gross                         |          172 |                  3 |                          0.206 |                         0 |
| total_assets                      |          177 |                  0 |                        nan     |                         0 |
| capex_to_revenue                  |          178 |                  4 |                          0.161 |                         0 |
| capex_to_dna                      |          178 |                  4 |                          0.093 |                         0 |
| capex_growth_minus_revenue_growth |          177 |                  9 |                          0.071 |                         0 |
| asset_turnover                    |          177 |                  4 |                          0.191 |                         0 |
| implied_asset_life                |          172 |                  5 |                          0.131 |                         0 |
| funding_gap                       |          178 |                  3 |                          0.020 |                         0 |
| debt_growth                       |          161 |                  3 |                          0.037 |                         0 |
| roic                              |          176 |                  4 |                          0.072 |                         0 |

Firm-years whose capex / D&A moves by more than 1%:

| firm          |   fiscal_year |   capex |   capex_first |     dna |   dna_first |   capex_to_dna |   capex_to_dna_first |
|:--------------|--------------:|--------:|--------------:|--------:|------------:|---------------:|---------------------:|
| NRG           |          2022 |  367.00 |        367.00 |  720.00 |      634.00 |           0.51 |                 0.58 |
| NRG           |          2023 |  598.00 |        598.00 | 1295.00 |     1127.00 |           0.46 |                 0.53 |
| W.W. Grainger |          2021 |  255.00 |        255.00 |  187.00 |      185.00 |           1.36 |                 1.38 |
| W.W. Grainger |          2022 |  256.00 |        256.00 |  206.00 |      217.00 |           1.24 |                 1.18 |

H1 era AUC (no permutation test) with the AI side as first filed:

| layer                           |   era_auc_latest |   era_auc_as_filed |
|:--------------------------------|-----------------:|-------------------:|
| energy                          |            0.832 |              0.832 |
| chips                           |            0.764 |              0.764 |
| infrastructure                  |            0.750 |              0.751 |
| applications (negative control) |            0.970 |              0.970 |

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
| W.W. Grainger     | DepreciationAndAmortization / DepreciationDepletionAndAmortization             |                   1.34 |

## 5. Boom start moved by one year

The scorer places a firm among past builders at the same stage. With each AI layer's boom start one year earlier (-1) or later (+1):

| group           |   start |   shift |   firm_years |   spearman |   mean_abs_change |   max_abs_change |
|:----------------|--------:|--------:|-------------:|-----------:|------------------:|-----------------:|
| ai_applications |    2022 |      -1 |           45 |      0.851 |             0.043 |            0.225 |
| ai_applications |    2022 |       1 |           45 |      0.878 |             0.029 |            0.143 |
| ai_chips        |    2017 |      -1 |           20 |      0.972 |             0.106 |            0.458 |
| ai_chips        |    2017 |       1 |           20 |      0.929 |             0.106 |            0.414 |
| ai_datacenter   |    2023 |      -1 |           38 |      0.867 |             0.078 |            0.153 |
| ai_datacenter   |    2023 |       1 |           38 |      0.949 |             0.079 |            0.156 |
| ai_energy       |    2022 |      -1 |           15 |      0.483 |             0.062 |            0.175 |
| ai_energy       |    2022 |       1 |           15 |      0.659 |             0.034 |            0.106 |

