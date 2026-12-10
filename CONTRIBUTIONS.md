# Contributions

Team: Eleonora Björnberg and Giovanni Pellegrino.

## Eleonora Björnberg: system build

Eleonora Björnberg built the system in this repository: the decision framing, the data pipeline from SEC filings, the bankruptcy label, the boom dating, the evaluation contract and experiments, the H1/H2 comparison, the scorer, the failure analysis and the documentation.

## Giovanni Pellegrino: evaluation

Giovanni Pellegrino took the evaluation role: an independent check of the finished system, recorded in `reports/evaluation_review.md`.

- **Reproducibility test.** He cloned the commit into an empty folder and followed only the README, on Python 3.14 rather than the pinned 3.12. The principal results reproduced exactly: baseline AUC 0.722 (0.612 to 0.818) and H1 era AUCs 0.832, 0.764 and 0.758.
- **Two portability fixes.** Four output files differed. He traced two of them to code that behaved differently on a newer Python or another processor, and fixed both: the boom-dating report's paragraph (`capex/boom_dating.py`) and the order of tied rows in the failure analysis (`capex/failure.py`). After the fixes, every output matches byte for byte except the build date and one value at the sixth significant digit.
- **Bankruptcy label cross-check.** He compared `bust_label` with an independent three-year bust panel he had built from original SEC filings. On the 13 firm-years both panels label, labels and petition dates all agree. The two differences (NRG FY2000, Williams Communications FY2001) come from definitions, not errors.
- **Coverage findings.** He found a missing positive firm-year: Metromedia Fiber FY2000, dropped because its statement units went undetected. He also found three bankrupt builders outside the roster (Enron, Genuity, Globix). Both are left as recommendations, not changes.

Recorded 2026-12-08 for Eleonora Björnberg; updated 2026-12-10 when the submission became a team submission.
