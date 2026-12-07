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
all" from 20,000 shuffles. Each series draws its shuffles from a seed fixed by its own name,
and fits equal up to rounding count as ties, so the p-values are the same on every machine
and one group's data cannot move another group's result. Robustness: the same fit on the median firm's ratio, which no single large firm
drives.

## Estimates

| era   | group           | years_used   |   start | end     | start_set90   |   p_value |   p_floor |   normal_ratio |   boom_ratio |   start_median_firm | end_median_firm   | start_set90_median_firm   |   p_median_firm |   p_floor_median_firm | note   |
|:------|:----------------|:-------------|--------:|:--------|:--------------|----------:|----------:|---------------:|-------------:|--------------------:|:------------------|:--------------------------|----------------:|----------------------:|:-------|
| ai    | ai_applications | 2009-2025    |    2011 | 2018    | 2011-2011     |   0.0004  |   0.0005  |          0.394 |        0.74  |                2011 | 2022              | 2011-2012                 |         0.0532  |                0.0001 |        |
| ai    | ai_chips        | 2009-2025    |    2016 | ongoing | 2016-2018     |   0.00905 |   0.00045 |          1.04  |        1.59  |                2017 | ongoing           | 2016-2017                 |         0.00055 |                0.0001 |        |
| ai    | ai_datacenter   | 2009-2025    |    2013 | ongoing | 2013-2021     |   0.00155 |   0.0011  |          0.8   |        1.58  |                2023 | ongoing           | 2021-2023                 |         0.0211  |                0.0178 |        |
| ai    | ai_energy       | 2020-2025    |    2022 | ongoing | 2022-2023     |   0.0636  |   0.0676  |          0.434 |        0.801 |                2022 | ongoing           | 2022-2023                 |         0.0662  |                0.0676 |        |
| ai    | control_ai      | 2009-2025    |    2011 | 2016    | 2011-2012     |   0.133   |   0.00055 |          1.01  |        1.13  |                2022 | 2023              | 2022-2023                 |         0.521   |                0.0938 |        |
| past  | control_past    | 1991-2002    |    1993 | 1994    | 1993-1993     |   0.981   |   0.123   |          1.44  |        1.61  |                1993 | 1995              | 1993-1996                 |         0.925   |                0.0329 |        |
| past  | merchant_power  | 1993-2002    |    1999 | ongoing | 1999-2000     |   0.0192  |   0.0205  |          1.63  |        3.36  |                1999 | ongoing           | 1998-1999                 |         0.0471  |                0.0205 |        |
| past  | semi_fab        | 1991-2002    |    1993 | 1997    | 1993-1993     |   0.013   |   0.00625 |          1.13  |        2.2   |                1994 | 1997              | 1993-1994                 |         0.0121  |                0.0135 |        |
| past  | telecom_fiber   | 1992-2002    |    1997 | 2000    | 1996-1997     |   0.0144  |   0.0158  |          1.24  |        3.17  |                1995 | 2000              | 1994-1996                 |         0.0057  |                0.0051 |        |

## Start year used for years_since_boom_start

The estimate on the median firm's capex / D&A is used (decision 2026-12-05): unlike the group aggregate, a few large firms cannot move it, and it gave the same AI-era starts whichever year the data window opened. A group keeps its own estimate when the boom is significant and still running when the panel window opens. Significant means p < p_max, or, when the series is too short for a boom of the fitted shape to reach p_max even as a clean step (AI energy: last four of six years, smallest possible p about 0.07), p no higher than that clean step's (decision 2026-12-05). Every other group (controls, and groups whose only boom ended earlier) gets its era's reference year: the median of the qualifying starts in that era, so it is lined up with the booms it is compared against.

| era   | group           |   boom_start | rule                                            |
|:------|:----------------|-------------:|:------------------------------------------------|
| ai    | ai_applications |         2022 | era reference (median of own estimates in ai)   |
| ai    | ai_chips        |         2017 | own estimate                                    |
| ai    | ai_datacenter   |         2023 | own estimate                                    |
| ai    | ai_energy       |         2022 | own estimate                                    |
| ai    | control_ai      |         2022 | era reference (median of own estimates in ai)   |
| past  | control_past    |         1995 | era reference (median of own estimates in past) |
| past  | merchant_power  |         1999 | own estimate                                    |
| past  | semi_fab        |         1994 | own estimate                                    |
| past  | telecom_fiber   |         1995 | own estimate                                    |

## Group aggregate capex / D&A by year

|   fiscal_year |   ai_applications |   ai_chips |   ai_datacenter |   ai_energy |   control_ai |   control_past |   merchant_power |   semi_fab |   telecom_fiber |
|--------------:|------------------:|-----------:|----------------:|------------:|-------------:|---------------:|-----------------:|-----------:|----------------:|
|          1991 |            nan    |     nan    |          nan    |      nan    |       nan    |           2.26 |           nan    |       0.95 |          nan    |
|          1992 |            nan    |     nan    |          nan    |      nan    |       nan    |           2.24 |           nan    |       1.78 |            1.24 |
|          1993 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.78 |             2.01 |       2.07 |            1.23 |
|          1994 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.46 |             1.57 |       2.32 |            1.65 |
|          1995 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.44 |             1.39 |       2.71 |            1.14 |
|          1996 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.45 |             1.77 |       2.1  |            1.78 |
|          1997 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.43 |             1.33 |       1.88 |            3.4  |
|          1998 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.29 |             1.8  |       1.24 |            3.39 |
|          1999 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.21 |             2.5  |       1    |            3.09 |
|          2000 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.21 |             3.49 |       1.37 |            2.84 |
|          2001 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.13 |             4.64 |       1.04 |            1.53 |
|          2002 |            nan    |     nan    |          nan    |      nan    |       nan    |           1.18 |             3.16 |       0.78 |            0.57 |
|          2009 |              0.5  |       0.7  |            0.84 |      nan    |         1.12 |         nan    |           nan    |     nan    |          nan    |
|          2010 |              0.54 |       0.93 |            0.63 |      nan    |         1.12 |         nan    |           nan    |     nan    |          nan    |
|          2011 |              0.72 |       1.52 |            0.81 |      nan    |         1.15 |         nan    |           nan    |     nan    |          nan    |
|          2012 |              0.81 |       1.2  |            0.95 |      nan    |         1.1  |         nan    |           nan    |     nan    |          nan    |
|          2013 |              0.75 |       1.11 |            1.19 |      nan    |         1.13 |         nan    |           nan    |     nan    |          nan    |
|          2014 |              0.66 |       1.09 |            1.37 |      nan    |         1.14 |         nan    |           nan    |     nan    |          nan    |
|          2015 |              0.67 |       0.94 |            1.16 |      nan    |         1.15 |         nan    |           nan    |     nan    |          nan    |
|          2016 |              0.94 |       1.36 |            1.27 |      nan    |         1.09 |         nan    |           nan    |     nan    |          nan    |
|          2017 |              0.71 |       1.36 |            1.31 |      nan    |         0.94 |         nan    |           nan    |     nan    |          nan    |
|          2018 |              0.7  |       1.72 |            1.58 |      nan    |         0.9  |         nan    |           nan    |     nan    |          nan    |
|          2019 |              0.43 |       1.55 |            1.32 |      nan    |         0.96 |         nan    |           nan    |     nan    |          nan    |
|          2020 |              0.38 |       1.22 |            1.56 |        0.53 |         0.86 |         nan    |           nan    |     nan    |          nan    |
|          2021 |              0.33 |       1.6  |            1.93 |        0.36 |         0.92 |         nan    |           nan    |     nan    |          nan    |
|          2022 |              0.4  |       1.84 |            1.86 |        0.66 |         1.04 |         nan    |           nan    |     nan    |          nan    |
|          2023 |              0.35 |       1.97 |            1.65 |        0.84 |         1.11 |         nan    |           nan    |     nan    |          nan    |
|          2024 |              0.36 |       1.79 |            2.21 |        0.76 |         1.09 |         nan    |           nan    |     nan    |          nan    |
|          2025 |              0.32 |       1.66 |            2.89 |        0.98 |         1.05 |         nan    |           nan    |     nan    |          nan    |

## Firms per group-year

|   fiscal_year |   ai_applications |   ai_chips |   ai_datacenter |   ai_energy |   control_ai |   control_past |   merchant_power |   semi_fab |   telecom_fiber |
|--------------:|------------------:|-----------:|----------------:|------------:|-------------:|---------------:|-----------------:|-----------:|----------------:|
|          1991 |               nan |        nan |             nan |         nan |          nan |              8 |              nan |          5 |             nan |
|          1992 |               nan |        nan |             nan |         nan |          nan |              9 |              nan |          7 |               3 |
|          1993 |               nan |        nan |             nan |         nan |          nan |             10 |                3 |          7 |               3 |
|          1994 |               nan |        nan |             nan |         nan |          nan |             12 |                5 |         10 |               6 |
|          1995 |               nan |        nan |             nan |         nan |          nan |             12 |                6 |         10 |               9 |
|          1996 |               nan |        nan |             nan |         nan |          nan |             12 |                7 |         13 |              12 |
|          1997 |               nan |        nan |             nan |         nan |          nan |             12 |                7 |         15 |              14 |
|          1998 |               nan |        nan |             nan |         nan |          nan |             12 |                8 |         15 |              14 |
|          1999 |               nan |        nan |             nan |         nan |          nan |             12 |               10 |         16 |              14 |
|          2000 |               nan |        nan |             nan |         nan |          nan |             12 |                9 |         17 |              12 |
|          2001 |               nan |        nan |             nan |         nan |          nan |             12 |                9 |         17 |               9 |
|          2002 |               nan |        nan |             nan |         nan |          nan |             12 |                8 |         17 |               8 |
|          2009 |                 3 |          4 |               5 |         nan |           11 |            nan |              nan |        nan |             nan |
|          2010 |                 5 |          4 |               6 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2011 |                 5 |          4 |               6 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2012 |                 5 |          4 |               6 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2013 |                 5 |          4 |               7 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2014 |                 5 |          4 |               7 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2015 |                 5 |          4 |               7 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2016 |                 5 |          4 |               7 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2017 |                 6 |          4 |               7 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2018 |                 9 |          4 |               7 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2019 |                 9 |          4 |               7 |         nan |           12 |            nan |              nan |        nan |             nan |
|          2020 |                 9 |          4 |               7 |           3 |           12 |            nan |              nan |        nan |             nan |
|          2021 |                 9 |          4 |               7 |           3 |           12 |            nan |              nan |        nan |             nan |
|          2022 |                 9 |          4 |               7 |           3 |           12 |            nan |              nan |        nan |             nan |
|          2023 |                 9 |          4 |               8 |           3 |           12 |            nan |              nan |        nan |             nan |
|          2024 |                 9 |          4 |               8 |           3 |           12 |            nan |              nan |        nan |             nan |
|          2025 |                 9 |          4 |               8 |           3 |           12 |            nan |              nan |        nan |             nan |
