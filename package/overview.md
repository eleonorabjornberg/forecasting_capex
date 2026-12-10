# Final System and Evidence Package

**Eleonora Björnberg, Giovanni Pellegrino, Tedo Gulashvili and Jean De Leusse** · AI and Machine Learning capstone · December 2026

| | |
|---|---|
| Repository | {{repo_url}} |
| Commit | `{{commit}}` {{tag}} |
| PDF built | {{date}} by `python package/build.py` |

## Summary

The AI build-out is often compared with the telecom, merchant power and semiconductor booms of 1995-2002, which ended in overcapacity and a wave of bankruptcies. This project tests that comparison on the firms' own SEC filings and turns it into a tool for one user: a credit analyst who lends to AI infrastructure builders and, after each 10-K, decides which builders go on a watch list for closer review.

The data are 557 firm-years of 89 firms, built from 10-K filings as first filed: 53 firms in the past era (FY1995-2002, from EX-27 schedules and statement text) and 36 in the AI era (FY2021-25, from XBRL). The target, `bust_label`, is a bankruptcy petition within 3 years of the 10-K; 15 of the past builders filed one, giving 50 positive firm-years. Every value carries its source filing.

Models were validated leave-one-boom-out: train on two past booms and the controls, test on the third. The acceptance bar was fixed before any model was fit: a pooled held-out AUC of at least 0.70, at least 0.05 above the capex / D&A baseline, and AI application firms scoring below the AI builders (the negative control). No fitted model cleared it (Figure 1), so the system ships the baseline: capex / D&A, with a held-out AUC of 0.722 (90% interval 0.612 to 0.818). The scorer takes any ticker or CIK, reads its filings and places each year against the past builders at the same stage of their boom.

The comparison does not hold: a classifier separates each AI layer from its matched past boom (Figure 2). For energy the gap is asset life (a median of 10 years against 27 for merchant power); for chips and data centers it is a higher return on capital. The score sees one way to fail, building faster than assets wear out, and misses firms that fail by shrinking (Zilog) or grow by acquisition (Broadcom). Chapter 6 and the system card set out where it should not be used.

<figure><img src="fig_models.svg"><figcaption>Figure 1. No fitted model beats the one-ratio baseline. Pooled held-out AUC with 90% firm-bootstrap intervals, leave-one-boom-out over 271 builder firm-years. M4 also fails the negative control.</figcaption></figure>

<figure><img src="fig_h1.svg"><figcaption>Figure 2. Each AI layer is distinguishable from its past boom. Era-classifier AUC at matched boom stages, leave-one-firm-out; 0.5 would mean the eras look alike. Permutation p of 0.025 or less in every layer.</figcaption></figure>

## Where each requirement is answered

| Requirement | Where |
|---|---|
| Stakeholder, decision, prediction moment, success criterion | Chapter 1 |
| Data source, target, provenance, preparation path | Chapter 2; Appendices A and B |
| Permissions and use limits | Chapter 7, "Data, permissions and use limits" |
| Evaluation contract: metric, threshold, what changes the approach | Chapter 3, "Metric and acceptance" |
| Baseline, experiments, selected system, results | Chapters 3, 4 and 5 |
| Error analysis and robustness | Chapter 6; Appendices C and D |
| Limitations and responsible-use boundaries | Chapters 6 and 7 |
| Working implementation, environment and data access, reproducible outputs | Chapter 2; Chapter 7, "Reproducing it"; Appendix D (independent reproducibility test) |
| AI use | Chapter 9 |
| Contribution statement | Chapter 8 |

## Running it

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
source .venv/bin/activate
export SEC_USER_AGENT="Your Name your@email.com"
make data && make test
python -m capex.model && python -m capex.similarity
python -m capex.score --ticker AVGO --layer chips
```

A fresh clone of main, following only the README, reproduced every file in `data/` and `reports/` byte for byte on 2026-12-08; the one exception was the build date in `reports/data_quality.md`. Giovanni Pellegrino repeated the test on 2026-12-10 on Python 3.14 and found two portability bugs, now fixed (Appendix D). After the fixes, a fresh clone passed the 110 tests and reproduced the experiments and the H1/H2 results byte for byte.
