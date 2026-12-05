"""Write reports/data_quality.md from the built panel and its provenance."""
from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd

CORE = ["revenue", "capex", "dna", "ocf", "ppe_gross", "total_assets", "lt_debt",
        "current_assets", "current_liabilities", "equity", "total_liabilities",
        "retained_earnings", "operating_income", "ebit"]

# WorldCom FY1999, $ millions, read by hand from the 10-K (accession 0000931763-00-000735)
WORLDCOM_1999 = {"revenue": 37_120, "ppe_gross": 33_728, "capex": 8_716, "dna": 4_354, "ocf": 11_005}


def _fmt(v) -> str:
    if v is None or (not isinstance(v, str) and pd.isna(v)):
        return ""
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() and abs(v) < 1e5 else f"{v:.3g}"
    return str(v)


def _md(df: pd.DataFrame) -> str:
    if df.empty:
        return "_none_\n"
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(_fmt(v) for v in r) + " |")
    return "\n".join(lines) + "\n"


def worldcom_check(df: pd.DataFrame) -> tuple[bool, pd.DataFrame]:
    r = df[(df.firm == "WorldCom") & (df.fiscal_year == 1999)]
    rows = []
    for k, exp in WORLDCOM_1999.items():
        got = float(r[k].iloc[0]) if len(r) and pd.notna(r[k].iloc[0]) else None
        rows.append({"field": k, "expected_$m": exp, "panel_$m": got,
                     "pass": got is not None and abs(got - exp) < 0.5})
    t = pd.DataFrame(rows)
    return bool(t["pass"].all()), t


def write_report(df, prov, dropped, checks, firms, cfg, ranges, client, path: Path) -> None:
    out = [f"# Data quality report\n\nBuilt {date.today().isoformat()} by `python -m capex.build`. "
           "Values in $ millions. Generated file: edit the code, not this report.\n"]

    # summary
    n_firms = df[["firm", "era"]].drop_duplicates()
    summ = df.groupby(["era", "group"]).agg(firms=("firm", "nunique"), rows=("firm", "size")).reset_index()
    out.append(f"## Summary\n\n{len(df)} firm-years from {len(n_firms)} firm-era series "
               f"({len(firms)} in firms.yaml). Network requests this run: {client.network_requests}; "
               f"cache hits: {client.cache_hits}.\n\n" + _md(summ))

    ok, wc = worldcom_check(df)
    out.append(f"## WorldCom unit test (FY1999)\n\n**{'PASS' if ok else 'FAIL'}**. Also covered by "
               "`tests/test_edgar_text.py` against the cached filing.\n\n" + _md(wc))

    # dropped
    out.append("## Firms dropped\n\n" + _md(dropped) if not dropped.empty else "## Firms dropped\n\n_none_\n")
    declared = {(f["firm"], f["era"]) for f in firms}
    got = set(map(tuple, n_firms.values))
    silent = sorted(declared - got - set(zip(dropped.get("firm", []), dropped.get("era", []))))
    if silent:
        out.append("Also absent from the panel (filings found, but no years in range survived): "
                   + ", ".join(f"{a} ({b})" for a, b in silent) + "\n")

    # coverage grid: number of core fields present per firm-year
    cov = df.assign(n=df[CORE].notna().sum(axis=1))
    out.append(f"## Coverage per firm and year\n\nCell = core fields present out of {len(CORE)} "
               f"({', '.join(CORE)}). Blank = no row.\n")
    for era in ("past", "ai"):
        g = cov[cov.era == era].pivot_table(index=["group", "firm"], columns="fiscal_year", values="n",
                                            aggfunc="first")
        g = g.reset_index()
        g.columns = [str(c) for c in g.columns]
        out.append(f"\n### Era: {era}\n\n" + _md(g.astype(object).where(g.notna(), "")))

    # missing fields
    miss = df.groupby("era")[CORE].apply(lambda x: x.isna().mean().round(3)).T
    miss.insert(0, "field", miss.index)
    out.append("## Share of firm-years missing each field\n\n" + _md(miss.reset_index(drop=True)))
    re_cov = df[df.era == "past"].groupby("group")["retained_earnings"].apply(lambda s: s.notna().mean())
    out.append("Retained earnings coverage, past era (read from balance sheet text): "
               + ", ".join(f"{k} {v:.0%}" for k, v in re_cov.items()) + "\n")

    # sources
    if not prov.empty:
        past = prov[prov.era == "past"]
        src = past.groupby(["field", "source"]).size().unstack(fill_value=0).reset_index()
        out.append("## Sources, past era (EX-27 vs statement text)\n\n" + _md(src))
        x = prov[prov.source == "xbrl"].copy()
        x["tag"] = x["detail"].str.replace(r"\s*\(.*\)$", "", regex=True)
        tags = x.groupby(["field", "tag"]).agg(values=("firm", "size"), firms=("firm", "nunique")).reset_index()
        out.append("## XBRL tags used (AI era and controls)\n\n" + _md(tags))
        by_firm = x.groupby(["firm", "field"])["tag"].agg(lambda s: ", ".join(sorted(set(s)))).unstack()
        multi = by_firm.apply(lambda col: col.str.contains(",", na=False)).any(axis=1)
        if multi.any():
            out.append("Firms that switched tags across years: " + ", ".join(by_firm.index[multi]) + "\n")

    # operating leases and the two debt measures
    lease = df.groupby("era").apply(lambda x: pd.Series({
        "firm-years": len(x),
        "operating leases found": int(x.operating_lease_liab.notna().sum()),
        "share": x.operating_lease_liab.notna().mean(),
        "median op. leases / debt ex leases": (x.operating_lease_liab / x.debt_ex_oplease.where(x.debt_ex_oplease > 0)).median(),
    }), include_groups=False).reset_index()
    out.append("## Operating leases\n\nPast era: present value of the 10-K footnote schedule of future minimum "
               "payments. AI era: reported operating lease liabilities (noncurrent).\n\n" + _md(lease))
    if not prov.empty:
        lp = prov[prov.field == "operating_lease_liab"]
        lp = lp[lp.source == "text-lease"]
        if len(lp):
            out.append(f"Past-era schedules validated against the table's own total: "
                       f"{lp.detail.str.contains('validated against').mean():.0%} of {len(lp)}; "
                       f"read from prose: {lp.detail.str.contains('prose').mean():.0%}.\n")

    # EBIT definitions side by side
    pti = df.pretax_income + df.interest_expense
    oi = df.operating_income
    both = pti.notna() & oi.notna()
    gap = ((pti - oi).abs() / oi.abs().where(oi.abs() > 0))[both]
    ebit = df.assign(pti=pti.notna(), oi=oi.notna(), both=both, diff10=(gap > 0.10).reindex(df.index, fill_value=False))
    eb = ebit.groupby("era").agg(firm_years=("firm", "size"), pretax_plus_interest=("pti", "mean"),
                                 operating_income=("oi", "mean"), both=("both", "sum"),
                                 differ_over_10pct=("diff10", "sum")).reset_index()
    out.append("## EBIT definitions compared\n\nCoverage share of firm-years for each definition, and how often "
               "they differ by more than 10% where both exist.\n\n" + _md(eb))

    # sanity checks
    s = ["## Sanity checks\n"]
    s.append(f"- capex <= 0: {(df.capex <= 0).sum()} firm-years; capex missing: {df.capex.isna().sum()}")
    s.append(f"- D&A <= 0: {(df.dna <= 0).sum()} firm-years; D&A missing: {df.dna.isna().sum()}")
    bal = (df.total_assets - df.total_liabilities - df.equity).abs() / df.total_assets
    s.append(f"- assets vs liabilities + equity off by more than 5%: {(bal > 0.05).sum()} firm-years "
             "(minority interest and mezzanine preferred explain small gaps)")
    out.append("\n".join(s) + "\n")
    rng = []
    for col, (lo, hi) in ranges.items():
        bad = df[(df[col] < lo) | (df[col] > hi)]
        rng.append({"feature": col, "range": f"[{lo}, {hi}]", "outside": len(bad),
                    "examples": "; ".join(f"{r.firm} {r.fiscal_year}: {r[col]:.3g}" for _, r in bad.head(4).iterrows())})
    out.append("\n### Values outside plausible ranges (flagged, kept)\n\n" + _md(pd.DataFrame(rng)))

    if not checks.empty:
        xc = checks[checks.issue.str.startswith("ex27_vs_text", na=False)]
        if not xc.empty:
            off = xc[(xc.ratio - 1).abs() > 0.02]
            out.append(f"\n### EX-27 vs statement text, same filing\n\n{len(xc)} comparisons; "
                       f"{len(off)} differ by more than 2%.\n\n" + _md(off.head(25)))
        other = checks[~checks.issue.str.startswith("ex27_vs_text", na=False)]
        if not other.empty:
            out.append(f"\n### Parse, units and cross-field problems ({len(other)})\n\n"
                       + _md(other.reindex(columns=["firm", "fiscal_year", "accession", "issue"]).fillna("")))

    out.append("\n## Assumptions\n\n"
               "- EBIT = pretax income + interest expense; operating income when either is missing "
               "(`ebit_source`). ROIC and the Altman Z'' input use the same EBIT.\n"
               "- ROIC = EBIT x (1 - 21%) / (debt ex operating leases + book equity); `roic_incl_oplease` "
               "uses debt incl. operating leases. 21% is the post-2018 US statutory rate, applied to both eras "
               "for comparability; 1990s firms faced 35%.\n"
               "- years_since_boom_start uses the boom starts estimated in reports/boom_dating.md (median-firm "
               "fit, p < 0.05 or at the floor a short series allows).\n"
               "- Missing total liabilities = total assets - equity (provenance source `derived`).\n"
               "- Long-term debt excludes current maturities (EX-27 `<BONDS>`, XBRL noncurrent tags first). "
               "`debt_ex_oplease` adds finance (capital) leases, which 1990s balance sheets already carried; "
               "`debt_incl_oplease` adds operating leases too (capitalized from footnotes in the past era).\n"
               "- Fiscal year = calendar year of the period end, minus one if it ends before June.\n"
               "- Past era, as filed: a year's values come from that year's own 10-K, else the nearest later "
               "one; within a filing EX-27 beats statement text. Filings stop at FY2002. A later 10-K whose "
               "total assets for a year differ from that year's own 10-K by more than half reports another "
               "entity (reverse merger, pooling) and does not fill that year or earlier ones.\n"
               "- D&A = depreciation + amortization of intangibles in both eras. AI era: capex and D&A missing "
               "from XBRL (firm-specific tags) are read from the 10-K cash flow statement (source `text-10k`).\n"
               "- Statement tables are read only under a header of years, one column per year. Tables with a "
               "transition or stub column (a repeated year, or more figures than years) are skipped, and a "
               "10-K covering a transition period gives its balance sheet only.\n")
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(out))
