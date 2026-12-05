"""Dev helper: list EDGAR candidates for a company name with their annual-report years.

    python -m capex.resolve_cik "Level 3" "Global Crossing" --cik 1061322

Used to fill firms.yaml by hand; it is not part of the build. A CIK goes into
firms.yaml only after its filer name and 10-K years have been checked here.
"""
from __future__ import annotations

import argparse

from capex.edgar_index import annual_years, filings, name_of, search_company
from capex.sec_client import SECClient


def show(client: SECClient, cik: int, label: str = "") -> None:
    yrs = annual_years(filings(client, cik))
    k, f = yrs["10-K"], yrs["20-F"]
    span = f"{k[0]}-{k[-1]} ({len(k)})" if k else "-"
    fspan = f"{f[0]}-{f[-1]}" if f else "-"
    print(f"  {cik:>8}  {name_of(client, cik)[:45]:45}  10-K {span:18} 20-F {fspan}  {label}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--cik", type=int, action="append", default=[])
    ap.add_argument("--max", type=int, default=6)
    a = ap.parse_args()
    c = SECClient()
    for n in a.names:
        print(n)
        for cik, nm in search_company(c, n)[: a.max]:
            show(c, cik)
    for cik in a.cik:
        show(c, cik)


if __name__ == "__main__":
    main()
