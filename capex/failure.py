"""Failure analysis: where the selected score goes wrong, and how much the results depend on choices
the data cannot settle.

    python -m capex.failure        # reads data/ and data/raw/ only; makes no network requests

Writes reports/failure_analysis.md and data/failure_*.csv.
"""
from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

from capex import build, similarity
from capex.model import BOOMS, BUILD, CREDIT, load
from capex.score import firm_features, place
from capex.sec_client import SECClient

ROOT = Path(__file__).resolve().parent.parent
LAYER = {"ai_energy": "energy", "ai_chips": "chips", "ai_datacenter": "infrastructure",
         "ai_applications": "applications"}


def error_slice(oof: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Every bust firm under the baseline, ranked within its own boom; the highest-ranked survivors;
    pooled AUC by boom stage."""
    b = oof[oof.model == "B0"].copy()
    b["pct_in_boom"] = b.groupby("group").score.rank(pct=True)
    busts = (b[b.bust_label == 1].groupby(["group", "firm"])
             .agg(firm_years=("fiscal_year", "size"), first_year=("fiscal_year", "min"),
                  best_pct=("pct_in_boom", "max"), median_pct=("pct_in_boom", "median"))
             .reset_index().sort_values("best_pct"))
    busts["missed"] = busts.best_pct < 0.5
    survivors = (b[b.bust_label == 0].sort_values("pct_in_boom", ascending=False, kind="stable")
                 .groupby("group").head(3)[["group", "firm", "fiscal_year", "years_since_boom_start", "score",
                                            "pct_in_boom"]])
    b["stage_bin"] = pd.cut(b.years_since_boom_start, [-99, 0, 3, 99], labels=["0 or before", "1 to 3", "4 on"])
    by_stage = b.groupby("stage_bin", observed=True).apply(
        lambda g: pd.Series({"firm_years": len(g), "positives": int(g.bust_label.sum()),
                             "auc": roc_auc_score(g.bust_label, g.score) if g.bust_label.nunique() == 2
                             else np.nan}), include_groups=False).reset_index()
    return busts, survivors, by_stage


def feature_signs(past: pd.DataFrame) -> pd.DataFrame:
    """Univariate AUC of each feature within each boom (above 0.5: higher means more busts)."""
    rows = []
    for f in BUILD + CREDIT:
        r = {"feature": f}
        for g in BOOMS:
            d = past[(past.group == g) & past[f].notna()]
            ok = d.bust_label.sum() >= 3 and d.firm[d.bust_label == 1].nunique() >= 3
            r[g] = roc_auc_score(d.bust_label, d[f]) if ok else np.nan
        rows.append(r)
    t = pd.DataFrame(rows)
    both = t[["telecom_fiber", "merchant_power"]].dropna()
    t["flips"] = ((t.telecom_fiber - 0.5) * (t.merchant_power - 0.5) < 0) & t.index.isin(both.index)
    return t


def era_break(panel: pd.DataFrame, client: SECClient) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """AI-era values as first filed (the panel's rule) against the latest filing, firm by firm."""
    firms, _ = build.load_universe(ROOT / "firms.yaml")
    ai = panel[panel.era == "ai"]
    rows = []
    for f in [f for f in firms if f["era"] == "ai"]:
        df, _ = firm_features(client, f["ciks"][-1], f["firm"], LAYER.get(f["group"]), as_filed=False)
        rows.append(df.assign(firm=f["firm"]))
    latest = pd.concat(rows)
    m = ai.merge(latest, on=["firm", "fiscal_year"], suffixes=("", "_latest"))
    out = []
    for c in ["revenue", "capex", "dna", "ppe_gross", "total_assets"] + BUILD:
        a, b = m[c], m[f"{c}_latest"]
        ok = a.notna() & b.notna()
        rel = ((b - a).abs() / a.abs().where(a.abs() > 0))[ok]
        out.append({"field": c, "firm_years": int(ok.sum()), "differ_over_1pct": int((rel > 0.01).sum()),
                    "median_abs_change_if_differs": rel[rel > 0.01].median(),
                    "only_one_rule_has_value": int((a.notna() ^ b.notna()).sum())})
    fields = pd.DataFrame(out)
    moved = m[(m.capex_to_dna - m.capex_to_dna_latest).abs() > 0.01 * m.capex_to_dna.abs()][
        ["firm", "fiscal_year", "capex", "capex_latest", "dna", "dna_latest", "capex_to_dna", "capex_to_dna_latest"]]
    # H1 era AUC (no permutations) with the AI side from the latest filing
    alt = panel.copy()
    key = ["firm", "fiscal_year"]
    sub = alt.merge(latest[key + BUILD], on=key, how="left", suffixes=("", "_latest"))
    is_ai = (sub.era == "ai").to_numpy()
    for c in BUILD:
        alt.loc[is_ai, c] = sub.loc[is_ai, f"{c}_latest"].astype(float).to_numpy()
    h1 = []
    for layer, ai_group, past_groups in similarity.PAIRS:
        h1.append({"layer": layer,
                   "era_auc_as_filed": similarity.lofo_auc(similarity.matched(panel, ai_group, past_groups), BUILD),
                   "era_auc_latest": similarity.lofo_auc(similarity.matched(alt, ai_group, past_groups), BUILD)})
    return fields, moved, pd.DataFrame(h1)


def dna_definition(prov: pd.DataFrame, panel: pd.DataFrame) -> pd.DataFrame:
    """AI-era firms whose D&A source changes inside the window, or jumps more than 2x in a year."""
    d = prov[(prov.era == "ai") & (prov.field == "dna")].copy()
    d["tag"] = d.detail.str.split(" (", regex=False).str[0]
    tags = d.groupby("firm").tag.agg(lambda s: " / ".join(dict.fromkeys(s)))
    p = panel[panel.era == "ai"].sort_values(["firm", "fiscal_year"])
    jump = (p.dna / p.groupby("firm").dna.shift()).groupby(p.firm).max()
    t = pd.DataFrame({"dna_sources": tags, "largest_yearly_ratio": jump}).dropna(subset=["dna_sources"])
    return t[(t.dna_sources.str.contains(" / ", regex=False)) | (t.largest_yearly_ratio > 2)].reset_index(
        names="firm")


def stage_sensitivity(panel: pd.DataFrame, past: pd.DataFrame) -> pd.DataFrame:
    """The scorer's percentile for every AI layer firm-year with the boom start moved one year."""
    ai = panel[(panel.era == "ai") & panel.group.isin(LAYER)]
    builders = past[~past.group.str.startswith("control")]
    rows = []
    for g, d in ai.groupby("group"):
        start = int((d.fiscal_year - d.years_since_boom_start).iloc[0])
        base = place(d, builders, start).percentile_among_past.to_numpy()
        for shift in (-1, 1):
            alt = place(d, builders, start + shift).percentile_among_past.to_numpy()
            ok = ~np.isnan(base) & ~np.isnan(alt)
            rows.append({"group": g, "start": start, "shift": shift, "firm_years": int(ok.sum()),
                         "spearman": spearmanr(base[ok], alt[ok]).statistic,
                         "mean_abs_change": np.abs(base[ok] - alt[ok]).mean(),
                         "max_abs_change": np.abs(base[ok] - alt[ok]).max()})
    return pd.DataFrame(rows)


def _md(df: pd.DataFrame, fmt: str = ".3f") -> str:
    return df.to_markdown(index=False, floatfmt=fmt)


def main() -> None:
    logging.disable(logging.INFO)
    panel = pd.read_csv(ROOT / "data" / "panel.csv")
    prov = pd.read_csv(ROOT / "data" / "provenance.csv")
    oof = pd.read_csv(ROOT / "data" / "oof_predictions.csv")
    past, _ = load()
    client = SECClient(offline=True)

    busts, survivors, by_stage = error_slice(oof)
    signs = feature_signs(past)
    fields, moved, h1 = era_break(panel, client)
    dna = dna_definition(prov, panel)
    stage = stage_sensitivity(panel, past)
    for name, t in [("busts", busts), ("feature_signs", signs), ("era_break", fields), ("era_break_h1", h1),
                    ("dna_definition", dna), ("stage_sensitivity", stage)]:
        t.to_csv(ROOT / "data" / f"failure_{name}.csv", index=False, float_format="%.4f")

    lines = [
        "# Failure analysis", "",
        "Built by `python -m capex.failure` from `data/` and the cached filings in `data/raw/` (no network). "
        "The selected system is the baseline, capex / D&A (`reports/experiments.md`).", "",
        "## 1. Which busts the baseline misses", "",
        "Each bust firm's held-out firm-years, ranked within their own boom (1.0 is the highest score in the "
        "boom). A firm counts as missed when none of its positive firm-years reaches the top half.", "",
        _md(busts, ".2f"), "",
        f"{int(busts.missed.sum())} of {len(busts)} bust firms are missed.", "",
        "Survivors the baseline ranks highest, by boom:", "", _md(survivors, ".2f"), "",
        "Pooled AUC by boom stage:", "", _md(by_stage), "",
        "## 2. Features that change sign between booms", "",
        "AUC of each feature alone within each boom (above 0.5: higher values go with more busts). "
        "Semiconductor fabs have one bust firm and are left out.", "",
        _md(signs), "",
        "## 3. Era break: XBRL as first filed against the latest filing", "",
        "Both eras in the panel use each 10-K as filed: a year's value is the first 10-K's that reports it "
        "(decision 2026-12-07, card r18-ai-asfiled). Here every AI firm is rebuilt from the same cached facts "
        "with the latest filing's value instead, which includes restatements and reclassifications. "
        "`_latest` columns are that rebuild.", "",
        _md(fields), "",
        "Firm-years whose capex / D&A moves by more than 1%:", "",
        _md(moved, ".2f") if len(moved) else "None.", "",
        "H1 era AUC (no permutation test) as filed and with the AI side from the latest filing:", "", _md(h1), "",
        "## 4. What D&A measures", "",
        "AI-era firms whose D&A source changes inside the window, or whose D&A more than doubles in a year:",
        "", _md(dna, ".2f") if len(dna) else "None.", "",
        "## 5. Boom start moved by one year", "",
        "The scorer places a firm among past builders at the same stage. With each AI layer's boom start one "
        "year earlier (-1) or later (+1):", "", _md(stage), "",
    ]
    (ROOT / "reports" / "failure_analysis.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"network requests {client.network_requests}")


if __name__ == "__main__":
    main()
