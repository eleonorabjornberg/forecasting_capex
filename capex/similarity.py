"""H1, H2 and the negative control (docs/experiment_plan.md).

H1: within each Huang layer, can a classifier tell AI-era firm-years from past builders at the
same boom stage? AUC near 0.5 means they look alike. H2: on which feature do they differ most?
    python -m capex.similarity     # writes data/h1_h2.csv and reports/h1_h2.md
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from capex.model import BUILD, ROOT, Prep

PAIRS = [("energy", "ai_energy", ["merchant_power"]),
         ("chips", "ai_chips", ["semi_fab"]),
         ("infrastructure", "ai_datacenter", ["telecom_fiber"]),
         ("applications (negative control)", "ai_applications", ["telecom_fiber", "merchant_power", "semi_fab"])]
C = 1.0  # fixed, no tuning (set before the first run, 2026-12-06)
N_PERM = 200
SEED = 0


def matched(panel: pd.DataFrame, ai_group: str, past_groups: list[str]) -> pd.DataFrame:
    """AI firm-years and past builder firm-years at the boom stages both occupy."""
    ai = panel[(panel.era == "ai") & (panel.group == ai_group)]
    past = panel[(panel.era == "past") & panel.group.isin(past_groups)]
    stages = set(ai.years_since_boom_start) & set(past.years_since_boom_start)
    d = pd.concat([ai, past])
    d = d[d.years_since_boom_start.isin(stages)].copy()
    d["is_ai"] = (d.era == "ai").astype(int)
    return d.reset_index(drop=True)


def lofo_auc(d: pd.DataFrame, features: list[str], label: np.ndarray | None = None) -> float:
    """Leave-one-firm-out AUC of a logistic regression telling the eras apart."""
    y = d.is_ai.to_numpy() if label is None else label
    s = np.zeros(len(d))
    for f in d.firm.unique():
        te = (d.firm == f).to_numpy()
        tr = ~te
        if len(set(y[tr])) < 2:
            return np.nan
        p = Prep(features).fit(d[tr])
        m = LogisticRegression(C=C, max_iter=5000).fit(p.transform(d[tr]), y[tr])
        s[te] = m.predict_proba(p.transform(d[te]))[:, 1]
    return roc_auc_score(y, s)


def perm_p(d: pd.DataFrame, features: list[str], observed: float, rng) -> float:
    """Share of era relabelings (by firm, counts kept) with an AUC at least as high."""
    firms = d.drop_duplicates("firm")[["firm", "is_ai"]]
    hits = 0
    for _ in range(N_PERM):
        relabel = dict(zip(firms.firm, rng.permutation(firms.is_ai.to_numpy())))
        a = lofo_auc(d, features, d.firm.map(relabel).to_numpy())
        hits += a >= observed
    return (hits + 1) / (N_PERM + 1)


def smd(d: pd.DataFrame, f: str) -> float:
    x = d[f].astype(float).clip(d[f].quantile(0.01), d[f].quantile(0.99))
    a, b = x[d.is_ai == 1].dropna(), x[d.is_ai == 0].dropna()
    sd = np.sqrt((a.var() + b.var()) / 2)
    return float((a.mean() - b.mean()) / sd) if sd > 0 else np.nan


def run(panel: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    rows = []
    for layer, ai_group, past_groups in PAIRS:
        d = matched(panel, ai_group, past_groups)
        auc = lofo_auc(d, BUILD)
        r = {"layer": layer, "ai_group": ai_group, "past": "+".join(past_groups),
             "stages": f"{int(d.years_since_boom_start.min())} to {int(d.years_since_boom_start.max())}",
             "ai_firm_years": int(d.is_ai.sum()), "past_firm_years": int((1 - d.is_ai).sum()),
             "ai_firms": d[d.is_ai == 1].firm.nunique(), "past_firms": d[d.is_ai == 0].firm.nunique(),
             "era_auc": auc, "perm_p": perm_p(d, BUILD, auc, rng)}
        for f in BUILD:
            r[f"smd_{f}"] = smd(d, f)
            r[f"auc_without_{f}"] = lofo_auc(d, [g for g in BUILD if g != f])
        r["largest_smd"] = max(BUILD, key=lambda f: abs(r[f"smd_{f}"]) if pd.notna(r[f"smd_{f}"]) else -1)
        r["drop_closest_to_half"] = min(BUILD, key=lambda f: abs(r[f"auc_without_{f}"] - 0.5))
        ai_c2d = d[d.is_ai == 1].capex_to_dna.median()
        past_c2d = d[d.is_ai == 0].capex_to_dna.median()
        r["median_capex_to_dna_ai"], r["median_capex_to_dna_past"] = ai_c2d, past_c2d
        r["median_asset_life_ai"] = d[d.is_ai == 1].implied_asset_life.median()
        r["median_asset_life_past"] = d[d.is_ai == 0].implied_asset_life.median()
        rows.append(r)
    return pd.DataFrame(rows)


def write_report(t: pd.DataFrame) -> None:
    head = t[["layer", "past", "stages", "ai_firms", "ai_firm_years", "past_firms", "past_firm_years", "era_auc",
              "perm_p", "largest_smd", "drop_closest_to_half"]].copy()
    smds = t[["layer"] + [f"smd_{f}" for f in BUILD]].rename(columns=lambda c: c.replace("smd_", ""))
    drops = t[["layer", "era_auc"] + [f"auc_without_{f}" for f in BUILD]].rename(
        columns=lambda c: c.replace("auc_without_", "w/o "))
    meds = t[["layer", "median_capex_to_dna_ai", "median_capex_to_dna_past", "median_asset_life_ai",
              "median_asset_life_past"]]
    lines = ["# H1, H2 and the negative control", "",
             "Built by `python -m capex.similarity` from `data/panel.csv`, following `docs/experiment_plan.md`. "
             "Each AI layer is compared with its matched past boom at the boom stages both occupy. "
             f"Era classifier: logistic regression on the build features, C = {C}, leave-one-firm-out; "
             f"p-value from {N_PERM} relabelings of the eras by firm.", "",
             "## Era classifier (H1)", "", head.to_markdown(index=False, floatfmt=".3f"), "",
             "An era AUC near 0.5 means the AI firm-years look like the past builders at the same stage (H1). "
             "AI applications should be easy to tell apart (negative control).", "",
             "## Standardized mean differences, AI minus past (H2)", "", smds.to_markdown(index=False, floatfmt=".2f"),
             "", "## Era AUC with each feature dropped (H2)", "", drops.to_markdown(index=False, floatfmt=".3f"), "",
             "## Medians", "", meds.to_markdown(index=False, floatfmt=".2f"), "",
             "## Limits", "",
             "- The era and the data source change together: past firm-years come from 10-Ks as filed (EX-27 "
             "where it exists), AI firm-years from XBRL, which can carry later restatements. Part of any era "
             "difference can be the source.",
             "- The AI side is small (3 to 9 firms per layer), and the p-value cannot go below "
             f"1/{N_PERM + 1} = {1 / (N_PERM + 1):.3f}.",
             "- Only the AI firms' first five fiscal years are in the panel, so the comparison stops at the "
             "stages they have reached."]
    (ROOT / "reports" / "h1_h2.md").write_text("\n".join(lines) + "\n")


def main() -> None:
    t = run(pd.read_csv(ROOT / "data" / "panel.csv"))
    t.to_csv(ROOT / "data" / "h1_h2.csv", index=False, float_format="%.4f")
    write_report(t)
    print(t[["layer", "stages", "ai_firms", "past_firms", "era_auc", "perm_p", "largest_smd",
             "drop_closest_to_half"]].to_string(index=False))


if __name__ == "__main__":
    main()
