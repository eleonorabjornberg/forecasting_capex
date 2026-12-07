# Rubric audit

Status on 2026-12-07 against `docs/capstone_brief.md` (final-phase guide of 24 Nov 2026). Package due Thu 10 Dec, 11:59 PM ET; presentation Thu 17 Dec.

| # | Item | In the repo now | Gap |
|---|---|---|---|
| 1 | Decision framing: stakeholder, decision, prediction moment, success criterion | `docs/framing.md`: credit analyst, watch list after each 10-K, the 10-K filing date, the evaluation contract, and where H1 and H2 landed | A README section |
| 2 | Data: source, target, provenance, permissions, use limits, preparation path | SEC sources, provenance per value, quality report, one-command build; `bust_label` from verified petitions (PR #3); BRD attribution in the README; construction in progress from dimensional XBRL (PR #9); both eras as filed (PR #10) | Permissions and use limits in one place (system card) |
| 3 | Evaluation contract | Decided 2026-12-06 (`AI_USE.md` round 17), plan committed before any fit (`docs/experiment_plan.md`, PR #5) | None |
| 4 | Baseline, realistic validation, controlled experiments, experiment table | Leave-one-boom-out over three booms, capex / D&A baseline, five models, `reports/experiments.md` (PR #5, rerun in PR #8) | None |
| 5 | Selected system that accepts a new input | `python -m capex.score --ticker X` or `--cik N` (PR #6) | Tested from a clean clone (item 8) |
| 6 | Failure analysis | `docs/failure_analysis.md` and `reports/failure_analysis.md` (PRs #7, #8): error slice, sign flips, EX-27/XBRL era break, D&A definitions, boom start moved a year, a model without asset life (M5); demo failure cases Zilog and Broadcom | None |
| 7 | Handoff | README build, experiment and scoring steps; detailed `AI_USE.md` | System card with limitations and use boundaries; contribution statements (L3) |
| 8 | Reproducibility test | Offline rebuild makes no requests | A fresh clone that follows only the README and reproduces the principal results; boom-dating p-values differ across machines (fix pending) |
| 9 | Final package PDF and submission text | None | PDF (needs the team name, L3); submission text with the repo URL and the tag the user creates |
| 10 | Presentation (about 11 slides), demo script, defense questions | None | Deck, demo script with offline fallback, defense Q&A |

Pull requests are stacked: merge #3, #5, #6, #7, #8, #9, #10 in that order. `data-pipeline` is in PR #2 and this branch in PR #4.
