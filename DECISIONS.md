# Open decisions

Updated 2026-12-07. The same items are on the decision docket (card ids in brackets); answer on either. Recommendations are Claude's, not decisions.

## D2. AI-era figures as first filed [r18-ai-asfiled]

My round-1 rule is "Use figures as filed; only 10-Ks up to FY2002" (`AI_USE.md`, round 1). The past era follows it: a year comes from its own 10-K, and later 10-Ks only fill gaps. The AI era does not: for each year the build takes the most recently filed XBRL value, which includes restatements and reclassifications (`capex/xbrl.py`, and the same for construction in progress in `capex/xbrl_dims.py`).

The failure analysis rebuilt every AI firm with the first filing's values (`reports/failure_analysis.md`, section 3). Capex never differs. D&A differs by more than 1% in 4 of 178 firm-years (NRG FY2022 and FY2023, W.W. Grainger FY2021 and FY2022), revenue and asset turnover in 4, gross PP&E in 3. The H1 era AUCs move by at most 0.002.

Options: (a) switch the AI era to as filed, so one rule covers both eras (rec: the effect is small, the switch already exists as the `as_filed` option, and it removes a difference between the eras that a reviewer could otherwise question); (b) keep the latest filing for the AI era; (c) later.

## L3. Team name and roles [r17-team]

Members recorded: Jean, Tedo, Giovanni, Eleonora. Still needed: the team name (for `TeamName_Capstone_Final_Package.pdf`) and each member's role, for the contribution statements. Answered "later" on 2026-12-06.

## Answered

| Item | Answer (2026-12-06) | Recorded in |
|---|---|---|
| F1. Stakeholder [r16-stakeholder] | A credit analyst at a lender or bond investor | `AI_USE.md`, round 18; `docs/framing.md` |
| D1. Construction in progress, dimensional facts [r17-cip-dims] | Read the dimensional facts from each 10-K | `AI_USE.md`, rounds 18 and 20 (pull request #9) |

Earlier answers are in the decisions tables of `AI_USE.md`.
