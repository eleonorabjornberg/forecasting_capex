# forecasting_capex

**Project team:** Eleonora Björnberg, Giovanni Pellegrino, Tedo Gulashvili, and Jean De Leusse.

Do the firms building AI infrastructure look like the builders of the telecom, merchant power and chip booms of 1995-2002, which ended in overcapacity and bankruptcies? This repository answers that from SEC filings and turns the answer into a score a credit analyst can use.

The user is a credit analyst who lends to AI infrastructure builders and decides, after each 10-K, which builders go on the watch list for closer review. The target, `bust_label`, is a bankruptcy petition within 3 years of the 10-K, found in the firms' 8-Ks and checked against the Florida-UCLA-LoPucki Bankruptcy Research Database. Models are validated leave-one-boom-out (train on two past booms, test on the third) against a bar set before any model was fit: a pooled AUC of at least 0.70 and at least 0.05 above the capex / D&A baseline, with AI application firms scoring below the builders.

No fitted model cleared the bar. The system ships the baseline, capex / D&A, with a held-out AUC of 0.722 (90% interval 0.612 to 0.818). The AI builders are not the same as the past ones: a classifier separates each AI layer from its past boom with an AUC of 0.76 to 0.83.

Framing: `docs/framing.md`. Limits and use boundaries: `docs/system_card.md`. Failure analysis: `docs/failure_analysis.md`. Independent evaluation review (reproducibility test and label cross-check): `reports/evaluation_review.md`. Contributions: `CONTRIBUTIONS.md`. License: MIT (`LICENSE`), with the data terms at its end.

## Rebuilding the data

The pipeline turns public SEC filings into `data/panel.csv` (one row per firm per fiscal year, $ millions), `data/history.csv` (the raw fields back to 1991 and 2009, used to date the booms), `data/provenance.csv` (source, tag or label, and accession for every value) and `reports/data_quality.md`.

Setup, once (Python 3.12; a 2026-12-10 check on Python 3.14 gave the same outputs, see `reports/evaluation_review.md`):

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
source .venv/bin/activate
```

The `python -m` commands below assume the venv is active; `make` uses it either way.

The SEC requires a contact in the User-Agent of every request. Set yours, either in the shell or in a `.env` file in the repo root (gitignored):

```bash
export SEC_USER_AGENT="Your Name your@email.com"
```

Build:

```bash
make data
```

The first run downloads about 765 files from EDGAR at 8 requests per second (about 4 minutes) and caches them in `data/raw/` (gitignored). Later runs read the cache and make no requests; `python -m capex.build --offline` enforces that. Tests: `make test`.

The build also dates each group's boom from `data/history.csv` (`python -m capex.boom_dating` re-runs the fit alone, but its report then lacks the "Start year used" section, which only the full build can write). It fits a normal / boom / normal step to each group's aggregate capex / D&A and writes `data/boom_starts.csv`, `data/boom_series.csv` and `reports/boom_dating.md` (start and end years, a 90% set for the start, a permutation p-value, and the same fit on the median firm). `years_since_boom_start` uses the median-firm estimate, which a few large firms cannot move. A group keeps its own start when its boom is significant and still running when the panel window opens. Significant means p < 0.05 (set in `firms.yaml`), or, for a series too short to get under 0.05 at all, a p no higher than a clean step of the same shape would get (AI energy has six years, and its floor is 0.068). Other groups, including the controls, take the median start of their era.

### Sources

- Past booms (FY1995 to 2002) and the controls in that era come from 10-K full-submission text files. Balance sheet and income items come from the EX-27 Financial Data Schedule, multiplier applied; capex, D&A and operating cash flow come from the cash flow statement; retained earnings and operating income from the statement text. EX-27 ended in mid-2001, so FY2001 and FY2002 rely on the statement text. Values are as filed: a year comes from that year's own 10-K, and a later 10-K fills in only what it lacks, so later restatements and pooling-of-interests mergers don't rewrite history. A later 10-K whose total assets for that year differ from the year's own 10-K by more than half reports another entity (Qwest's FY2000 10-K carries US West's history after the reverse merger), so neither it nor any later 10-K fills that year or the years before it. Within a filing, EX-27 beats statement text, with two exceptions: a BONDS of 0 yields to long-term debt on the balance sheet (many filers entered their debt under other tags), and an EX-27 holding several years side by side (Dynegy, Micron, Vitesse) only fills what the text lacks. Where an EX-27 enters credits as negatives, its balance sheet and revenue signs are flipped and its income lines are not used. Convertible notes on their own balance sheet row are added to long-term debt. A "Notes payable" row below total current liabilities is long-term debt when no other debt row exists. Property bought "in acquisitions" is not capex. A first column covering a partial period from inception is not a fiscal year, and its flows are dropped. Operating cash flow left as an unlabeled subtotal under "Cash Flows from Operations:" (Allegheny Energy) is read when it equals the sum of the rows above it in every column. Recourse and non-recourse debt rows below total current liabilities are summed into long-term debt, as are noncurrent notes payable and "Other long-term debt". Retained earnings shown only in the equity statement (Aquila) come from its year-end balance row, when that block's net income matches the income statement. An EX-99 exhibit is read as the annual report only when the 10-K and its EX-13 hold no cash flow statement and the exhibit holds an auditor's report on the registrant (Clorox FY2001-02). Capex reported on several rows by kind ("Capital expenditures - telephone plant", "- other") is summed, and D&A split over indented rows ("Depreciation and amortization:" then property, intangibles, software) is summed up to the first row back at the heading's level. Where the balance sheet shows only net PP&E (most FY2000-02 filings), gross PP&E comes from the property note, used only when the note's net row ties to the balance sheet. Gross PP&E is cost including land and construction in progress, as in EX-27: where the note subtracts accumulated depreciation before adding land and construction, gross is the full net plus accumulated depreciation. Notes laid out as cost, accumulated depreciation and net columns (Level 3), notes in other units than the balance sheet, balance sheets that list components around the accumulated depreciation row with no subtotal (AES), and accumulated depreciation stated inside row labels ("less allowance for depreciation (2001--$101,914; ...)", Genuine Parts) are read the same way. An EX-27 whose PP&E tag equals the balance sheet's net PP&E (Genuine Parts FY1994-99, Cypress, TriQuint, XO, Calpine FY1998) holds net, not gross: gross then comes from the statements, or failing them PP&E plus DEPRECIATION. Parent-only schedules (Schedule I, statements "of the registrant", unconsolidated balance sheets) are never read as the firm's statements. Where equity is left as an unlabeled subtotal under its heading (Coca-Cola), it is the last row of the equity section above the total of liabilities and equity. Net income is the bottom line, after accounting changes and extraordinary items, as in EX-27; a "net loss from continuing operations" row is not net income. A loss-making firm that reports no income tax row has no pretax line; its result before extraordinary items is taken as pretax income. Operating income labeled "Income/(loss) from operations" (LSI Logic) or "Earnings (loss) from operations" (Qwest) is read like "Operating income". Revenue shown as an unlabeled total under a "Revenues" heading is used when it equals the sum of the rows above it. Tables with a transition or stub column (a changed fiscal year end, or pre- and post-bankruptcy periods) are skipped, and a 10-K that covers a transition period gives its balance sheet only.
- AI-era firms (FY2021 on) and the controls in that era come from the XBRL companyfacts API, 10-K annual facts only. `config/tags.yaml` holds the fallback tag list for each field; the tag used for each value is in `data/provenance.csv`. companyfacts holds only standard us-gaap tags, so where a firm tagged capex or D&A with its own tag (NVIDIA's capex for FY2012-2020, Alphabet's D&A for FY2013-2020), the build reads that line from the cash flow statement of the 10-K document, checked against XBRL in the years both cover. Values are as filed, as in the past era: where several 10-Ks report a year, the first one's value is kept, so later restatements do not rewrite it (J&J's FY2021 revenue is 93,775m as filed and 78,740m in its later 10-Ks) (`reports/failure_analysis.md`, section 3, shows what the latest filings would change). Gross PP&E includes construction in progress in both eras: where a firm's gross PP&E tag leaves it out (Alphabet from FY2024, Digital Realty), gross PP&E is net PP&E plus accumulated depreciation.
- Bust dates: the firms' own 8-Ks, cross-checked against the Florida-UCLA-LoPucki Bankruptcy Research Database (cases table of 12 January 2023, https://lopucki.law.ufl.edu). The build downloads that table into `data/raw/` with a generic client name; the SEC contact goes to the SEC only. Its terms ask that any document containing BRD data acknowledge the "Florida-UCLA-LoPucki Bankruptcy Research Database" as the source; the BRD petition dates and chapters in `data/bust_events.csv` and `reports/bust_label.md` come from it.
- Firms, CIKs, groups, layers and boom start years are in `firms.yaml`. Each CIK was checked with `python -m capex.resolve_cik "<name>"`, which lists candidate filers with their 10-K and 20-F years.

### Assumptions

- Fiscal year is the calendar year of the period end, minus one when the period ends before June (Oracle's May 2024 year is FY2023; Microsoft's June 2024 year is FY2024).
- ROIC = EBIT x (1 - 21%) / (debt ex operating leases + book equity). 21% is today's US statutory rate, used in both eras so the two are comparable; firms in the 1990s faced 35%.
- `cip` is construction in progress, stored where the filing reports it and left empty where it doesn't. It stays inside `ppe_gross` too. Past era: the balance sheet row, or else the property note row from a table whose net PP&E ties to the balance sheet. Labels are "construction (work) in progress" or "in process", with up to two words before them ("Network construction in progress"), and "plant, projects or facilities under construction". AI era: the ConstructionInProgressGross, PublicUtilitiesPropertyPlantAndEquipmentConstructionWorkInProgress or DevelopmentInProcess tag (the last is how Digital Realty tags "Construction in progress and space held for development"). Most hyperscalers and the chip firms report it only as a breakdown of PP&E (a dimensional XBRL fact), which companyfacts leaves out. For those firm-years the build reads each 10-K's XBRL instance (`capex/xbrl_dims.py`) and takes the PP&E fact whose only dimension is a construction-in-progress member of a PP&E axis; as for the other fields, the first 10-K that reports a year keeps it. Where a firm splits it into parts with no total (Snowflake: capitalized software and other), the parts are summed. This fills 130 of 179 AI-era firm-years. Microsoft and Texas Instruments tag no construction in progress at all, so theirs stay empty. `cip` is not a model feature.
- EBIT is pretax income plus interest expense, with operating income when either piece is missing (`ebit_source`). ROIC and the Altman Z'' input use the same EBIT.
- Two debt measures; the model uses `debt_ex_oplease` (`roic`, `debt_growth`), and the `_incl_oplease` columns are the robustness check. `debt_ex_oplease` is long-term debt plus finance (capital) leases, which 1990s balance sheets already carried. `debt_incl_oplease` adds operating leases: reported liabilities in the AI era (ASC 842), and in the past era the present value of the 10-K footnote schedule of future minimum payments, discounted at the firm's interest expense / long-term debt (clipped to 5-15%, 8% when unknown).
- Long-term debt is noncurrent debt only. Debt of a firm in default or bankruptcy is kept in its own column, `distressed_debt`, so the outcome does not leak into the debt features: liabilities subject to compromise plus debt labeled as in default or classified as current; failing those labels, a year with no long-term debt whose current debt is at least half the prior year's long-term debt (PSINet FY2000, Zilog FY2001). Liabilities subject to compromise include some non-debt claims, since filings do not always split them. It is 0 where the balance sheet shows none (AI era: the LiabilitiesSubjectToCompromise tag, else 0). Nine past-era firm-years are nonzero: WorldCom FY2002, Global Crossing FY2001-02, ICG FY2000-01, McLeodUSA FY2001, PSINet FY2000, XO FY2001, Zilog FY2001.
- Capex is cash spent on property in the investing section. Rows under a supplemental or non-cash heading ("Accrued capital expenditures", "Capital expenditures financed with equipment credit facility") are not capex. A segment's own capital expenditures row ("Merchant capital expenditures", Aquila FY2001-02) is added to the main capex row.
- Values that cannot be true are dropped and listed in the quality report: negative assets, revenue or interest expense (a negative interest expense is net interest income), and gross PP&E below one year's D&A. An EX-27 whose MULTIPLIER contradicts two agreeing statement units lines is rescaled to them.
- Missing total liabilities are filled as total assets minus equity (source `derived` in provenance).
- D&A is depreciation plus amortization of intangibles in both eras. The text parser adds a separate amortization row to a depreciation-only row; XBRL takes the largest D&A tag each year and, when the only one is depreciation (Intel, Oracle, Texas Instruments, Intuit), adds the amortization tag. Microsoft tags its cash flow line with its own tag, so its D&A is the note figures (depreciation plus intangibles amortization, rounded to $0.1bn), without the "other" items the cash flow line includes.
- Firm-years excluded by decision are listed under `exclude` in `firms.yaml` (Allegheny Energy FY2000-02, where the combined 10-K hides the parent's statements).
- `bust_label` is 1 when the firm files a bankruptcy petition (Chapter 11 or 7, prepackaged included) within 3 years after the firm-year's own 10-K, 0 when it does not, and empty where the 10-K came out after the petition and in the AI era, whose outcome is not known yet. `capex/labels.py` finds the petitions in each firm's 8-Ks (item 3 before August 2004, item 1.03 after), keeps only those whose text describes a petition by the registrant, and cross-checks the dates against the Florida-UCLA-LoPucki Bankruptcy Research Database; the events are in `data/bust_events.csv`. The bust wave is the petitions up to the largest gap between petitions after the last panel 10-K (it ends with Calpine, December 2005), and 3 years is the shortest horizon that gives every one of them a positive year. Details and the 8-K text behind each petition: `reports/bust_label.md`.

## Experiments

```bash
python -m capex.model        # leave-one-boom-out experiments, reports/experiments.md
python -m capex.similarity   # H1, H2 and the negative control, reports/h1_h2.md (about 7 minutes)
python -m capex.failure      # failure analysis tables, reports/failure_analysis.md
```

The first two read only `data/panel.csv`. The failure analysis also reads the XBRL facts cached by `make data`. None of them makes a network request. The plan they follow, written before the first fit, is `docs/experiment_plan.md`. No model beat the baseline by the margin the plan set, so the selected system is the baseline: capex / D&A, higher is riskier.

## Scoring a firm

```bash
python -m capex.score --ticker AVGO --layer chips
python -m capex.score --cik 1326801 --layer infrastructure --offline
```

The scorer downloads the firm's XBRL facts (two requests, cached in `data/raw/`, so it needs `SEC_USER_AGENT` the first time) and runs them through the same extraction, cleaning and feature code as the AI-era panel. For each fiscal year from 2021 it prints the build features, the score (capex / D&A), its percentile among the labeled past builders at the same boom stage, the share of those past firm-years at or above it that filed for bankruptcy within 3 years, and the three past builder firm-years closest on the build features. `--layer` (energy, chips, infrastructure, applications) sets the boom stage from the AI boom start the build estimated for that layer; without it, the firm is compared with every past builder. `--out file.csv` saves the table. `--offline` works for any firm whose facts are already in `data/raw/`.

The score ranks; it is not a probability. Its held-out AUC is 0.72 pooled over the three past booms and 0.62 within telecom (`reports/experiments.md`). D&A includes the amortization of acquired intangibles, so a firm that grew by acquisition (Broadcom) shows a low ratio for a reason unrelated to its building.

## The package PDF

```bash
python package/build.py
```

Builds `build/package/Bjornberg_Pellegrino_Capstone_Final_Package.pdf` from the documents and reports in the repository, with an overview (`package/overview.md`) and two figures drawn from `data/experiments.csv` and `data/h1_h2.csv`. It needs pandoc, Node with Playwright and Chromium, and matplotlib, none of which the system itself uses. The cover names the commit and tag it was built from.
