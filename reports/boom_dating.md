# Boom dates estimated from the data

Runs inside `python -m capex.build`, which uses the result for years_since_boom_start.
    python -m capex.boom_dating     # re-estimate alone from data/history.csv

Rule (no hand-set threshold): a boom is capex running ahead of the depreciation of the
existing asset base, so the series is the group's aggregate capex / D&A (sum over firms
reporting both, at least three firms a year). The model is a square wave on
log(capex / D&A): a normal level, a higher boom level from the start year up to the end
year, then the normal level again. The end may fall after the data ends (a boom still
running). Start and end are the pair that fits best by least squares; the only constraint
is that each segment holds at least two years. This is the "epidemic" change-point model
(Levin and Kline 1985); unlike a single break fitted up to the peak, one spike year cannot
decide it.

Uncertainty: the set of start years whose best fit is close to the overall best (profile
likelihood, chi-square 1 df at 90%), and a permutation p-value for "there is a boom at
all". Robustness: the same fit on the median firm's ratio, which no single large firm
drives.

## Estimates

| era   | group           | years_used   |   start | end     | start_set90   |   p_value |   normal_ratio |   boom_ratio |   start_median_firm | end_median_firm   | start_set90_median_firm   |   p_median_firm | note   |
|:------|:----------------|:-------------|--------:|:--------|:--------------|----------:|---------------:|-------------:|--------------------:|:------------------|:--------------------------|----------------:|:-------|
| ai    | ai_applications | 2009-2025    |    2011 | 2018    | 2011-2011     |    0.0025 |          0.433 |        0.781 |                2011 | 2019              | 2011-2015                 |          0.091  |        |
| ai    | ai_chips        | 2009-2025    |    2011 | ongoing | 2011-2016     |    0.012  |          0.843 |        1.61  |                2016 | ongoing           | 2016-2016                 |          0.0015 |        |
| ai    | ai_datacenter   | 2009-2025    |    2021 | ongoing | 2020-2021     |    0.004  |          1.37  |        2.19  |                2021 | ongoing           | 2021-2021                 |          0.0055 |        |
| ai    | ai_energy       | 2020-2025    |    2022 | ongoing | 2022-2023     |    0.062  |          0.434 |        0.792 |                2022 | ongoing           | 2022-2023                 |          0.0685 |        |
| ai    | control_ai      | 2009-2025    |    2011 | 2016    | 2011-2012     |    0.197  |          1.02  |        1.13  |                2022 | 2023              | 2021-2023                 |          0.418  |        |
| past  | control_past    | 1991-2002    |    1993 | 1995    | 1993-1995     |    0.918  |          1.4   |        1.62  |                1993 | 1997              | 1993-1995                 |          0.577  |        |
| past  | merchant_power  | 1994-2002    |    1999 | ongoing | 1999-1999     |    0.0165 |          1.64  |        3.67  |                1997 | ongoing           | 1997-1997                 |          0.0065 |        |
| past  | semi_fab        | 1991-2002    |    1993 | 1997    | 1993-1993     |    0.0135 |          1.14  |        2.22  |                1994 | 1997              | 1993-1994                 |          0.0145 |        |
| past  | telecom_fiber   | 1992-2002    |    1996 | 2000    | 1996-1996     |    0.019  |          1.11  |        2.5   |                1996 | 2000              | 1994-1996                 |          0.0095 |        |

## Start year used for years_since_boom_start

A group keeps its own estimate when the boom is significant (p < p_max) and still running when the panel window opens. Every other group (controls, and groups whose only boom ended earlier) gets its era's reference year: the median of the qualifying starts in that era, so it is lined up with the booms it is compared against.

| era   | group           |   boom_start | rule                                            |
|:------|:----------------|-------------:|:------------------------------------------------|
| ai    | ai_applications |         2021 | era reference (median of own estimates in ai)   |
| ai    | ai_chips        |         2011 | own estimate                                    |
| ai    | ai_datacenter   |         2021 | own estimate                                    |
| ai    | ai_energy       |         2022 | own estimate                                    |
| ai    | control_ai      |         2021 | era reference (median of own estimates in ai)   |
| past  | control_past    |         1996 | era reference (median of own estimates in past) |
| past  | merchant_power  |         1999 | own estimate                                    |
| past  | semi_fab        |         1993 | own estimate                                    |
| past  | telecom_fiber   |         1996 | own estimate                                    |

## Group aggregate capex / D&A by year

|   fiscal_year |   ai_applications |   ai_chips |   ai_datacenter |   ai_energy |   control_ai |   control_past |   merchant_power |   semi_fab |   telecom_fiber |
|--------------:|------------------:|-----------:|----------------:|------------:|-------------:|---------------:|-----------------:|-----------:|----------------:|
|          1991 |            nan    |     nan    |          nan    |      nan    |       nan    |           2.14 |           nan    |       0.98 |          nan    |
|          1992 |            nan    |     nan    |          nan    |      nan    |       nan    |           2.2  |           nan    |       1.78 |            1.09 |
|          1993 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.72 |           nan    |       2.11 |            1.07 |
|          1994 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.55 |             1    |       2.38 |            1.72 |
|          1995 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.58 |             1.49 |       2.76 |            1.05 |
|          1996 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.48 |             2.21 |       2.09 |            2.16 |
|          1997 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.42 |             1.74 |       1.87 |            3.24 |
|          1998 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.31 |             2.05 |       1.23 |            2.2  |
|          1999 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.21 |             3.27 |       0.99 |            2.76 |
|          2000 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.17 |             3.9  |       1.41 |            2.3  |
|          2001 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.06 |             4.55 |       1.1  |            1.5  |
|          2002 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.09 |             3.13 |       0.78 |            0.6  |
|          2009 |              0.62 |       0.74 |            1.63 |      nan    |         1.12 |         nan    |           nan    |     nan    |          nan    |
|          2010 |              0.65 |       0.97 |            1.21 |      nan    |         1.13 |         nan    |           nan    |     nan    |          nan    |
|          2011 |              0.81 |       1.7  |            1.34 |      nan    |         1.16 |         nan    |           nan    |     nan    |          nan    |
|          2012 |              0.89 |       1.39 |            1.57 |      nan    |         1.1  |         nan    |           nan    |     nan    |          nan    |
|          2013 |              0.8  |       1.31 |            1.36 |      nan    |         1.13 |         nan    |           nan    |     nan    |          nan    |
|          2014 |              0.7  |       1.29 |            1.36 |      nan    |         1.15 |         nan    |           nan    |     nan    |          nan    |
|          2015 |              0.71 |       1.04 |            1.11 |      nan    |         1.15 |         nan    |           nan    |     nan    |          nan    |
|          2016 |              0.97 |       1.62 |            1.31 |      nan    |         1.09 |         nan    |           nan    |     nan    |          nan    |
|          2017 |              0.7  |       1.54 |            1.31 |      nan    |         0.96 |         nan    |           nan    |     nan    |          nan    |
|          2018 |              0.71 |       1.96 |            1.42 |      nan    |         0.93 |         nan    |           nan    |     nan    |          nan    |
|          2019 |              0.43 |       1.75 |            1.24 |      nan    |         0.98 |         nan    |           nan    |     nan    |          nan    |
|          2020 |              0.38 |       1.37 |            1.64 |        0.53 |         0.88 |         nan    |           nan    |     nan    |          nan    |
|          2021 |              0.34 |       1.78 |            2.01 |        0.36 |         0.93 |         nan    |           nan    |     nan    |          nan    |
|          2022 |              0.44 |       2.01 |            1.99 |        0.65 |         1.06 |         nan    |           nan    |     nan    |          nan    |
|          2023 |              0.39 |       2.16 |            1.74 |        0.81 |         1.13 |         nan    |           nan    |     nan    |          nan    |
|          2024 |              0.4  |       1.91 |            2.36 |        0.76 |         1.11 |         nan    |           nan    |     nan    |          nan    |
|          2025 |              0.35 |       1.72 |            3.04 |        0.98 |         1.07 |         nan    |           nan    |     nan    |          nan    |

## Firms per group-year

|   fiscal_year |   ai_applications |   ai_chips |   ai_datacenter |   ai_energy |   control_ai |   control_past |   merchant_power |   semi_fab |   telecom_fiber |
|--------------:|------------------:|-----------:|----------------:|------------:|-------------:|---------------:|-----------------:|-----------:|----------------:|
|          1991 |               nan |        nan |             nan |         nan |          nan |              7 |              nan |          5 |             nan |
|          1992 |               nan |        nan |             nan |         nan |          nan |              7 |              nan |          7 |               3 |
|          1993 |               nan |        nan |             nan |         nan |          nan |              8 |              nan |          7 |               3 |
|          1994 |               nan |        nan |             nan |         nan |          nan |              8 |                3 |         10 |               6 |
|          1995 |               nan |        nan |             nan |         nan |          nan |              8 |                5 |         10 |               8 |
|          1996 |               nan |        nan |             nan |         nan |          nan |              8 |                6 |         13 |              12 |
|          1997 |               nan |        nan |             nan |         nan |          nan |              9 |                6 |         15 |              13 |
|          1998 |               nan |        nan |             nan |         nan |          nan |              9 |                7 |         15 |              14 |
|          1999 |               nan |        nan |             nan |         nan |          nan |              9 |                9 |         17 |              13 |
|          2000 |               nan |        nan |             nan |         nan |          nan |              9 |                9 |         17 |              12 |
|          2001 |               nan |        nan |             nan |         nan |          nan |              7 |                9 |         17 |               9 |
|          2002 |               nan |        nan |             nan |         nan |          nan |              6 |                8 |         17 |               7 |
|          2009 |                 3 |          4 |               5 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2010 |                 5 |          4 |               6 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2011 |                 5 |          4 |               6 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2012 |                 5 |          3 |               6 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2013 |                 5 |          3 |               6 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2014 |                 5 |          3 |               6 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2015 |                 5 |          3 |               6 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2016 |                 5 |          3 |               6 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2017 |                 6 |          3 |               6 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2018 |                 9 |          3 |               6 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2019 |                 9 |          3 |               6 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2020 |                 9 |          3 |               6 |           3 |           12 |            nan |              nan |        nan |             nan |
|          2021 |                 9 |          4 |               7 |           3 |           12 |            nan |              nan |        nan |             nan |
|          2022 |                 9 |          4 |               7 |           3 |           12 |            nan |              nan |        nan |             nan |
|          2023 |                 9 |          4 |               8 |           3 |           12 |            nan |              nan |        nan |             nan |
|          2024 |                 9 |          4 |               8 |           3 |           12 |            nan |              nan |        nan |             nan |
|          2025 |                 9 |          4 |               8 |           3 |           12 |            nan |              nan |        nan |             nan |
