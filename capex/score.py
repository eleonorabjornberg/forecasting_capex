"""Score a firm that is not in the panel: features and the selected score from its XBRL facts.

    python -m capex.score --ticker META --layer infrastructure
    python -m capex.score --cik 1326801 --layer infrastructure --offline

The firm's facts go through the same extraction, cleaning and feature code as the AI-era
panel. The score is the selected system from reports/experiments.md (capex / D&A, B0). It is
placed among the labeled past builders at the same boom stage, next to the bust rate of the
past firm-years at or above it and the closest past analogues on the build features.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from capex import build
from capex.edgar_index import name_of
from capex.features import add_features
from capex.model import BUILD, Prep
from capex.sec_client import SECClient

ROOT = Path(__file__).resolve().parent.parent
TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
LAYER_GROUP = {"energy": "ai_energy", "chips": "ai_chips", "infrastructure": "ai_datacenter",
               "applications": "ai_applications"}
N_ANALOGUES = 3


def resolve(client: SECClient, ticker: str | None, cik: int | None) -> tuple[int, str]:
    """CIK and name: a CIK is named from its filing history, a ticker is looked up in the SEC's ticker file."""
    if cik:
        try:
            return cik, name_of(client, cik) or f"CIK {cik}"
        except RuntimeError:  # offline and the filing history was never downloaded
            return cik, f"CIK {cik}"
    body = client.get(TICKERS_URL)
    for r in json.loads(body).values() if body else []:
        if r["ticker"].upper() == ticker.upper():
            return int(r["cik_str"]), r["title"]
    raise SystemExit(f"ticker {ticker} not in the SEC ticker file")


def boom_start(panel: pd.DataFrame, layer: str | None) -> int | None:
    """The AI boom start the panel uses for this layer (estimated in the build)."""
    if layer is None:
        return None
    g = panel[panel.group == LAYER_GROUP[layer]]
    return int((g.fiscal_year - g.years_since_boom_start).iloc[0])


def firm_features(client: SECClient, cik: int, name: str, layer: str | None,
                  as_filed: bool = False) -> tuple[pd.DataFrame, list]:
    """AI-era firm-years with the panel's raw fields and features, in $ millions."""
    firms, cfg = build.load_universe(ROOT / "firms.yaml")
    tags = yaml.safe_load((ROOT / "config" / "tags.yaml").read_text())
    era = cfg["eras"]["ai"]
    firm = {"firm": name, "ciks": [cik], "era": "ai", "group": LAYER_GROUP.get(layer, "unknown"),
            "layer": layer or "unknown"}
    prov, dropped, checks = [], [], []
    vals = build.ai_values(client, firm, (era["history_from"], era["years"][1]), tags["xbrl"], prov, dropped,
                           checks, as_filed, cip_from=era["years"][0])
    if not vals:
        raise SystemExit(f"{name}: no annual XBRL facts for FY{era['history_from']}-{era['years'][1]}")
    df = pd.DataFrame([{"firm": name, "cik": cik, "group": firm["group"], "layer": firm["layer"], "era": "ai",
                        "fiscal_year": y, **{k: v.get(k) for k in build.RAW_FIELDS}} for y, v in vals.items()])
    df = build.clean(df, {}, checks, prov)
    df = add_features(df)
    df = df[df.fiscal_year >= era["years"][0]].copy()
    for c in build.RAW_FIELDS + ["ebit"]:
        df[c] = df[c] / 1e6
    return df.sort_values("fiscal_year").reset_index(drop=True), checks


def place(df: pd.DataFrame, past: pd.DataFrame, start: int | None) -> pd.DataFrame:
    """Per firm-year: the score, its percentile and the bust rate among past builders at the same stage."""
    out = []
    for _, r in df.iterrows():
        stage = None if start is None else int(r.fiscal_year - start)
        peers = past if stage is None else past[past.years_since_boom_start == stage]
        if stage is not None and len(peers) < 10:  # too few at this exact stage: widen to +/- 1 year
            peers = past[(past.years_since_boom_start - stage).abs() <= 1]
        s = r.capex_to_dna
        ref = peers.capex_to_dna.dropna()
        above = peers[peers.capex_to_dna >= s] if pd.notna(s) else peers.iloc[0:0]
        out.append({"fiscal_year": int(r.fiscal_year), "stage": stage, "capex_to_dna": s,
                    "percentile_among_past": (ref < s).mean() if pd.notna(s) and len(ref) else np.nan,
                    "past_peers": len(ref),
                    "past_at_or_above": len(above),
                    "bust_rate_at_or_above": above.bust_label.mean() if len(above) else np.nan})
    return pd.DataFrame(out)


def analogues(row: pd.Series, past: pd.DataFrame, prep: Prep, start: int | None, k: int = N_ANALOGUES) -> pd.DataFrame:
    """The k past builder firm-years closest on the standardized build features, same stage +/- 1."""
    pool = past
    if start is not None:
        pool = past[(past.years_since_boom_start - (row.fiscal_year - start)).abs() <= 1]
    d = np.linalg.norm(prep.transform(pool) - prep.transform(row.to_frame().T), axis=1)
    near = pool.assign(distance=d).nsmallest(k, "distance")
    return near[["firm", "group", "fiscal_year", "years_since_boom_start", "capex_to_dna", "bust_label", "distance"]]


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    who = ap.add_mutually_exclusive_group(required=True)
    who.add_argument("--ticker")
    who.add_argument("--cik", type=int)
    ap.add_argument("--layer", choices=sorted(LAYER_GROUP), help="AI layer; sets the boom stage")
    ap.add_argument("--offline", action="store_true", help="use only data/raw (no network)")
    ap.add_argument("--out", type=Path, help="write the firm-years and scores to this CSV")
    a = ap.parse_args(argv)

    client = SECClient(offline=a.offline)
    cik, name = resolve(client, a.ticker, a.cik)
    panel = pd.read_csv(ROOT / "data" / "panel.csv")
    past = panel[(panel.era == "past") & panel.bust_label.notna() & ~panel.group.str.startswith("control")].copy()
    past["bust_label"] = past.bust_label.astype(int)
    start = boom_start(panel, a.layer)
    df, checks = firm_features(client, cik, name, a.layer)
    placed = place(df, past, start)
    prep = Prep(BUILD).fit(past)

    pd.set_option("display.width", 160)
    print(f"{name} (CIK {cik}), layer {a.layer or 'not given'}"
          + (f", AI boom start {start}" if start else ", stage not used"))
    print("\nBuild features")
    print(df[["fiscal_year"] + BUILD].to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    print("\nScore: capex / D&A (selected system B0; higher means more build-out than the assets wear out)")
    print(placed.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    last = df.iloc[-1]
    print(f"\nClosest past builders to FY{int(last.fiscal_year)} (standardized build features)")
    print(analogues(last, past, prep, start).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    for c in (c for c in checks if c["fiscal_year"] >= df.fiscal_year.min()):
        print(f"note: FY{c['fiscal_year']}: {c['issue']}")
    b0 = pd.read_csv(ROOT / "data" / "experiments.csv").set_index("model").loc["B0"]
    print(f"\nRead with reports/experiments.md: the baseline's held-out AUC is {b0.pooled_auc:.2f} pooled and "
          f"{float(b0.auc_telecom_fiber):.2f} within telecom. It ranks; it does not give a probability of bankruptcy.")
    print(f"network requests {client.network_requests}, cache hits {client.cache_hits}", file=sys.stderr)
    if a.out:
        df.merge(placed, on=["fiscal_year", "capex_to_dna"]).to_csv(a.out, index=False, float_format="%.6g")


if __name__ == "__main__":
    main()
