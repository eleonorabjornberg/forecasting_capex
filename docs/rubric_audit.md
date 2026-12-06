# Rubric audit

Status on 2026-12-06 against `docs/capstone_brief.md` (final-phase guide of 24 Nov 2026). Package due Thu 10 Dec, 11:59 PM ET.

| # | Item | In the repo now | Gap |
|---|---|---|---|
| 1 | Decision framing: stakeholder, decision, prediction moment, success criterion | Framing (Huang's layers, H1, H2, AI applications as negative control) is in the round-1 decision notes only | `docs/framing.md`, and a README section |
| 2 | Data: source, target, provenance, permissions, use limits, preparation path | SEC sources, provenance per value, quality report, one-command build | `bust_label` in PR #3; permissions and use limits not written yet |
| 3 | Evaluation contract | Decided 2026-12-06 (`AI_USE.md` round 17, `docs/framing.md`) | None |
| 4 | Baseline, realistic validation, controlled experiments, experiment table | None | Leave-one-boom-out harness, capex / D&A baseline, models, experiment table |
| 5 | Selected system that accepts a new input | `capex.resolve_cik` finds a CIK; no scoring | A command that takes a ticker or CIK and returns features and a score, from a clean clone |
| 6 | Failure analysis | Range checks in the quality report | Error slice; EX-27 to XBRL era break; asset-life stress test; one failure case for the demo |
| 7 | Handoff | README build steps; detailed `AI_USE.md` | System card with limitations and use boundaries; contribution statements (L3) |
| 8 | Reproducibility test | Offline rebuild makes no requests | A fresh clone that follows only the README and reproduces the principal results |
| 9 | Final package PDF and submission text | None | PDF (needs team name, L3); submission text with repo URL and the tag the user creates |
| 10 | Presentation (about 11 slides), demo script, defense questions | None | Deck, demo script with offline fallback, defense Q&A; date (L4) |

Working expectations: pull requests for material changes. `data-pipeline` is in PR #2, the labels in PR #3.
