# Evaluation review

Giovanni Pellegrino, evaluation role, 2026-12-10. Commit reviewed: `aace076` (main on 2026-12-08). Carried out with Claude as an AI assistant; see `AI_USE.md`, round 27.

Two checks: the reproducibility test the brief asks for (someone else clones the commit, follows only the README and reproduces the principal results), and a cross-check of `bust_label` against an independent bankruptcy panel built from original SEC filings. Nothing in the pipeline was changed; the findings below are recommendations.

## 1. Reproducibility test

**Setup.** An empty folder, a clone of `aace076`, and only the README's steps. One deviation: the machine had Python 3.14.6, not 3.12, so the check also tests whether the results survive a newer Python. All eight pinned requirements installed unchanged. `SEC_USER_AGENT` was set to a generic research contact. Machine: an Apple-silicon Mac (arm64).

| Step | Result | Time |
|---|---|---|
| venv and `pip install -r requirements.txt` | pinned versions installed | 1 min 41 s |
| `make data` | 765 files cached (728 requests on the completed attempt). The first attempt stopped on a dropped network connection; rerunning resumed from the cache | 5 min |
| `python -m capex.build --offline` | rebuilt with no network requests | 2 min 9 s |
| `make test` | 110 passed | 23 s |
| `python -m capex.model` | ran | 19 s |
| `python -m capex.similarity` | ran | 4 min 28 s |
| `python -m capex.failure`, offline scorer (Meta, infrastructure) | ran | under 1 min |

**Principal results reproduced exactly.** Baseline B0 pooled AUC 0.722 (90% interval 0.612 to 0.818), selected; M4 0.671; H1 era AUCs 0.832 (energy), 0.764 (chips) and 0.758 (data centers). `data/experiments.csv`, `reports/experiments.md`, `data/h1_h2.csv` and `reports/h1_h2.md` are identical byte for byte.

**Four files differed.** None changes a result:

- `reports/data_quality.md`: only the build date line, as in the 2026-12-08 check.
- `data/oof_predictions.csv`: one value, Winstar FY1996 under M5, 4.08003e-05 against 4.08002e-05, a difference in the sixth significant digit from floating-point arithmetic on another Python and processor. No AUC changes.
- `reports/boom_dating.md`: the same words with different line breaks. The report takes a paragraph from the docstring of `choose_starts` and joins its lines with `.replace("\n    ", " ")`. Python 3.13 and later strip docstring indentation when compiling, so that pattern no longer matches and the line breaks stay. **Fixed:** the lines are now joined on any whitespace, which gives the same paragraph on every Python version.
- `reports/failure_analysis.md`: two survivor rows that tie at a within-boom percentile of exactly 1.00 (Calpine FY2000 and RF Micro Devices FY1997) came out in the other order. `sort_values` defaults to an unstable sort, and numpy's sort orders ties differently on different processors. **Fixed:** the survivor table now uses a stable sort, which keeps the committed order.

**After the two fixes,** a rebuild on Python 3.14 (`capex.build --offline`, `capex.model`, `capex.failure`) reproduces every file in `data/` and `reports/` byte for byte, except the build date line and the one sixth-digit value above, and the 110 tests pass.

**A smaller README point.** The README says `python -m capex.boom_dating` re-runs boom dating alone. Run that way, it rewrites `reports/boom_dating.md` without its "Start year used" section, because only the full build passes the chosen start years to the report. `make data` writes the complete report. This was left unchanged.

## 2. Bankruptcy label cross-check

**Independent panel.** A separate three-year bust-risk analysis built from original SEC filings: 32 issuers in fiber, merchant power and early data centers, one or two firm-years each (mostly FY2000 10-Ks). A bankruptcy is a petition date taken from the issuer's own 8-K; its absence rests on a same-issuer SEC filing dated after the window. It uses a three-year window from the first trading session after the 10-K, close to this repository's rule (a petition within 3 years after the firm-year's own 10-K). It was built for a stock-holder question, so it also stops counting when the original shares stop trading.

**Overlap.** 14 issuers and 15 firm-years are in both panels.

| Firm-year | This repository | Independent panel | Petition date (both) |
|---|---|---|---|
| WorldCom FY2000 | 1 | 1 | 2002-07-21 |
| Global Crossing FY1999 | 1 | 1 | 2002-01-28 |
| Global Crossing FY2000 | 1 | 1 | 2002-01-28 |
| Williams Communications FY2000 | 1 | 1 | 2002-04-22 |
| Exodus FY2000 | 1 | 1 | 2001-09-26 |
| Mirant FY2002 | 1 | 1 | 2003-07-14 |
| Calpine FY2002 | 1 | 1 | 2005-12-20 |
| Level 3 FY2001 | 0 | 0 | none |
| Qwest FY2000 | 0 | 0 | none |
| Broadwing FY2002 | 0 | 0 | none |
| AES FY2001 | 0 | 0 | none |
| Dynegy FY2001 | 0 | 0 | none |
| Reliant Resources FY2001 | 0 | 0 | none in window |
| NRG FY2000 | 1 | blank | 2003-05-14 |
| Williams Communications FY2001 | 1 | excluded | 2002-04-22 |

**Agreement.** On the 13 firm-years both panels label, every label agrees and every petition date is the same day. Metromedia Fiber's petition (2002-05-20) also matches, down to the 8-K accession (`0000950142-02-000496`).

**Two differences, both from definitions rather than errors.**

- *NRG FY2000.* Xcel's exchange retired NRG's public shares on 2002-06-03, before the 2003-05-14 petition, so the stock-holder panel stops there. For this repository's user, a lender, NRG's own petition is the event that matters, and `bust_label` = 1 is the right label for that target.
- *Williams Communications FY2001.* The 10-K was filed on 2002-04-01 and the petition followed 21 days later. The label is correct under the repository's rule (the 10-K came before the petition), but a credit analyst reading that 10-K would already see the default coming, so the row adds little forecasting signal. A sensitivity that drops positives whose 10-K came within, say, 90 days of the petition would show whether such rows lift the held-out AUC.

## 3. Coverage findings

**Metromedia Fiber FY2000 is missing.** Its FY2000 10-K (`0000912057-01-505707`, filed 2001-03-30) is listed in `reports/data_quality.md` with units "unknown" for all three statements, and no FY2000 row reaches `data/panel.csv`. Its statements (pages F-2 to F-4) are stated in thousands. Read by hand, in $ millions: revenue 188.2, capex 1,749.8 (fiber network 1,716.7 plus other property 33.1), operating cash flow 53.9, D&A 178.5, total assets 6,252.3, debt 2,650.7. The petition came 1.14 years after that 10-K, so the row would be a positive, with capex / revenue of 9.3, at the peak of the boom.

It also explains a line in `reports/bust_label.md`: the horizon search lists Metromedia Fiber as missed at horizons of 1 and 2 years only because FY2000 is absent. With the row, a 2-year horizon would miss only Calpine, so the chosen 3-year horizon does not change.

**Three bankrupt builders are outside the roster.** Each filed 10-Ks with exchange-listed common stock and filed for bankruptcy inside the bust wave.

| Firm | Group it would join | Petition | 8-K |
|---|---|---|---|
| Enron | merchant_power | 2001-12-02 | https://www.sec.gov/Archives/edgar/data/1024401/000102440101500046/ene8-k1214.txt |
| Genuity | telecom_fiber | 2002-11-27 | https://www.sec.gov/Archives/edgar/data/1110794/000115752302001601/a4301279.txt |
| Globix | telecom_fiber (hosting, like Exodus) | 2002-03-01 | https://www.sec.gov/Archives/edgar/data/1003111/000095013002001275/d8k.txt |

The label now has 15 bankrupt firms and 50 positive firm-years among 367 labeled past-era firm-years. Adding these three firms and the Metromedia year would add at least four positive firm-years. Which way that moves the held-out AUC is not known without a rerun. Enron and Genuity have capex / revenue far apart (0.02 and 1.15 in FY2000), so they would not simply confirm the baseline.

## 4. What this means

- The bankruptcy label holds up where two independent builds overlap: same labels, same dates.
- The positive set is somewhat smaller than the bust wave it is meant to cover: one missing firm-year from a units problem, and three bankrupt builders not on the roster.
- None of this was rerun through the experiments today. The recommendations are, in order: fix the Metromedia Fiber units, add Enron, Genuity and Globix through `firms.yaml`, rerun `make data` and the experiments, and add the near-petition sensitivity.
