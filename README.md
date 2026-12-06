# forecasting_capex

## Rebuilding the data

The pipeline turns public SEC filings into `data/panel.csv` (one row per firm per fiscal year, $ millions), `data/history.csv` (the raw fields back to 1991 and 2009, used to date the booms), `data/provenance.csv` (source, tag or label, and accession for every value) and `reports/data_quality.md`.

Setup, once (Python 3.12):

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

The SEC requires a contact in the User-Agent of every request. Set yours, either in the shell or in a `.env` file in the repo root (gitignored):

```bash
export SEC_USER_AGENT="Your Name your@email.com"
```

Build:

```bash
make data
```

The first run downloads about 520 files from EDGAR at 8 requests per second and caches them in `data/raw/` (gitignored). Later runs read the cache and make no requests; `python -m capex.build --offline` enforces that. Tests: `make test`.

The build also dates each group's boom from `data/history.csv` (`python -m capex.boom_dating` re-runs that step alone). It fits a normal / boom / normal step to each group's aggregate capex / D&A and writes `data/boom_starts.csv`, `data/boom_series.csv` and `reports/boom_dating.md` (start and end years, a 90% set for the start, a permutation p-value, and the same fit on the median firm). `years_since_boom_start` uses the median-firm estimate, which a few large firms cannot move. A group keeps its own start when its boom is significant and still running when the panel window opens. Significant means p < 0.05 (set in `firms.yaml`), or, for a series too short to get under 0.05 at all, a p no higher than a clean step of the same shape would get (AI energy has six years, and its floor is 0.072). Other groups, including the controls, take the median start of their era.

### Sources

- Past booms (FY1995 to 2002) and the controls in that era come from 10-K full-submission text files. Balance sheet and income items come from the EX-27 Financial Data Schedule, multiplier applied; capex, D&A and operating cash flow come from the cash flow statement; retained earnings and operating income from the statement text. EX-27 ended in mid-2001, so FY2001 and FY2002 rely on the statement text. Values are as filed: a year comes from that year's own 10-K, and a later 10-K fills in only what it lacks, so later restatements and pooling-of-interests mergers don't rewrite history. A later 10-K whose total assets for that year differ from the year's own 10-K by more than half reports another entity (Qwest's FY2000 10-K carries US West's history after the reverse merger), so neither it nor any later 10-K fills that year or the years before it. Within a filing, EX-27 beats statement text, with two exceptions: a BONDS of 0 yields to long-term debt on the balance sheet (many filers entered their debt under other tags), and an EX-27 holding several years side by side (Dynegy, Micron, Vitesse) only fills what the text lacks. Where an EX-27 enters credits as negatives, its balance sheet and revenue signs are flipped and its income lines are not used. Convertible notes on their own balance sheet row are added to long-term debt. A "Notes payable" row below total current liabilities is long-term debt when no other debt row exists. Property bought "in acquisitions" is not capex. A first column covering a partial period from inception is not a fiscal year, and its flows are dropped. Operating cash flow left as an unlabeled subtotal under "Cash Flows from Operations:" (Allegheny Energy) is read when it equals the sum of the rows above it in every column. Recourse and non-recourse debt rows below total current liabilities are summed into long-term debt, as are noncurrent notes payable and "Other long-term debt". Retained earnings shown only in the equity statement (Aquila) come from its year-end balance row, when that block's net income matches the income statement. An EX-99 exhibit is read as the annual report only when the 10-K and its EX-13 hold no cash flow statement and the exhibit holds an auditor's report on the registrant (Clorox FY2001-02). Capex reported on several rows by kind ("Capital expenditures - telephone plant", "- other") is summed, and D&A split over indented rows ("Depreciation and amortization:" then property, intangibles, software) is summed up to the first row back at the heading's level. Where the balance sheet shows only net PP&E (most FY2000-02 filings), gross PP&E comes from the property note, used only when the note's net row ties to the balance sheet. Parent-only schedules (Schedule I, statements "of the registrant", unconsolidated balance sheets) are never read as the firm's statements. Where equity is left as an unlabeled subtotal under its heading (Coca-Cola), it is the last row of the equity section above the total of liabilities and equity. Net income is the bottom line, after accounting changes and extraordinary items, as in EX-27; a "net loss from continuing operations" row is not net income. A loss-making firm that reports no income tax row has no pretax line; its result before extraordinary items is taken as pretax income. Revenue shown as an unlabeled total under a "Revenues" heading is used when it equals the sum of the rows above it. Tables with a transition or stub column (a changed fiscal year end, or pre- and post-bankruptcy periods) are skipped, and a 10-K that covers a transition period gives its balance sheet only.
- AI-era firms (FY2021 on) and the controls in that era come from the XBRL companyfacts API, 10-K annual facts only. `config/tags.yaml` holds the fallback tag list for each field; the tag used for each value is in `data/provenance.csv`. companyfacts holds only standard us-gaap tags, so where a firm tagged capex or D&A with its own tag (NVIDIA's capex for FY2012-2020, Alphabet's D&A for FY2013-2020), the build reads that line from the cash flow statement of the 10-K document, checked against XBRL in the years both cover.
- Firms, CIKs, groups, layers and boom start years are in `firms.yaml`. Each CIK was checked with `python -m capex.resolve_cik "<name>"`, which lists candidate filers with their 10-K and 20-F years.

### Assumptions

- Fiscal year is the calendar year of the period end, minus one when the period ends before June (Oracle's May 2024 year is FY2023; Microsoft's June 2024 year is FY2024).
- ROIC = EBIT x (1 - 21%) / (debt ex operating leases + book equity). 21% is today's US statutory rate, used in both eras so the two are comparable; firms in the 1990s faced 35%.
- EBIT is pretax income plus interest expense, with operating income when either piece is missing (`ebit_source`). ROIC and the Altman Z'' input use the same EBIT.
- Two debt measures; the model uses `debt_ex_oplease` (`roic`, `debt_growth`), and the `_incl_oplease` columns are the robustness check. `debt_ex_oplease` is long-term debt plus finance (capital) leases, which 1990s balance sheets already carried. `debt_incl_oplease` adds operating leases: reported liabilities in the AI era (ASC 842), and in the past era the present value of the 10-K footnote schedule of future minimum payments, discounted at the firm's interest expense / long-term debt (clipped to 5-15%, 8% when unknown).
- Values that cannot be true are dropped and listed in the quality report: negative assets, revenue or interest expense (a negative interest expense is net interest income), and gross PP&E below one year's D&A. An EX-27 whose MULTIPLIER contradicts two agreeing statement units lines is rescaled to them.
- Missing total liabilities are filled as total assets minus equity (source `derived` in provenance).
- D&A is depreciation plus amortization of intangibles in both eras. The text parser adds a separate amortization row to a depreciation-only row; XBRL takes the largest D&A tag each year and, when the only one is depreciation (Intel, Oracle, Texas Instruments, Intuit), adds the amortization tag. Microsoft tags its cash flow line with its own tag, so its D&A is the note figures (depreciation plus intangibles amortization, rounded to $0.1bn), without the "other" items the cash flow line includes.
- Firm-years excluded by decision are listed under `exclude` in `firms.yaml` (Allegheny Energy FY2000-02, where the combined 10-K hides the parent's statements).
- `bust_label` and `bust_label_source` are empty and filled by hand.
