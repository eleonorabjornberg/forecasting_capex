# Failure analysis

What goes wrong with the selected score (capex / D&A, the baseline B0), and how far the results depend on choices the data cannot settle. The tables are in `reports/failure_analysis.md`, built by `python -m capex.failure` with no network requests once `make data` has filled the cache in `data/raw/`.

## A data error the error slice found

The first run listed Global Crossing as a missed bust, ranked at the 2nd percentile of its boom in FY1997 and FY1998, with capex of exactly 0. Its FY1998 10-K reports "Cash paid for construction in progress and capacity available for sale" of $414.0m (FY1998) and $428.7m (FY1997, from inception in March). The parser had no label for that line, so it fell back to the FY1999 10-K, whose comparative columns show "--" under "Purchases of property and equipment". The label is now in the parser. An offline rebuild changed only those two values and the features built on them (3 panel rows); no label and no boom start moved.

The fix moved the experiment results more than two firm-years should:

| | Before | After |
|---|---|---|
| B0 pooled AUC | 0.682 | 0.722 |
| B0 within telecom | 0.563 | 0.617 |
| M1 pooled AUC | 0.700 | 0.649 |
| M1 minus baseline | +0.018 | -0.074 |
| Selected system | B0 | B0 |

With 50 positive firm-years, 15 bust firms and three booms, a single firm moves the AUC by several points. Every AUC in this project should be read with its interval (B0: 0.612 to 0.818).

## Busts the label leaves out

The evaluation review (`reports/evaluation_review.md`, section 3) checked the label against an independent bankruptcy panel. Where the two overlap, every label and petition date agrees. It also found busts that the panel does not hold:

| Firm | Group | Petition | Why it is missing |
|---|---|---|---|
| Enron | merchant power | 2001-12-02 | not in the roster |
| Genuity | telecom fiber | 2002-11-27 | not in the roster |
| Globix | telecom fiber | 2002-03-01 | not in the roster |
| Metromedia Fiber FY2000 | telecom fiber | 2002-05-20 | statement units not read, so the firm-year never reaches the panel |

Together they would add at least four positive firm-years to the 50. The experiments were not rerun with them before submission, so their effect on the AUC is unknown, and it need not favor the baseline. Metromedia Fiber FY2000, read by hand from its 10-K, has capex / D&A of 9.8 (capex 1,749.8m, D&A 178.5m), three times the telecom median of 3.14, so it would most likely rank high. Enron and Genuity are far apart on capex / revenue (0.02 and 1.15 in FY2000); their capex / D&A has not been computed. The next steps are to fix the Metromedia units, add the three firms through `firms.yaml` and rerun `make data` and the experiments.

## Which busts the score misses

Three of the 15 bust firms never reach the top half of their own boom:

- **Zilog** (semiconductors, petition February 2002): capex / D&A fell from 2.42 in FY1996 to 0.16 in FY1999. It had stopped building years before it filed, so a score that looks for over-building cannot see it. This is the demo failure case.
- **WorldCom** (petition July 2002): its ratio stayed between 1.3 and 2.0 in the labeled years, below the telecom median of 3.14.
- **PSINet**: best rank 0.49, just under the line.

The survivors the score ranks highest are mostly firms that did fail, later than the label allows: Calpine FY1999 to FY2001 (petition December 2005, more than 3 years after those 10-Ks) and Metromedia Fiber FY1995 and FY1998 (petition May 2002; the FY1998 10-K was filed in March 1999, 3.2 years earlier). RF Micro Devices and Qwest are the true false alarms. The 3-year horizon, not the score, makes some of these errors.

By stage, the pooled AUC is 0.67 at stage 0 or before (2 positives), 0.71 at stages 1 to 3 and 0.77 from stage 4 on. The score works best late in a boom, while most AI firms are at stages -2 to 4.

## Why the fitted models do worse than one ratio

Within each boom, several features point in opposite directions. Debt growth has an AUC of 0.56 in telecom and 0.37 in merchant power; working capital to assets 0.52 and 0.26; capex growth minus revenue growth 0.55 and 0.46. A model trained on two booms learns the sign of those two and applies it to the third, which is why the credit models (M2, M3, M5) score below 0.5 pooled. capex / revenue, capex / D&A and the funding gap point the same way in both booms.

## Era break

Both eras use each 10-K as filed: where several 10-Ks report a year, the first one's value is kept (decision of 2026-12-07). Rebuilding every AI firm from the latest filing instead, which includes restatements: capex never differs, D&A differs by more than 1% in 4 of 178 firm-years (NRG FY2022 and FY2023, W.W. Grainger FY2021 and FY2022), and the H1 era AUCs do not change at the third decimal (`reports/failure_analysis.md`, section 3). Restatements do not drive the H1 result.

What this test cannot reach: the past era reads statement text and EX-27, the AI era reads XBRL tags, and before 2002 goodwill was amortized and so sat inside D&A. Both can shift capex / D&A between eras, and the data here has no way to separate them.

## What D&A measures

D&A in a tag can include the amortization of acquired intangibles. Broadcom (not in the panel, scored live with `capex.score`) shows D&A of $529m in FY2022, $3,749m in FY2023 and $9,860m in FY2024 as acquisition amortization enters, so its capex / D&A drops from 0.80 to 0.06 for an accounting reason. Inside the panel, Texas Instruments, Equinix and W.W. Grainger change D&A tags within the window, and CoreWeave's D&A grows 8.4 times in a year (a real fleet build-out).

## Boom start moved by a year

The scorer compares a firm with past builders at the same stage, so its percentile depends on the estimated AI boom start. Moving each start one year either way keeps the ranking of firm-years close for chips, data centers and applications (Spearman 0.87 to 0.97). For energy it does not (0.44 and 0.56). Energy's start is the least certain of all: six years of data, and a median-firm p-value of 0.066, accepted only because it is under the 0.068 floor a six-year series can reach.

## The honest demo failure

Score Zilog's FY1999 firm-year: capex / D&A 0.16, near the bottom of its boom, and it filed for bankruptcy 1.9 years after that 10-K (filed March 2000). Score Broadcom live: a ratio of 0.07 says it is not building, while its D&A is mostly the amortization of an acquisition. Both show the same limit: the score sees one way to fail, building faster than the assets wear out, and it is blind to firms that fail by shrinking or that grow by buying.
