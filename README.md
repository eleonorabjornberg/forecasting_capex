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

The build also dates each group's boom from `data/history.csv` (`python -m capex.boom_dating` re-runs that step alone). It fits a normal / boom / normal step to each group's aggregate capex / D&A and writes `data/boom_starts.csv`, `data/boom_series.csv` and `reports/boom_dating.md` (start and end years, a 90% set for the start, a permutation p-value, and the same fit on the median firm). `years_since_boom_start` uses a group's own start when its boom is significant (p < 0.10, set in `firms.yaml`) and still running when the panel window opens; other groups, including the controls, take the median start of their era.

### Sources

- Past booms (FY1995 to 2002) and the controls in that era come from 10-K full-submission text files. Balance sheet and income items come from the EX-27 Financial Data Schedule, multiplier applied; capex, D&A and operating cash flow come from the cash flow statement; retained earnings and operating income from the statement text. EX-27 ended in mid-2001, so FY2001 and FY2002 rely on the statement text. When two filings report the same year, EX-27 beats text and then the later filing wins.
- AI-era firms (FY2021 on) and the controls in that era come from the XBRL companyfacts API, 10-K annual facts only. `config/tags.yaml` holds the fallback tag list for each field; the tag used for each value is in `data/provenance.csv`.
- Firms, CIKs, groups, layers and boom start years are in `firms.yaml`. Each CIK was checked with `python -m capex.resolve_cik "<name>"`, which lists candidate filers with their 10-K and 20-F years.

### Assumptions

- Fiscal year is the calendar year of the period end, minus one when the period ends before June (Oracle's May 2024 year is FY2023; Microsoft's June 2024 year is FY2024).
- ROIC = EBIT x (1 - 21%) / (debt ex operating leases + book equity). 21% is today's US statutory rate, used in both eras so the two are comparable; firms in the 1990s faced 35%.
- EBIT is pretax income plus interest expense, with operating income when either piece is missing (`ebit_source`). ROIC and the Altman Z'' input use the same EBIT.
- Two debt measures; the model uses `debt_ex_oplease` (`roic`, `debt_growth`), and the `_incl_oplease` columns are the robustness check. `debt_ex_oplease` is long-term debt plus finance (capital) leases, which 1990s balance sheets already carried. `debt_incl_oplease` adds operating leases: reported liabilities in the AI era (ASC 842), and in the past era the present value of the 10-K footnote schedule of future minimum payments, discounted at the firm's interest expense / long-term debt (clipped to 5-15%, 8% when unknown).
- Values that cannot be true are dropped and listed in the quality report: negative assets or revenue, and gross PP&E below one year's D&A. An EX-27 whose MULTIPLIER contradicts two agreeing statement units lines is rescaled to them.
- Missing total liabilities are filled as total assets minus equity (source `derived` in provenance).
- D&A includes amortization in both eras: XBRL takes the largest D&A tag each year, and the text parser adds a separate amortization row to a depreciation-only row.
- Firm-years excluded by decision are listed under `exclude` in `firms.yaml` (Allegheny Energy FY2000-02, where the combined 10-K hides the parent's statements).
- `bust_label` and `bust_label_source` are empty and filled by hand.
