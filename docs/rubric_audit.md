# Rubric audit

Status on 2026-12-10 against `docs/capstone_brief.md` (final-phase guide of 24 Nov 2026). Package due Thu 10 Dec, 11:59 PM ET; presentation Thu 17 Dec.

| # | Item | In the repo now | Gap |
|---|---|---|---|
| 1 | Decision framing: stakeholder, decision, prediction moment, success criterion | `docs/framing.md`: credit analyst, watch list after each 10-K, the 10-K filing date, the evaluation contract, and where H1 and H2 landed; summary at the top of the README | None |
| 2 | Data: source, target, provenance, permissions, use limits, preparation path | SEC sources, provenance per value, quality report, one-command build; `bust_label` from verified petitions (PR #3); BRD attribution in the README; construction in progress from dimensional XBRL (PR #9); both eras as filed (PR #10) ; permissions and use limits in `docs/system_card.md` | None |
| 3 | Evaluation contract | Decided 2026-12-06 (`AI_USE.md` round 17), plan committed before any fit (`docs/experiment_plan.md`, PR #5) | None |
| 4 | Baseline, realistic validation, controlled experiments, experiment table | Leave-one-boom-out over three booms, capex / D&A baseline, five models, `reports/experiments.md` (PR #5, rerun in PR #8) | None |
| 5 | Selected system that accepts a new input | `python -m capex.score --ticker X` or `--cik N` (PR #6) | Tested from a clean clone (item 8) |
| 6 | Failure analysis | `docs/failure_analysis.md` and `reports/failure_analysis.md` (PRs #7, #8): error slice, sign flips, EX-27/XBRL era break, D&A definitions, boom start moved a year, a model without asset life (M5); demo failure cases Zilog and Broadcom; busts the label leaves out (Enron, Genuity, Globix, Metromedia Fiber FY2000), recorded but not rerun | Rerun with the missing busts (after submission) |
| 7 | Handoff | README build, experiment and scoring steps; detailed `AI_USE.md`; `docs/system_card.md` (use boundaries, performance, known failures, data permissions) ; `CONTRIBUTIONS.md`; `LICENSE` | Each member writes their own contribution statement |
| 8 | Reproducibility test | Offline rebuild makes no requests; fresh clone of main on 2026-12-08 reproduced every output byte for byte (only the build date in `reports/data_quality.md` differs); Python 3.14 check and two portability fixes on 2026-12-10 (`reports/evaluation_review.md`); fresh clone after the fixes reproduced the tests, experiments and H1/H2 on 2026-12-10 | None |
| 9 | Final package PDF and submission text | `python package/build.py` builds `Bjornberg_Pellegrino_Capstone_Final_Package.pdf` and the submission text | Rebuild from the final tag and upload |
| 10 | Presentation (about 11 slides), demo script, defense questions | None | Deck, demo script with offline fallback, defense Q&A |

PRs #2 to #12 are merged into main. New PRs go against main.
