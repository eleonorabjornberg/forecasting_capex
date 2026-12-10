# System card: capex / D&A watch-list score

## What it is

A score for US-listed firms that build AI infrastructure: capital expenditure divided by depreciation and amortization (capex / D&A) for each fiscal year, read from the firm's 10-K. Higher means the firm is adding capital faster than its existing capital wears out. The score comes with context from three past infrastructure booms (telecom fiber, merchant power and semiconductor fabs, FY1995-2002): the firm-year's percentile among past builders at the same stage of their boom, the share of those past builders at or above it that filed for bankruptcy within 3 years, and the three past builder firm-years closest to it.

Run it with `python -m capex.score --ticker X --layer chips` (README, "Scoring a firm").

## Intended user and use

A credit analyst at a fixed-income investor who lends to, or holds the bonds of, AI infrastructure builders. After each annual filing, the analyst uses the score to decide which builders go on the watch list for closer credit review (`docs/framing.md`). The score is computed when the 10-K is filed and uses only that 10-K and earlier ones, as filed.

## Uses it does not support

- Buying or selling a security. The score says nothing about price or valuation.
- A probability of default, or a default date. It ranks firm-years; the past booms give 15 bankrupt firms, too few to calibrate a probability.
- Firms that do not file 10-Ks with US GAAP XBRL. The scorer reads only 10-K facts in `us-gaap` tags, so foreign filers (20-F, IFRS) cannot be scored.
- Private firms, including most AI model labs (layer 4 of the stack).
- A verdict on its own. It is one input to a credit review, and it is blind to the failure modes listed below.

## How the score was chosen

The evaluation contract was fixed on 2026-12-06 before any model was fit (`docs/experiment_plan.md`): pooled held-out AUC under leave-one-boom-out of at least 0.70, at least 0.05 above the capex / D&A baseline, and AI application firms scoring below AI layer 1-3 firms (the negative control). Five fitted models (three logistic regressions, gradient-boosted trees and an ablation) were tested against the baseline. None beat it by the margin, so the system ships the baseline, which needs no fitting (`reports/experiments.md`).

## Performance

Held out: 271 builder firm-years in three booms, 50 of them followed by a bankruptcy petition within 3 years (15 firms). Intervals are 90%, from a firm bootstrap with 2,000 draws.

| Measure | capex / D&A |
|---|---|
| Pooled AUC, leave-one-boom-out | 0.722 (0.612 to 0.818) |
| AUC within telecom fiber | 0.617 |
| AUC within merchant power | 0.739 |
| Semiconductor fabs (one bust firm, Zilog) | its four positive firm-years fall at the 2nd to 16th percentile of the boom |
| Best fitted model (gradient-boosted trees) | 0.671 (0.600 to 0.744), fails the negative control |
| Negative control, median AI-era score | applications 0.461, layers 1-3 1.677 (holds) |

The score has never been checked against an AI-era outcome: the AI-era firms have no bankruptcy outcome yet, so all performance figures come from the past booms.

In the chips boom the score has no evidence behind it: the one fab builder that went bankrupt, Zilog, had low capex / D&A, not high. The score should not be used to rank chip firms on its own.

## What the past booms say about the AI builders

The comparison behind the score (`reports/h1_h2.md`) found that the AI builders are not financially the same as the past builders at the same stage. A classifier tells them apart with an AUC of 0.832 for energy, 0.764 for chips and 0.758 for data centers (permutation p of 0.025 or less). For energy, the largest difference is asset life: a median of 10 years for the AI firms against 27 for merchant power. For chips and data centers, the AI firms earn a higher return on capital. A percentile against past builders is therefore a comparison with firms that differ in known ways.

## Known failures

From `docs/failure_analysis.md`:

- Firms that fail by shrinking: Zilog cut capex / D&A from 2.42 (FY1996) to 0.16 (FY1999) and filed for bankruptcy 1.9 years after its FY1999 10-K. The score ranked it near the bottom of its boom.
- Firms that grow by acquisition: D&A includes the amortization of acquired intangibles. Broadcom's D&A went from $529m (FY2022) to $9,860m (FY2024) as acquisition amortization entered, and its score fell from 0.80 to 0.06 for an accounting reason.
- Large, slow failures: WorldCom's ratio stayed between 1.3 and 2.0 in its labeled years, below the telecom median of 3.14.
- The 3-year horizon: several of the highest-ranked survivors did fail later than the label allows (Calpine, petition December 2005; Metromedia Fiber, 3.2 years after its FY1998 10-K).
- Early in a boom: the pooled AUC is 0.67 at stage 0 or before, 0.71 at stages 1 to 3 and 0.77 from stage 4 on. Most AI firm-years are at stages -2 to 4.
- Energy's boom start: the percentile depends on the estimated AI boom start. Moving the energy start one year changes the ranking of energy firm-years (Spearman 0.44 and 0.56). The other layers hold (0.87 to 0.97).
- Small samples: correcting two Global Crossing capex values moved the pooled AUC from 0.682 to 0.722. One firm can move an AUC by several points, so every figure above should be read with its interval.
- Busts missing from the label: the independent check in `reports/evaluation_review.md` found three bankrupt builders that are not in the roster (Enron in merchant power; Genuity and Globix in telecom) and one positive firm-year left out by a units error (Metromedia Fiber FY2000). Adding them would bring at least four more positive firm-years. The experiments have not been rerun with them, so which way the AUC would move is not known.
- Era break: the past era is read from EX-27 and statement text, the AI era from XBRL tags, and before 2002 goodwill was amortized inside D&A. These can shift capex / D&A between eras, and the data here cannot separate them.

## Data, permissions and use limits

- SEC EDGAR: 10-K filings, XBRL company facts and XBRL instance documents, all public. The SEC asks automated clients to declare a contact in the User-Agent and stay under 10 requests per second. The client reads the contact only from the `SEC_USER_AGENT` environment variable (or a gitignored `.env` file), sends it only to the SEC, and keeps to 8 requests per second. Every downloaded file is cached in `data/raw/` (gitignored), so later runs make no requests.
- Florida-UCLA-LoPucki Bankruptcy Research Database (BRD): the cases table of 12 January 2023 (https://lopucki.law.ufl.edu), used to cross-check the petition dates found in the firms' 8-Ks. It is downloaded with a generic client name. Its terms ask that any document containing BRD data acknowledge the "Florida-UCLA-LoPucki Bankruptcy Research Database" as the source. The BRD dates and chapters in `data/bust_events.csv` and `reports/bust_label.md` come from it, and any document that reuses them must carry that acknowledgment.
- Personal data: none. The data are company financial statements and public bankruptcy filings. No contact details are stored in the repository.
- Provenance: every value in `data/panel.csv` has its source, tag or label, and filing accession in `data/provenance.csv`. Values that fail checks are listed in `reports/data_quality.md`.
- License: the code and documentation are under the MIT license (`LICENSE`). The BRD acknowledgment above applies to the data taken from it.

## Reproducing it

`make data` rebuilds the panel from EDGAR (about 765 files on the first run). `python -m capex.build --offline` rebuilds from the cache with no network requests. `python -m capex.model` and `python -m capex.similarity` rebuild the experiments and the H1/H2 comparison from `data/panel.csv` alone. `python -m capex.failure` rebuilds the failure analysis and also reads the cached XBRL facts, so it runs after `make data`. `make test` runs the tests. Three fresh-clone checks, each following only the README: on 2026-12-08 (main, Python 3.12), every file in `data/` and `reports/` came out byte for byte the same, apart from the build date line in `reports/data_quality.md`; on 2026-12-10 Giovanni Pellegrino's check on Python 3.14 found two portability bugs, now fixed (`reports/evaluation_review.md`); and later on 2026-12-10, after those fixes, a clone on Python 3.12 passed the 110 tests and reproduced `reports/experiments.md`, `reports/h1_h2.md` and their data files byte for byte.

## Updating it

Maintainer: Eleonora Björnberg.


Each new 10-K adds a firm-year: rerun the scorer for that firm. The past-era reference set does not change. If an AI builder files for bankruptcy, the AI era gains its first outcome, and the score can then be checked on AI-era data for the first time.
