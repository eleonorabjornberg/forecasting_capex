# Decision framing

## The question

Jensen Huang describes AI as a five-layer stack: energy, chips, infrastructure (data centers and cloud), models and applications. If AI is infrastructure in the economic sense, its builders should look like the builders of past infrastructure booms: long-lived, lumpy capital, built ahead of demand, financed from outside, at risk of overbuilding. Those past booms (telecom fiber, merchant power and semiconductor fabs, 1995-2002) ended with overcapacity and distress among the builders.

- **H1.** Public firms in layers 1-3 (energy, chips, data centers) are financially indistinguishable from builders in their matched past boom at the same stage of the boom.
- **H2.** Where they differ, it is mainly on implied asset life (gross PP&E / D&A): GPUs last about five years, fiber and power plants decades. AI would then be a shorter-lived, more cyclical kind of infrastructure.
- **Negative control.** AI application firms (layer 5) should not look like builders. If the system scores them like builders, the system is broken.

Layer 4 (models) is left out: the model labs are mostly private and file no 10-K.

| Huang layer | AI-era firms (FY2021-25, XBRL) | Matched past boom (FY1995-2002, EX-27 and 10-K text) |
|---|---|---|
| Energy | Constellation, Vistra, NRG | Merchant power: Calpine, Mirant, Dynegy, NRG, AES and others |
| Chips | Intel, Micron, NVIDIA, Texas Instruments | Semiconductor fab builders |
| Infrastructure | Hyperscalers, CoreWeave, Equinix, Digital Realty and others | Telecom and fiber: WorldCom, Level 3, Global Crossing and others |
| Applications | AI software firms | Negative control (no past analogue) |

Mature consumer and industrial firms are controls in both eras. Firm lists are in `firms.yaml`.

## Stakeholder and decision

Pending decision F1 (`DECISIONS.md`). Recommended: a credit analyst at a fixed-income investor who lends to, or holds the bonds of, AI infrastructure builders. The Brookings argument that hyperscaler capex is outgrowing internal cash makes external lenders the ones exposed to a bust.

**Decision.** After each annual filing, which builders go on the watch list for closer credit review.

**Prediction moment.** When the 10-K for fiscal year t is filed. Features use that 10-K and earlier ones, as filed; later restatements are never used (decision of 2026-12-05).

**Target.** `bust_label`: whether the firm files a bankruptcy petition within 3 years after the 10-K. The event and the horizon are derived from the filings (`capex/labels.py`, `reports/bust_label.md`).

**Success criterion.** The evaluation contract, fixed on 2026-12-06 before any model was fit (`AI_USE.md`, round 17): pooled held-out AUC under leave-one-boom-out at least 0.70 and at least 0.05 above the capex / D&A baseline, with AI applications scoring below the AI layer 1-3 firms. If no model clears it, the system ships the baseline score with the H1/H2 comparison, and the failure is reported.

## Features

Each property of infrastructure capital leaves a trace in the financials (columns of `data/panel.csv`):

| Property | Feature |
|---|---|
| Lumpy, up-front | `capex_to_revenue` |
| Built ahead of demand | `capex_to_dna`; `capex_growth_minus_revenue_growth`; `asset_turnover` |
| Long-lived | `implied_asset_life` (gross PP&E / D&A) |
| Externally financed | `funding_gap` ((capex - operating cash flow) / capex); `debt_growth` |
| Overbuild risk | `roic` |

`years_since_boom_start` places every firm-year on its boom's clock, with starts estimated from the data (`reports/boom_dating.md`).

## Out of scope

The system does not recommend buying or selling any security, and it does not forecast a single firm's default date. The past booms give a few dozen failures, so its output is a ranking against those builders.
