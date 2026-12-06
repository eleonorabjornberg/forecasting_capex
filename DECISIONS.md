# Open decisions

Round 16, 2026-12-06. The same items are on the decision docket (card ids in brackets). Answer on either. Recommendations are Claude's, not decisions. Decided items move to the decisions tables in `AI_USE.md`.

## Target

### T1. What event counts as a bust? [r16-label-event]

Evidence from `data/panel.csv`: `distressed_debt` is nonzero for only 7 of the 41 past-era builders (Global Crossing, ICG, McLeodUSA, PSINet, WorldCom, XO, Zilog). Several firms that failed stop filing 10-Ks before they fail (Winstar's last panel year is FY1999, Teligent and Exodus FY2000, Metromedia Fiber FY1999, Williams Communications FY2001), so the panel cannot see their outcome. The label has to come from an event outside the panel.

Approximate positives by group under a Chapter 11 label, from the public record and not yet checked against the filings: telecom about 11 of 14, merchant power about 3 of 10 by end-2005 (Mirant and NRG in 2003, Calpine in 2005), semis about 1 of 17 (Zilog, 2002). AI-era firms carry no label: they are what the system scores.

| Option | For | Against |
|---|---|---|
| a. Chapter 11 or a distressed debt exchange (rec) | A clear, dated, citable event; catches restructurings that avoided court | Semis still has very few positives |
| b. Chapter 11 only | Cleanest to cite | Misses out-of-court restructurings |
| c. Broad distress: (a), or payment default, negative book equity, or Altman Z'' below 1.1 | More positives in semis | Equity and Z'' inputs are also model features, so the label leaks into the model |
| d. Peak-to-trough stock drawdown of 80% or more | Many positives in every boom | Needs price data for delisted firms; no permitted free source is in the pipeline |

### T2. What is labeled, and over what horizon? [r16-label-unit]

| Option | Prediction moment | Rows |
|---|---|---|
| a. Firm-year: bust within 3 fiscal years after year t (rec) | Each fiscal year-end, with that year's 10-K in hand | About 280 past-era builder firm-years |
| b. Firm-level: busted by end of FY2005 | One moment per firm (undefined in time) | 41 |
| c. Firm-year, only at stage-matched years (years 0-4 since boom start) | Same as (a), restricted to the AI firms' stages | Fewer; matches H1's "same boom stage" |

Under (a) a firm-year after the bust event itself is dropped, so the model never sees a firm already in court.

### T3. Where do the bust dates come from? [r16-label-source]

| Option | Notes |
|---|---|
| a. Hand-coded from each firm's own SEC filings (8-K bankruptcy items, 10-K, Form 15), with the accession number per label (rec) | Same source and terms as the rest of the data; reproducible from `data/raw/` |
| b. UCLA-LoPucki Bankruptcy Research Database | Covers large public-company bankruptcies; its terms of use need checking before the data goes in the repo |
| c. (a), cross-checked against (b) | Most work; strongest provenance |

## Evaluation contract (fixed before any model is fit)

### E1. Primary metric [r16-metric]

Validation is leave-one-boom-out over telecom, merchant power and semis, with controls in every training set. If semis has about one positive, its own AUC is undefined or noise.

| Option | Notes |
|---|---|
| a. AUC on the pooled held-out predictions, plus per-fold AUC where a fold has 3 or more positives (rec) | One number over all three booms; per-fold figures show where it fails |
| b. Mean AUC over folds with 3 or more positives | Drops semis from the headline |
| c. Brier score on pooled held-out predictions | Rewards calibrated probabilities |
| d. Average precision (PR-AUC), pooled | Sensitive to the very different base rates across folds |

### E2. Acceptance threshold [r16-threshold]

Proposed (rec): the selected model's pooled AUC is at least 0.05 above the baseline's and at least 0.70; and the negative control holds (the median AI application firm scores below the median AI layer 1-3 firm). Alternatives: beat the baseline at all plus the negative control; or a pooled AUC of 0.75 regardless of the baseline.

### E3. What result changes the approach? [r16-change]

(rec) If no model clears E2, the system ships the baseline score with the H1/H2 comparison as the main finding, and the failure is reported. If the negative control fails, the features that drive it are dropped and the model refit once. Alternative: widen the label to T1 option (c) and retest once.

### E4. Baseline [r16-baseline]

| Option | Notes |
|---|---|
| a. Capex / D&A at year t, ranked (rec) | The boom's own definition; no fitting |
| b. Funding gap at year t | Tracks the external-finance argument |
| c. One-feature logistic regression on capex / D&A | A fitted floor |
| d. Base rate | The floor every model must beat |

## Logistics

### L1. CIP parser code [r16-cip-code]

No branch on GitHub holds `CIP_LABEL`, `_cip`, a `ppe_notes` that returns cip, or the `ConstructionInProgressGross` tag. The latest pushed commit is 3233008 on `data-pipeline`. (rec) Push the branch that has it; the alternative is a rewrite here from the description.

### L2. Base branch [r16-base-branch]

`data-pipeline` is 9 commits ahead of `main` and has no open pull request. New feature branches start from it. (rec) Open a pull request from `data-pipeline` to `main` and merge it, so later pull requests show only their own changes.

### L3. Team name and members [r16-team]

Needed for `TeamName_Capstone_Final_Package.pdf` and the per-member contribution statements.

### L4. Presentation date [r16-pres-date]

14 Dec (guide) or 17 Dec (Blackboard, Notion).

## Framing

### F1. Stakeholder [r16-stakeholder]

The rubric needs a named user. Options: (a) a credit analyst at a fixed-income investor lending to AI infrastructure builders (rec; lenders carry the bust risk when capex outruns internal cash); (b) an equity analyst sizing exposure to the AI build-out; (c) a financial-stability analyst at a regulator watching the build-out's debt. Draft framing in `docs/framing.md` uses (a).
