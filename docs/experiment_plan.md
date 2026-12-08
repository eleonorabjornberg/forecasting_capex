# Experiment plan

Written and committed on 2026-12-06 before any model was fit. The evaluation contract it applies was decided the same day (`AI_USE.md`, round 17). Before writing it, Claude had seen the per-firm descriptive table of round 17 (largest capex / D&A, median implied asset life by firm) and the label counts by group, and no feature against the label.

## Data

Past-era firm-years with a `bust_label` (367 rows): 271 builder firm-years in three booms (telecom 83, merchant power 64, semis 124) and 96 control firm-years. Positive firm-years: telecom 37 (11 firms), merchant power 9 (3), semis 4 (1), controls 0.

## Validation: leave one boom out

Three folds. Each holds out one boom's builder firm-years and trains on the other two booms plus all controls. Controls are never held out: the stakeholder ranks builders, and easy negatives would inflate the score. Nothing is tuned on the held-out boom.

## Metric and acceptance (the contract)

- Primary: AUC on the held-out predictions of all three folds pooled (271 builder firm-years, 50 positive).
- Per-fold AUC where the held-out boom has 3 or more positive firms (telecom 11, merchant power 3). Semis has one (Zilog): its rank among semis firm-years is reported instead. Positive firms, not firm-years, count here, because one firm's years are not independent.
- Uncertainty: 90% interval from a bootstrap that resamples held-out firms (2,000 draws), and the same bootstrap for each model's AUC minus the baseline's.
- A model is accepted if its pooled AUC is at least 0.70 and at least 0.05 above the baseline's, and the negative control holds: the final model's median score for AI application firm-years is below its median for AI layer 1-3 firm-years.
- If no model is accepted, the system ships the baseline score with the H1/H2 comparison, and the failure is reported.

## Features

| Set | Columns |
|---|---|
| Build | `capex_to_revenue`, `capex_to_dna`, `capex_growth_minus_revenue_growth`, `asset_turnover`, `implied_asset_life`, `funding_gap`, `debt_growth`, `roic` |
| Credit | `wc_to_ta`, `re_to_ta`, `ebit_to_ta`, `equity_to_liabilities` (the Altman Z'' inputs) |
| Stage | `years_since_boom_start` |

Left out: `distressed_debt`, which is nonzero only for firms already in default (a firm-year in that state is almost its own label); `cip`, which is missing for most AI-era firm-years; dollar levels, which differ in scale between eras.

Preparation, fitted on the training fold only: each feature clipped at the training 1st and 99th percentiles; missing values set to the training median with a missing flag per feature (decision of 2026-12-05: the modeling step imputes and flags); standardized for the linear models.

## Models

| Id | Model | Features |
|---|---|---|
| B0 | Baseline: capex / D&A, higher is riskier, no fitting | `capex_to_dna` |
| M1 | Logistic regression, L2, balanced class weights | Build |
| M2 | Logistic regression, L2, balanced class weights | Build + Credit |
| M3 | Logistic regression, L2, balanced class weights | Build + Credit + Stage |
| M4 | Gradient-boosted trees (depth 2, learning rate 0.05, 100 trees, at least 20 rows per leaf), no tuning | Build + Credit + Stage |
| M5 | M3 without `implied_asset_life` (ablation for H2) | Build + Credit + Stage, less asset life |

The logistic regressions choose their regularization C from {0.01, 0.1, 1, 10} by an inner leave-one-boom-out over the two training booms (pooled inner AUC; ties go to the smaller C). The trees have no tuning; with about 30 positives in a training fold, any search would fit noise.

The selected system is the accepted model with the highest pooled AUC. Picking the best of five arms on the same folds flatters it, so its bootstrap interval is reported with it. The final model is refitted on all labeled past firm-years, with C chosen by leave-one-boom-out over all three booms, and scores the AI era.

## H1, H2 and the negative control

- H1, per Huang layer: AI energy against merchant power, AI chips against semis, AI data centers against telecom. Firm-years are matched on `years_since_boom_start` (past firm-years at the stages the AI firms occupy). A logistic regression on the Build set tries to tell the eras apart, with leave-one-firm-out cross-validation. An AUC near 0.5 means the eras are hard to tell apart, as H1 expects. Significance from 200 permutations of the era labels by firm.
- H2: the standardized mean difference of each Build feature between the matched eras, per layer. H2 holds if `implied_asset_life` has the largest absolute difference in most layers and dropping it moves the era AUC closest to 0.5.
- Negative control, H1 form: the same test for AI applications against the pooled past builders. It should tell them apart (high AUC).
- Bust scores: the final model's scores for AI layer 1-3 firm-years beside those of matched past builders at the same stage.
