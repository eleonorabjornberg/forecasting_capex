"""Bust labels for the past-era panel, derived from the filings.

Event. A bankruptcy petition (Chapter 11 or 7, prepackaged included) by the registrant. It is
the only distress event that both label sources record: the firm's own 8-K (item 3 before
August 2004, item 1.03 after) and the Florida-UCLA-LoPucki Bankruptcy Research Database (BRD).
Every candidate 8-K is read, and counts only if its text describes a petition for relief.

Prediction moment. The filing date of the firm-year's own 10-K, the first time its figures
were public.

Bust wave. The petitions up to the largest gap between consecutive petitions after the last
panel 10-K: the booms' own failures, not those of later cycles.

Horizon. The shortest whole number of years H such that every petition of the wave has at
least one firm-year whose 10-K came out within H years before it. Shorter horizons leave some
observed failures with no positive year; longer ones only add earlier years of the same firms.

Label. 1 if the firm files a petition within H years after the firm-year's 10-K, 0 if not;
empty for firm-years whose 10-K came out after the petition and for the AI era, whose
outcome is not known yet.
"""
from __future__ import annotations

import html
import io
import json
import re
import zipfile
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

from capex.sec_client import RAW, SECClient

BRD_URL = "https://lopucki.law.ufl.edu/download_cases_table.php"
BRD_CITE = "Florida-UCLA-LoPucki Bankruptcy Research Database"
# 8-K item numbers for bankruptcy: 3 under the rules before 23 August 2004, 1.03 after
OLD_ITEMS_END = "2004-08-23"
MAX_H = 10
CHAPTER = re.compile(r"chapter\s+(11|7|eleven|seven)\b", re.I)
PETITION = re.compile(r"voluntary\s+(?:bankruptcy\s+|chapter\s+(?:11|7)\s+)?petitions?"
                      r"|petitions?\s+for\s+(?:relief|reorganization|bankruptcy)", re.I)
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
# full or abbreviated month ("Nov. 14, 2000" in ICG's press release)
DATE = re.compile(r"\b(" + "|".join(m[:3] for m in MONTHS) + r")[a-z]*\.?\s+(\d{1,2}),\s+(\d{4})")


def _filings(client: SECClient, cik: int) -> list[dict]:
    """Every filing with its 8-K items (recent page plus older pages)."""
    base = "https://data.sec.gov/submissions/"
    body = client.get(f"{base}CIK{cik:010d}.json")
    if body is None:
        return []
    sub = json.loads(body)
    pages = [sub["filings"]["recent"]]
    for f in sub["filings"].get("files", []):
        b = client.get(base + f["name"])
        if b:
            pages.append(json.loads(b))
    out = []
    for p in pages:
        n = len(p["accessionNumber"])
        items = p.get("items") or [""] * n
        for i in range(n):
            out.append({"form": p["form"][i], "filed": p["filingDate"][i], "accession": p["accessionNumber"][i],
                        "items": items[i] or ""})
    return out


def _is_bankruptcy_8k(f: dict) -> bool:
    if not f["form"].startswith("8-K"):
        return False
    items = [x.strip() for x in f["items"].split(",")]
    return "1.03" in items or (f["filed"] < OLD_ITEMS_END and "3" in items)


def read_petition(text: str, filed: str) -> dict | None:
    """The petition described in an 8-K, or None if the text describes none.

    The date is the last full date written before the petition wording, within 300
    characters, and no later than the 8-K itself; failing that, the 8-K's filing date."""
    flat = re.sub(r"<[^>]+>", " ", text)  # HTML 8-Ks (NRG 2003: "May&nbsp;14, 2003")
    flat = re.sub(r"\s+", " ", html.unescape(flat))
    for m in PETITION.finditer(flat):
        window = flat[max(0, m.start() - 600): m.end() + 600]
        ch = CHAPTER.search(window)
        if not ch:
            continue
        before = flat[max(0, m.start() - 300): m.start()]
        when = None
        for d in DATE.finditer(before):
            try:
                cand = date(int(d.group(3)), [m[:3] for m in MONTHS].index(d.group(1)) + 1, int(d.group(2)))
            except ValueError:
                continue
            if date.fromisoformat(filed) - timedelta(days=90) <= cand <= date.fromisoformat(filed):
                when = cand
        chapter = "7" if ch.group(1).lower() in ("7", "seven") else "11"
        snippet = flat[max(0, m.start() - 160): m.end() + 60].strip()
        return {"petition_date": (when or date.fromisoformat(filed)).isoformat(),
                "date_source": "8-K text" if when else "8-K filing date", "chapter": chapter, "snippet": snippet}
    return None


def brd_cases(offline: bool, raw: Path = RAW) -> pd.DataFrame:
    """The BRD cases table, cached under data/raw. Downloaded with a generic client name:
    the SEC contact in SEC_USER_AGENT is for the SEC only."""
    path = raw / "lopucki.law.ufl.edu" / "download_cases_table.zip"
    if not path.exists():
        if offline:
            raise RuntimeError(f"offline and not cached: {BRD_URL}")
        r = requests.get(BRD_URL, timeout=120, headers={"User-Agent": "forecasting_capex course project"})
        r.raise_for_status()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(r.content)
    z = zipfile.ZipFile(path)
    name = next(n for n in z.namelist() if n.endswith(".csv"))
    b = pd.read_csv(io.BytesIO(z.read(name)), encoding="latin-1", dtype=str)
    b["cik"] = pd.to_numeric(b.CikBefore, errors="coerce")
    b["date_filed"] = pd.to_datetime(b.DateFiled, format="%m/%d/%Y", errors="coerce")
    # a case with no order for relief (NRG's involuntary case of 2002) is not a bankruptcy
    return b[b.Chapter.isin(["7", "11"]) & b.date_filed.notna()][["cik", "NameCorp", "date_filed", "Chapter"]]


def events(client: SECClient, firms: list[dict], brd: pd.DataFrame) -> pd.DataFrame:
    """One row per past-era firm with a verified bankruptcy 8-K or a BRD case (first of each)."""
    rows = []
    for f in firms:
        if f["era"] != "past":
            continue
        sec = None
        cands = sorted(((c, x) for c in f["ciks"] for x in _filings(client, c) if _is_bankruptcy_8k(x)),
                       key=lambda cx: cx[1]["filed"])
        for c, x in cands:
            acc = x["accession"]
            text = client.get_text(f"https://www.sec.gov/Archives/edgar/data/{c}/{acc}.txt")
            if not text:
                continue
            pet = read_petition(text, x["filed"])
            if pet and (sec is None or pet["petition_date"] < sec["petition_date"]):
                sec = {**pet, "sec_accession": acc, "sec_8k_filed": x["filed"]}
        hit = brd[brd.cik.isin(f["ciks"])].sort_values("date_filed")
        b = hit.iloc[0] if len(hit) else None
        if sec is None and b is None:
            continue
        rows.append({"firm": f["firm"], "group": f["group"],
                     "petition_date": sec["petition_date"] if sec else b.date_filed.date().isoformat(),
                     "chapter": sec["chapter"] if sec else b.Chapter,
                     "sec_accession": sec["sec_accession"] if sec else "",
                     "sec_8k_filed": sec["sec_8k_filed"] if sec else "",
                     "sec_date_source": sec["date_source"] if sec else "",
                     "brd_date_filed": b.date_filed.date().isoformat() if b is not None else "",
                     "brd_chapter": b.Chapter if b is not None else "",
                     "snippet": sec["snippet"] if sec else ""})
    ev = pd.DataFrame(rows)
    if ev.empty:
        return ev
    d_sec = pd.to_datetime(ev.petition_date)
    d_brd = pd.to_datetime(ev.brd_date_filed.replace("", None))
    ev["agreement"] = "SEC only"
    ev.loc[ev.sec_accession.eq(""), "agreement"] = "BRD only"
    both = ev.sec_accession.ne("") & d_brd.notna()
    ev.loc[both & ((d_sec - d_brd).abs().dt.days <= 7), "agreement"] = "both, within 7 days"
    ev.loc[both & ((d_sec - d_brd).abs().dt.days > 7), "agreement"] = "both, dates differ"
    return ev


def filing_dates(prov: pd.DataFrame) -> pd.DataFrame:
    """The filing date of each past-era firm-year's own 10-K: the earliest filing any of its
    values come from (a 10-K cannot report a year that ends after it)."""
    p = prov[(prov.era == "past") & prov.filed.astype(str).str.match(r"\d{4}-\d{2}-\d{2}")]
    return p.groupby(["firm", "fiscal_year"]).filed.min().rename("filed_10k").reset_index()


def bust_wave(pet: pd.Series, last_10k: pd.Timestamp) -> pd.Series:
    """The petitions that belong to the booms' bust: those up to the largest gap between
    consecutive petitions after the last panel 10-K. Later petitions (Conexant 2013,
    GenOn 2017) belong to other cycles."""
    d = pet.sort_values()
    after = d[d > last_10k]
    if len(after) < 2:
        return d
    gaps = after.diff().iloc[1:]
    end = after.loc[gaps.idxmax()] - pd.Timedelta(days=1)  # the petition after the largest gap starts a new cycle
    return d[d <= end]


def choose_horizon(rows: pd.DataFrame, ev: pd.DataFrame) -> tuple[int, pd.DataFrame]:
    """Smallest H (years) at which every petition of the bust wave has a positive firm-year."""
    last = pd.to_datetime(rows.filed_10k).max()
    wave = bust_wave(ev.set_index("firm").petition_date.map(pd.Timestamp), last)
    table = []
    for h in range(1, MAX_H + 1):
        missed = []
        for firm, d in wave.items():
            fd = pd.to_datetime(rows.loc[rows.firm == firm, "filed_10k"])
            if not ((fd < d) & (fd >= d - pd.DateOffset(years=h))).any():
                missed.append(firm)
        table.append({"H": h, "petitions_in_wave": len(wave), "with_a_positive_year": len(wave) - len(missed),
                      "missed": ", ".join(missed)})
        if not missed:
            return h, pd.DataFrame(table)
    raise RuntimeError("no horizon up to MAX_H captures every petition")


def label(panel: pd.DataFrame, prov: pd.DataFrame, ev: pd.DataFrame) -> tuple[pd.DataFrame, int, pd.DataFrame]:
    rows = panel.merge(filing_dates(prov), on=["firm", "fiscal_year"], how="left")
    past = rows.era.eq("past") & rows.filed_10k.notna()
    h, table = choose_horizon(rows[past], ev)
    pet = rows.firm.map(ev.set_index("firm").petition_date).map(lambda x: pd.Timestamp(x) if isinstance(x, str) else pd.NaT)
    acc = rows.firm.map(ev.set_index("firm").sec_accession)
    fd = pd.to_datetime(rows.filed_10k)
    after = pet.notna() & (fd >= pet)
    pos = pet.notna() & (fd < pet) & (pet <= fd + pd.DateOffset(years=h))
    rows["bust_label"] = pd.NA
    rows.loc[past & ~after, "bust_label"] = pos[past & ~after].astype(int)
    src = pd.Series(pd.NA, index=rows.index, dtype=object)
    src[past & pos] = ("petition " + pet[past & pos].dt.date.astype(str) + "; 8-K " + acc[past & pos].fillna("")
                       + "; " + BRD_CITE)
    src[past & ~after & ~pos] = f"no petition within {h} years of the 10-K (SEC 8-K items 3 and 1.03; {BRD_CITE})"
    src[past & after] = "10-K filed after the petition: not labeled"
    src[rows.era.eq("past") & rows.filed_10k.isna()] = "no 10-K filing date: not labeled"
    src[rows.era.eq("ai")] = "AI era: outcome not known yet"
    rows["bust_label_source"] = src
    return rows.drop(columns="filed_10k"), h, table


def write_report(ev: pd.DataFrame, table: pd.DataFrame, h: int, panel: pd.DataFrame, path: Path) -> None:
    past = panel[panel.era.eq("past")]
    by = past.groupby("group").agg(firm_years=("firm", "size"),
                                   labeled=("bust_label", lambda s: s.notna().sum()),
                                   positive=("bust_label", lambda s: (s == 1).sum()),
                                   firms_positive=("firm", lambda s: s[past.loc[s.index, "bust_label"] == 1].nunique()))
    lines = ["# Bust labels", "",
             "Built by `python -m capex.build` (`capex/labels.py`). Rule in the module docstring.", "",
             f"Horizon chosen from the data: **{h} years**.", "",
             "## Horizon search", "", table.to_markdown(index=False), "",
             "## Petitions", "",
             ev.drop(columns=["snippet"]).to_markdown(index=False), "",
             "## Labels by group (past era)", "", by.to_markdown(), "",
             "## 8-K text read for each SEC petition", ""]
    for _, r in ev[ev.sec_accession.ne("")].iterrows():
        lines += [f"- {r.firm} ({r.sec_accession}): \"{r.snippet}\""]
    lines += ["", f"Source of the BRD dates: {BRD_CITE}, cases table of 12 January 2023 "
              "(https://lopucki.law.ufl.edu). Used to cross-check the SEC dates."]
    path.write_text("\n".join(lines) + "\n")
