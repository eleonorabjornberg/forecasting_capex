"""Filing lists and company lookups on EDGAR."""
from __future__ import annotations

import json
import re
import urllib.parse

from capex.sec_client import SECClient

ANNUAL_FORMS = ("10-K", "10-K405", "10-KSB", "10-K/A", "10-K405/A")
FOREIGN_FORMS = ("20-F", "40-F", "20-F/A", "40-F/A")


def filings(client: SECClient, cik: int) -> list[dict]:
    """Every filing in the submissions API (recent page plus older pages)."""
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
        for i in range(len(p["accessionNumber"])):
            out.append({k: p[k][i] for k in ("accessionNumber", "form", "filingDate", "reportDate")})
            out[-1]["primaryDocument"] = p.get("primaryDocument", [""] * len(p["accessionNumber"]))[i]
    return out


def name_of(client: SECClient, cik: int) -> str:
    body = client.get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
    return json.loads(body)["name"] if body else ""


def search_company(client: SECClient, name: str) -> list[tuple[int, str]]:
    """Candidate (cik, name) pairs from EDGAR's company search (10-K filers)."""
    q = urllib.parse.quote(name)
    url = ("https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany"
           f"&company={q}&type=10-K&dateb=&owner=include&count=40&output=atom")
    body = client.get_text(url) or ""
    out = []
    for e in re.findall(r"<entry>(.*?)</entry>", body, re.S):
        c = re.search(r"<cik>(\d+)</cik>", e)
        t = re.search(r"<title>([^<]+)</title>", e)
        if c and t:
            out.append((int(c.group(1)), t.group(1)))
    if not out:  # an exact match returns the company page itself
        single = re.search(r"<cik>(\d+)</cik>.*?<conformed-name>([^<]+)", body, re.S)
        if single:
            out.append((int(single.group(1)), single.group(2)))
    return out


def annual_years(fl: list[dict]) -> dict[str, list[int]]:
    """Report-period years of 10-K-type and 20-F-type filings."""
    out = {"10-K": set(), "20-F": set()}
    for f in fl:
        y = f["reportDate"][:4]
        if not y:
            continue
        if f["form"] in ANNUAL_FORMS:
            out["10-K"].add(int(y))
        elif f["form"] in FOREIGN_FORMS:
            out["20-F"].add(int(y))
    return {k: sorted(v) for k, v in out.items()}
