"""Build data/panel.csv, data/provenance.csv and reports/data_quality.md.

    python -m capex.build            # downloads what is not cached yet
    python -m capex.build --offline  # cache only; fails on anything missing
"""
from __future__ import annotations

import argparse
import json
import logging
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

from capex import boom_dating, labels, quality, xbrl_dims
from capex.edgar_index import ANNUAL_FORMS, FOREIGN_FORMS, filings
from capex.edgar_text import Value, fiscal_year, lease_pv, parse_filing
from capex.features import add_features
from capex.sec_client import ROOT, SECClient
from capex.xbrl import extract

log = logging.getLogger("capex")

RAW_FIELDS = ["revenue", "capex", "dna", "ocf", "ppe_gross", "accum_depr", "cip", "total_assets",
              "current_assets", "current_liabilities", "lt_debt", "distressed_debt", "operating_lease_liab", "finance_lease_liab",
              "debt_ex_oplease", "debt_incl_oplease", "total_liabilities", "equity",
              "retained_earnings", "operating_income", "pretax_income", "interest_expense", "net_income"]
FEATURES = ["capex_to_revenue", "capex_to_dna", "capex_growth_minus_revenue_growth", "asset_turnover",
            "implied_asset_life", "funding_gap", "debt_growth", "debt_growth_incl_oplease", "roic", "roic_incl_oplease",
            "wc_to_ta", "re_to_ta", "ebit_to_ta", "equity_to_liabilities"]
# balance sheet (point-in-time) fields; everything else in RAW_FIELDS is a flow
STOCK_FIELDS = {"cip", "total_assets", "current_assets", "current_liabilities", "lt_debt", "distressed_debt", "equity",
                "total_liabilities", "retained_earnings", "ppe_gross", "accum_depr"}
ID = ["firm", "cik", "group", "layer", "era", "fiscal_year", "years_since_boom_start"]


def load_universe(path: Path) -> tuple[list[dict], dict]:
    cfg = yaml.safe_load(path.read_text())
    firms = [dict(f) for f in cfg["firms"]]
    for c in cfg["controls"]:
        for era in ("past", "ai"):
            firms.append({**c, "group": f"control_{era}", "layer": "control", "era": era})
    for f in firms:
        f["ciks"] = f["cik"] if isinstance(f["cik"], list) else [f["cik"]]
    return firms, cfg


# ---------------------------------------------------------------- past era

def past_values(client: SECClient, firm: dict, years: tuple[int, int], prov: list, dropped: list,
                checks: list) -> dict[int, dict[str, float]]:
    lo, hi = years
    cands: dict[tuple[int, str], list[tuple]] = {}
    leases: dict[int, tuple] = {}
    n_filings = 0
    foreign = False
    # a 10-K whose period ends less than ten months after the previous one covers a
    # transition period (ICG moved its year end from September to December in 1996):
    # its balance sheet is a real year-end, but its flows are for a few months only
    ends = sorted({date.fromisoformat(f["reportDate"]) for cik in firm["ciks"] for f in filings(client, cik)
                   if f["form"] in ANNUAL_FORMS and "/A" not in f["form"] and f["reportDate"]})
    # dates a few days apart are the same year end (amendments, 52/53-week calendars)
    transition = {d for d, prev in zip(ends[1:], ends) if 31 <= (d - prev).days < 300}
    for cik in firm["ciks"]:
        fl = filings(client, cik)
        foreign |= any(f["form"] in FOREIGN_FORMS for f in fl)
        annual = [f for f in fl if f["form"] in ANNUAL_FORMS and f["reportDate"]]
        by_year: dict[int, list[dict]] = {}
        for f in annual:
            d = date.fromisoformat(f["reportDate"])
            fy = fiscal_year(d.year, d.month)
            if lo <= fy <= hi:
                by_year.setdefault(fy, []).append(f)
        for fy, fs in by_year.items():
            # originals first; an amendment is used only when it is the sole filing for the year
            originals = [f for f in fs if "/A" not in f["form"]] or fs
            for f in originals:
                acc = f["accessionNumber"]
                url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}.txt"
                txt = client.get_text(url)
                if txt is None:
                    log.warning("%s: missing %s", firm["firm"], url)
                    continue
                n_filings += 1
                try:
                    parsed = parse_filing(txt)
                except Exception as e:  # one bad filing should not stop the build
                    log.warning("%s %s: parse error %s", firm["firm"], acc, e)
                    checks.append({"firm": firm["firm"], "accession": acc, "issue": f"parse error: {e}"})
                    continue
                if parsed["fy"] is None:
                    continue
                short = date.fromisoformat(f["reportDate"]) in transition
                if short:
                    checks.append({"firm": firm["firm"], "accession": acc, "fiscal_year": parsed["fy"],
                                   "issue": "transition-period 10-K: balance sheet used, flows dropped"})
                if parsed.get("lease"):
                    prev = leases.get(parsed["fy"])
                    if prev is None or f["filingDate"] > prev[0]:
                        leases[parsed["fy"]] = (f["filingDate"], acc, parsed["lease"])
                scale = parsed["diag"].get("scale", {})
                if any(v == "unknown" or "disagrees" in v for v in scale.values()):
                    checks.append({"firm": firm["firm"], "accession": acc, "issue": f"units: {scale}"})
                # cross-check: EX-27 vs statement text for the filing's own year
                e, t = parsed["ex27"].get(parsed["fy"], {}), parsed["text"].get(parsed["fy"], {})
                for fld in ("total_assets", "revenue"):
                    if fld in e and fld in t and e[fld].value:
                        checks.append({"firm": firm["firm"], "accession": acc, "fiscal_year": parsed["fy"],
                                       "issue": f"ex27_vs_text_{fld}",
                                       "ratio": t[fld].value / e[fld].value})
                for src in ("ex27", "text"):
                    for y, vals in parsed[src].items():
                        for fld, v in vals.items():
                            if fld.startswith("_") or fld not in RAW_FIELDS:
                                continue
                            if short and fld not in STOCK_FIELDS:
                                continue
                            cands.setdefault((y, fld), []).append(
                                (src, f["filingDate"], acc, v, parsed["fy"]))
    if n_filings == 0:
        reason = "files 20-F/40-F (foreign issuer)" if foreign else f"no 10-K for FY{lo}-{hi}"
        dropped.append({"firm": firm["firm"], "era": firm["era"], "cik": firm["ciks"], "reason": reason})
        return {}
    # a later 10-K may fill a gap in year y only if it reports the same entity for y: after
    # a reverse merger (Qwest's FY2000 10-K shows US West's history) its revenue and total
    # assets for y are a different firm's. Off by more than half -> not used for y. Revenue is
    # no test: netting energy trading revenue in 2002 (EITF 02-3) cut it with no change of firm.
    own = {}  # the value the year's own 10-K gives, preferring EX-27 as the selection below does
    for (y, fld), cs in cands.items():
        mine = [c for c in cs if c[4] == y]
        if mine:
            own[(y, fld)] = max(mine, key=lambda c: (c[3].source == "ex27", c[3].source != "ex27-multi", c[1]))[3].value
    other_entity: set[tuple[int, str]] = set()
    for (y, fld), cs in cands.items():
        if fld != "total_assets" or not own.get((y, fld)):
            continue
        for c in cs:
            if c[4] > y and c[3].value and not 2 / 3 <= c[3].value / own[(y, fld)] <= 1.5:
                other_entity.add((y, c[2]))
    # restated history does not revert: filings after a flagged one show the same other
    # entity, and so do the flagged filing's earlier years (whose balance sheets it omits)
    acc_fy = {c[2]: c[4] for cs in cands.values() for c in cs}
    cutoff: dict[int, int] = {}
    for y, acc in other_entity:
        for y2 in range(lo - 5, y + 1):
            cutoff[y2] = min(cutoff.get(y2, 9999), acc_fy[acc])
    for y, acc in sorted(other_entity):
        checks.append({"firm": firm["firm"], "accession": acc, "fiscal_year": y,
                       "issue": "later 10-K reports a different entity for this year: it and later 10-Ks not used to fill it"})
    out: dict[int, dict[str, float]] = {}
    for (y, fld), cs in cands.items():
        cs = [c for c in cs if c[4] < cutoff.get(y, 9999)]
        if not cs:
            continue
        # as filed (decision 2026-12-05): a year's own 10-K first, else the nearest later one,
        # so later restatements only fill gaps; within a filing EX-27 beats statement text;
        # among filings for the same year (amendments) the latest wins
        best = max(cs, key=lambda c: (c[4] == y, -(c[4] - y), c[3].source == "ex27", c[3].source != "ex27-multi", c[1]))
        out.setdefault(y, {})[fld] = best[3].value
        prov.append({"firm": firm["firm"], "era": firm["era"], "fiscal_year": y, "field": fld,
                     "value": best[3].value, "source": best[3].source if best[0] == "ex27" else best[0], "detail": best[3].detail,
                     "accession": best[2], "filed": best[1]})
    for y, v in out.items():
        # 1990s operating leases were off balance sheet; capitalize the footnote schedule
        # (rating-agency method) at the firm's own borrowing rate, interest / long-term debt
        v["debt_ex_oplease"] = v.get("lt_debt")
        if y in leases and v.get("lt_debt") is not None:
            filed, acc, lease = leases[y]
            ie, ltd = v.get("interest_expense"), v.get("lt_debt")
            rate = min(max(ie / ltd, 0.05), 0.15) if ie and ltd and ltd > 0 else 0.08
            pv = lease_pv(lease["p"], lease["later"], rate)
            v["operating_lease_liab"] = pv
            v["debt_incl_oplease"] = v["lt_debt"] + pv
            prov.append({"firm": firm["firm"], "era": firm["era"], "fiscal_year": y,
                         "field": "operating_lease_liab", "value": pv, "source": "text-lease",
                         "detail": f"PV of footnote schedule at {rate:.1%}; "
                                   f"{'validated against table total' if lease['validated'] else 'not validated'}"
                                   f"{'; prose' if lease.get('prose') else ''}",
                         "accession": acc, "filed": filed})
    return out


# ---------------------------------------------------------------- AI era

def ai_values(client: SECClient, firm: dict, years: tuple[int, int], spec: dict, prov: list,
              dropped: list, checks: list, as_filed: bool = True,
              cip_from: int | None = None) -> dict[int, dict[str, float]]:
    lo, hi = years
    out: dict[int, dict[str, float]] = {}
    for cik in firm["ciks"]:
        body = client.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
        if body is None:
            continue
        facts = json.loads(body)
        gaap = facts.get("facts", {}).get("us-gaap", {})
        # a firm that never tags any debt in any 10-K (Palantir, C3.ai) has no borrowings
        no_debt_ever = not any(t in gaap for t in spec["lt_debt"]["tags"])
        for y, vals in extract(facts, spec, as_filed).items():
            if not lo <= y <= hi:
                continue
            if "distressed_debt" not in vals and "total_assets" in vals:
                vals["distressed_debt"] = Value(0.0, "xbrl", "no LiabilitiesSubjectToCompromise tag: taken as 0")
            if no_debt_ever and "lt_debt" not in vals:
                vals["lt_debt"] = Value(0.0, "xbrl", "no debt tag in any 10-K: taken as 0")
            # debt = long-term debt + lease liabilities; skip finance leases when the
            # debt tag already includes them (LongTermDebtAndCapitalLeaseObligations)
            if "lt_debt" in vals or "operating_lease_liab" in vals or "finance_lease_liab" in vals:
                fin_inside = "CapitalLease" in vals["lt_debt"].detail if "lt_debt" in vals else False
                ex = vals["lt_debt"].value if "lt_debt" in vals else 0.0
                if "finance_lease_liab" in vals and not fin_inside:
                    ex += vals["finance_lease_liab"].value
                note = " (finance leases inside lt_debt)" if fin_inside else ""
                vals["debt_ex_oplease"] = Value(ex, "xbrl", "lt_debt + finance lease liabilities" + note)
                if "operating_lease_liab" in vals:
                    vals["debt_incl_oplease"] = Value(ex + vals["operating_lease_liab"].value, "xbrl",
                                                      "debt_ex_oplease + operating lease liabilities")
            for fld, v in vals.items():
                if fld not in RAW_FIELDS:
                    continue
                out.setdefault(y, {})[fld] = v.value
                prov.append({"firm": firm["firm"], "era": firm["era"], "fiscal_year": y, "field": fld,
                             "value": v.value, "source": "xbrl", "detail": v.detail,
                             "accession": v.detail.split("(")[-1].rstrip(")") if "(" in v.detail else "",
                             "filed": ""})
    if not out:
        dropped.append({"firm": firm["firm"], "era": firm["era"], "cik": firm["ciks"],
                        "reason": f"no annual XBRL facts for FY{lo}-{hi}"})
    if cip_from is not None:
        # construction in progress tagged only as a PP&E dimension: read the 10-K instances
        # (decision 2026-12-06, card r17-cip-dims), for panel years companyfacts leaves empty
        need = {y for y, v in out.items() if y >= cip_from and v.get("cip") is None}
        for y, v in xbrl_dims.cip(client, firm["ciks"], need, as_filed).items():
            out[y]["cip"] = v.value
            prov.append({"firm": firm["firm"], "era": firm["era"], "fiscal_year": y, "field": "cip",
                         "value": v.value, "source": v.source, "detail": v.detail,
                         "accession": v.detail.split("(")[-1].rstrip(")"), "filed": ""})
    text_fallback(client, firm, out, prov, checks)
    return out


TEXT_FALLBACK = ("capex", "dna")


def text_fallback(client: SECClient, firm: dict, out: dict, prov: list, checks: list) -> None:
    """Fill capex and D&A that XBRL lacks from the 10-K's own cash flow statement.

    companyfacts carries only standard us-gaap tags; a firm that used its own tag for a
    line (NVIDIA's capex before FY2022, Alphabet's D&A before FY2021) has none there. The
    year's own 10-K is read first, then the next two (each shows three years of cash flow).
    Every filing read is also checked against XBRL in the years both cover.
    """
    need = {y for y, v in out.items() if any(v.get(f) is None for f in TEXT_FALLBACK)
            and len(v) >= 5}  # skip stub years with only a few facts (pre-IPO comparatives)
    if not need:
        return
    tenks = []
    for cik in firm["ciks"]:
        for f in filings(client, cik):
            if f["form"] in ("10-K", "10-K405") and f["reportDate"] and f.get("primaryDocument"):
                d = date.fromisoformat(f["reportDate"])
                tenks.append((fiscal_year(d.year, d.month), cik, f))
    parsed_by_fy: dict[int, tuple[str, dict]] = {}
    for y in sorted(need):
        for fy in (y, y + 1, y + 2):
            hit = [t for t in tenks if t[0] == fy]
            if not hit:
                continue
            if fy not in parsed_by_fy:
                _, cik, f = hit[0]
                acc = f["accessionNumber"]
                url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{f['primaryDocument']}"
                body = client.get_text(url)
                if body is None:
                    continue
                d = f["reportDate"].replace("-", "")
                txt = f"CONFORMED PERIOD OF REPORT: {d}\n<DOCUMENT>\n<TYPE>10-K\n<TEXT>\n{body}\n</TEXT>\n</DOCUMENT>"
                try:
                    parsed_by_fy[fy] = (acc, parse_filing(txt)["text"])
                except Exception as e:  # one bad filing should not stop the build
                    checks.append({"firm": firm["firm"], "accession": acc, "issue": f"parse error: {e}"})
                    continue
                acc, text = parsed_by_fy[fy]
                for yy, vals in text.items():  # agreement with XBRL where both exist
                    for fld in TEXT_FALLBACK:
                        x = out.get(yy, {}).get(fld)
                        if fld in vals and x and abs(vals[fld].value / x - 1) > 0.02:
                            checks.append({"firm": firm["firm"], "accession": acc, "fiscal_year": yy,
                                           "issue": f"10-K text {fld} {vals[fld].value / 1e6:.6g}m vs XBRL "
                                                    f"{x / 1e6:.6g}m: text not used for this filing"})
                            parsed_by_fy[fy] = (acc, {})
            acc, text = parsed_by_fy.get(fy, ("", {}))
            for fld in TEXT_FALLBACK:
                if out[y].get(fld) is None and fld in text.get(y, {}):
                    v = text[y][fld]
                    out[y][fld] = v.value
                    prov.append({"firm": firm["firm"], "era": firm["era"], "fiscal_year": y, "field": fld,
                                 "value": v.value, "source": "text-10k", "detail": v.detail,
                                 "accession": acc, "filed": ""})
            if all(out[y].get(f) is not None for f in TEXT_FALLBACK):
                break


# ---------------------------------------------------------------- main

def clean(df: pd.DataFrame, cfg: dict, checks: list, prov: list) -> pd.DataFrame:
    """Exclusions, cross-field checks and derived totals, shared by the build and capex.score."""
    # firm-years excluded by decision (firms.yaml, exclude)
    for ex in cfg.get("exclude", []):
        hit = (df.firm == ex["firm"]) & df.fiscal_year.isin(ex["years"])
        for _, r in df[hit].iterrows():
            checks.append({"firm": r.firm, "fiscal_year": r.fiscal_year, "issue": f"excluded: {ex['reason']}"})
        df = df[~hit]
    # cross-field checks: values that cannot both be true are dropped, not guessed
    bad = df.ppe_gross.notna() & df.dna.notna() & (df.ppe_gross < df.dna)
    for _, r in df[bad].iterrows():  # an asset base smaller than one year's depreciation
        checks.append({"firm": r.firm, "fiscal_year": r.fiscal_year,
                       "issue": f"ppe_gross {r.ppe_gross / 1e6:.4g}m < D&A {r.dna / 1e6:.4g}m: ppe_gross dropped"})
    df.loc[bad, "ppe_gross"] = None
    for c in ("total_assets", "revenue", "ppe_gross", "interest_expense"):  # cannot be negative (a negative
        # interest expense is net interest income, Micron 1997)
        neg = df[c] < 0
        for _, r in df[neg].iterrows():
            checks.append({"firm": r.firm, "fiscal_year": r.fiscal_year,
                           "issue": f"{c} negative ({r[c] / 1e6:.4g}m): dropped"})
        df.loc[neg, c] = None
    df = df.sort_values(["era", "firm", "fiscal_year"])
    ta_prev = df.groupby(["era", "firm"]).total_assets.shift()
    yr_prev = df.groupby(["era", "firm"]).fiscal_year.shift()
    jump = (yr_prev == df.fiscal_year - 1) & ((df.total_assets / ta_prev > 5) | (df.total_assets / ta_prev < 0.2))
    for _, r in df[jump].iterrows():  # flagged for review, kept: mergers and write-offs can do this
        checks.append({"firm": r.firm, "fiscal_year": r.fiscal_year,
                       "issue": "total assets changed more than 5x from the year before (flagged, kept)"})
    # total liabilities = total assets - equity where the filing gives no total (card r2-tl);
    # minority interest and mezzanine preferred end up in liabilities this way
    fill = df.total_liabilities.isna() & df.total_assets.notna() & df.equity.notna()
    df.loc[fill, "total_liabilities"] = df.total_assets - df.equity
    for _, r in df[fill].iterrows():
        prov.append({"firm": r.firm, "era": r.era, "fiscal_year": r.fiscal_year, "field": "total_liabilities",
                     "value": r.total_liabilities, "source": "derived", "detail": "total_assets - equity",
                     "accession": "", "filed": ""})
    return df


def build(offline: bool = False) -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    firms, cfg = load_universe(ROOT / "firms.yaml")
    tags = yaml.safe_load((ROOT / "config" / "tags.yaml").read_text())
    client = SECClient(offline=offline)
    rows, prov, dropped, checks = [], [], [], []
    for f in firms:
        era = cfg["eras"][f["era"]]
        lo, hi = era["years"]
        # extra history before the panel window: growth rates and the boom-start estimate need it
        span = (era["history_from"], hi)
        log.info("%-30s %s", f["firm"], f["era"])
        if era["source"] == "edgar_text":
            vals = past_values(client, f, span, prov, dropped, checks)
        else:
            vals = ai_values(client, f, span, tags["xbrl"], prov, dropped, checks, cip_from=lo)
        for y, v in vals.items():
            rows.append({"firm": f["firm"], "cik": f["ciks"][-1], "group": f["group"], "layer": f["layer"],
                         "era": f["era"], "fiscal_year": y, **{k: v.get(k) for k in RAW_FIELDS}})
    df = pd.DataFrame(rows)
    df = clean(df, cfg, checks, prov)
    (ROOT / "data").mkdir(exist_ok=True)
    hist = df[["firm", "cik", "group", "layer", "era", "fiscal_year"] + RAW_FIELDS].copy()
    for c in RAW_FIELDS:
        hist[c] = hist[c] / 1e6
    hist.sort_values(["era", "group", "firm", "fiscal_year"]).to_csv(
        ROOT / "data" / "history.csv", index=False, float_format="%.6g")
    # boom start per group, estimated from the history just written
    res, ser = boom_dating.estimate(hist)
    groups = dict(df[["group", "era"]].drop_duplicates().values)
    starts = boom_dating.choose_starts(res, groups, {e: cfg["eras"][e]["years"][0] for e in cfg["eras"]},
                                       cfg["boom_dating"]["p_max"])
    boom_dating.write(res, ser, starts)
    df["years_since_boom_start"] = df.fiscal_year - df.group.map(dict(starts[["group", "boom_start"]].values))
    df = add_features(df)
    first = {e: cfg["eras"][e]["years"][0] for e in cfg["eras"]}
    df = df[df["fiscal_year"] >= df["era"].map(first)]
    for c in RAW_FIELDS + ["ebit"]:
        df[c] = df[c] / 1e6  # $ millions
    # bust labels from verified bankruptcy petitions (capex/labels.py)
    ev = labels.events(client, firms, labels.brd_cases(offline))
    ev.to_csv(ROOT / "data" / "bust_events.csv", index=False)
    df, horizon, htable = labels.label(df, pd.DataFrame(prov), ev)
    labels.write_report(ev, htable, horizon, df, ROOT / "reports" / "bust_label.md")
    cols = ID + RAW_FIELDS + ["ebit", "ebit_source"] + FEATURES + ["bust_label", "bust_label_source"]
    df = df[cols].sort_values(["era", "group", "firm", "fiscal_year"]).reset_index(drop=True)
    (ROOT / "data").mkdir(exist_ok=True)
    df.to_csv(ROOT / "data" / "panel.csv", index=False, float_format="%.6g")
    pv = pd.DataFrame(prov)
    pv = pv.merge(df[["firm", "era", "fiscal_year"]], on=["firm", "era", "fiscal_year"])
    pv.sort_values(["era", "firm", "fiscal_year", "field"]).to_csv(ROOT / "data" / "provenance.csv", index=False)
    # sources of the history years (before the panel window) that feed growth rates and boom dating
    ph = pd.DataFrame(prov).merge(pv[["firm", "era", "fiscal_year"]].drop_duplicates(),
                                  on=["firm", "era", "fiscal_year"], how="left", indicator=True)
    ph[ph._merge == "left_only"].drop(columns="_merge").sort_values(["era", "firm", "fiscal_year", "field"]) \
        .to_csv(ROOT / "data" / "provenance_history.csv", index=False)
    quality.write_report(df, pv, pd.DataFrame(dropped), pd.DataFrame(checks), firms, cfg, tags["ranges"],
                         client, ROOT / "reports" / "data_quality.md")
    log.info("panel: %d rows, %d firms; network requests %d, cache hits %d",
             len(df), df[["firm", "era"]].drop_duplicates().shape[0], client.network_requests, client.cache_hits)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true", help="use the data/raw cache only")
    build(ap.parse_args().offline)


if __name__ == "__main__":
    main()
