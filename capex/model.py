"""Bust models: leave-one-boom-out experiments and the final model.

Implements docs/experiment_plan.md. Run after the build:
    python -m capex.model          # writes data/experiments.csv, data/oof_predictions.csv,
                                   # data/ai_scores.csv and reports/experiments.md
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parent.parent
BOOMS = ["telecom_fiber", "merchant_power", "semi_fab"]
BUILD = ["capex_to_revenue", "capex_to_dna", "capex_growth_minus_revenue_growth", "asset_turnover",
         "implied_asset_life", "funding_gap", "debt_growth", "roic"]
CREDIT = ["wc_to_ta", "re_to_ta", "ebit_to_ta", "equity_to_liabilities"]
STAGE = ["years_since_boom_start"]
C_GRID = [0.01, 0.1, 1.0, 10.0]
LAYERS_1_3 = ["ai_energy", "ai_chips", "ai_datacenter"]
N_BOOT = 2000
SEED = 0


@dataclass
class Spec:
    id: str
    kind: str  # "baseline", "logit" or "trees"
    features: list[str]
    note: str = ""


SPECS = [
    Spec("B0", "baseline", ["capex_to_dna"], "capex / D&A, higher is riskier, no fitting"),
    Spec("M1", "logit", BUILD, "logistic, build features"),
    Spec("M2", "logit", BUILD + CREDIT, "logistic, build + credit"),
    Spec("M3", "logit", BUILD + CREDIT + STAGE, "logistic, build + credit + stage"),
    Spec("M4", "trees", BUILD + CREDIT + STAGE, "gradient-boosted trees, build + credit + stage"),
    Spec("M5", "logit", [f for f in BUILD + CREDIT + STAGE if f != "implied_asset_life"],
         "M3 without implied asset life"),
]


@dataclass
class Prep:
    """Clip at the training 1st/99th percentiles, impute the training median with a missing
    flag, standardize. Fitted on training rows only."""
    features: list[str]
    lo: pd.Series = field(init=False)
    hi: pd.Series = field(init=False)
    med: pd.Series = field(init=False)
    mean: pd.Series = field(init=False)
    sd: pd.Series = field(init=False)
    flags: list[str] = field(init=False)

    def fit(self, df: pd.DataFrame) -> "Prep":
        x = df[self.features].astype(float)
        self.lo, self.hi = x.quantile(0.01), x.quantile(0.99)
        x = x.clip(self.lo, self.hi, axis=1)
        self.med = x.median()
        self.flags = [f for f in self.features if df[f].isna().any()]
        z = self._raw(df)
        self.mean, self.sd = z.mean(), z.std(ddof=0).replace(0, 1.0)
        return self

    def _raw(self, df: pd.DataFrame) -> pd.DataFrame:
        x = df[self.features].astype(float).clip(self.lo, self.hi, axis=1)
        out = x.fillna(self.med)
        for f in self.flags:
            out[f"{f}_missing"] = df[f].isna().astype(float)
        return out

    def transform(self, df: pd.DataFrame) -> np.ndarray:
        return ((self._raw(df) - self.mean) / self.sd).to_numpy()


def load(path: Path = ROOT / "data" / "panel.csv") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Labeled past-era firm-years, and the AI-era firm-years to score."""
    p = pd.read_csv(path)
    past = p[(p.era == "past") & p.bust_label.notna()].copy()
    past["bust_label"] = past.bust_label.astype(int)
    return past.reset_index(drop=True), p[p.era == "ai"].reset_index(drop=True)


def _model(kind: str, c: float | None):
    if kind == "logit":
        return LogisticRegression(C=c, class_weight="balanced", max_iter=5000)
    return HistGradientBoostingClassifier(max_depth=2, learning_rate=0.05, max_iter=100, min_samples_leaf=20,
                                          early_stopping=False, random_state=SEED)


def fit_score(train: pd.DataFrame, test: pd.DataFrame, spec: Spec, c: float | None = None) -> np.ndarray:
    if spec.kind == "baseline":
        f = spec.features[0]
        return test[f].fillna(train[f].median()).to_numpy()
    prep = Prep(spec.features).fit(train)
    m = _model(spec.kind, c).fit(prep.transform(train), train.bust_label)
    return m.predict_proba(prep.transform(test))[:, 1]


def _pooled_auc(df: pd.DataFrame, spec: Spec, booms: list[str], c: float | None) -> float:
    ys, ss = [], []
    for b in booms:
        train = df[(df.group != b)]
        test = df[df.group == b]
        if test.bust_label.nunique() < 1 or train.bust_label.nunique() < 2:
            continue
        ys.append(test.bust_label.to_numpy())
        ss.append(fit_score(train, test, spec, c))
    y, s = np.concatenate(ys), np.concatenate(ss)
    return roc_auc_score(y, s) if len(set(y)) == 2 else np.nan


def choose_c(train: pd.DataFrame, spec: Spec) -> float | None:
    """C by leave-one-boom-out over the booms in train only (ties: smaller C)."""
    if spec.kind != "logit":
        return None
    booms = [b for b in BOOMS if b in set(train.group)]
    best, best_auc = C_GRID[0], -1.0
    for c in C_GRID:
        a = _pooled_auc(train, spec, booms, c)
        if a > best_auc + 1e-12:
            best, best_auc = c, a
    return best


def lobo(df: pd.DataFrame, spec: Spec) -> pd.DataFrame:
    """Held-out scores for every builder firm-year, one boom held out at a time."""
    out = []
    for b in BOOMS:
        train, test = df[df.group != b], df[df.group == b]
        c = choose_c(train, spec)
        out.append(test[["firm", "group", "fiscal_year", "years_since_boom_start", "bust_label"]]
                   .assign(model=spec.id, score=fit_score(train, test, spec, c), c=c))
    return pd.concat(out, ignore_index=True)


def firm_bootstrap(oof: pd.DataFrame, models: list[str], n: int = N_BOOT, seed: int = SEED) -> pd.DataFrame:
    """Pooled AUC over n resamples of held-out firms (with replacement), per model."""
    rng = np.random.default_rng(seed)
    firms = oof.firm.unique()
    wide = oof.pivot_table(index=["firm", "fiscal_year"], columns="model", values="score").join(
        oof.drop_duplicates(["firm", "fiscal_year"]).set_index(["firm", "fiscal_year"]).bust_label)
    by_firm = {f: wide.loc[f] for f in firms}
    rows = []
    for _ in range(n):
        d = pd.concat([by_firm[f] for f in rng.choice(firms, len(firms))])
        if d.bust_label.nunique() < 2:
            continue
        rows.append({m: roc_auc_score(d.bust_label, d[m]) for m in models})
    return pd.DataFrame(rows)


def experiments(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    oof = pd.concat([lobo(df, s) for s in SPECS], ignore_index=True)
    ids = [s.id for s in SPECS]
    boot = firm_bootstrap(oof, ids)
    rows = []
    for s in SPECS:
        o = oof[oof.model == s.id]
        r = {"model": s.id, "description": s.note, "pooled_auc": roc_auc_score(o.bust_label, o.score),
             "auc_ci90": f"{boot[s.id].quantile(0.05):.3f}-{boot[s.id].quantile(0.95):.3f}"}
        d = boot[s.id] - boot["B0"]
        r["minus_baseline"] = r["pooled_auc"] - roc_auc_score(oof[oof.model == "B0"].bust_label,
                                                               oof[oof.model == "B0"].score)
        r["minus_baseline_ci90"] = f"{d.quantile(0.05):+.3f} to {d.quantile(0.95):+.3f}"
        for b in BOOMS:
            ob = o[o.group == b]
            pos_firms = ob[ob.bust_label == 1].firm.nunique()
            if pos_firms >= 3:
                r[f"auc_{b}"] = roc_auc_score(ob.bust_label, ob.score)
            else:  # rank of the positive firm-years among the boom's firm-years (1 = top)
                pct = ob.score.rank(pct=True)[ob.bust_label == 1]
                r[f"auc_{b}"] = f"pos. percentile {pct.min():.2f}-{pct.max():.2f}"
        r["c_by_fold"] = ", ".join(f"{b.split('_')[0]}:{o[o.group == b].c.iloc[0]}" for b in BOOMS) \
            if s.kind == "logit" else ""
        rows.append(r)
    return pd.DataFrame(rows), oof


def final_scores(df: pd.DataFrame, ai: pd.DataFrame, spec: Spec) -> tuple[pd.DataFrame, float | None]:
    """Refit on every labeled past firm-year (C by leave-one-boom-out over all three booms)
    and score the AI era."""
    c = choose_c(df, spec)
    return ai.assign(score=fit_score(df, ai, spec, c), model=spec.id), c


def negative_control(scores: pd.DataFrame) -> dict:
    apps = scores[scores.group == "ai_applications"].score.median()
    l13 = scores[scores.group.isin(LAYERS_1_3)].score.median()
    return {"median_ai_applications": apps, "median_ai_layers_1_3": l13, "holds": bool(apps < l13)}


def accepted(row: pd.Series, nc: dict) -> bool:
    return row.pooled_auc >= 0.70 and row.minus_baseline >= 0.05 and nc["holds"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.parse_args()
    df, ai = load()
    table, oof = experiments(df)
    ncs, finals = {}, []
    for s in SPECS:
        sc, c = final_scores(df, ai, s)
        ncs[s.id] = negative_control(sc)
        finals.append(sc.assign(c=c))
    table["neg_control_apps_median"] = [ncs[i]["median_ai_applications"] for i in table.model]
    table["neg_control_l13_median"] = [ncs[i]["median_ai_layers_1_3"] for i in table.model]
    table["neg_control_holds"] = [ncs[i]["holds"] for i in table.model]
    table["accepted"] = [s.kind != "baseline" and accepted(r, ncs[r.model]) for s, (_, r) in
                         zip(SPECS, table.iterrows())]
    ok = table[table.accepted]
    selected = ok.sort_values("pooled_auc", ascending=False).model.iloc[0] if len(ok) else "B0"
    table["selected"] = table.model == selected
    table.to_csv(ROOT / "data" / "experiments.csv", index=False, float_format="%.4f")
    oof.to_csv(ROOT / "data" / "oof_predictions.csv", index=False, float_format="%.6g")
    allsc = pd.concat(finals)
    keep = ["firm", "cik", "group", "layer", "fiscal_year", "years_since_boom_start", "model", "c", "score"]
    allsc[keep].to_csv(ROOT / "data" / "ai_scores.csv", index=False, float_format="%.6g")
    write_report(table, oof, selected)
    print(table[["model", "pooled_auc", "auc_ci90", "minus_baseline", "minus_baseline_ci90",
                 "neg_control_holds", "accepted", "selected"]].to_string(index=False))


def write_report(table: pd.DataFrame, oof: pd.DataFrame, selected: str) -> None:
    t = table.copy()
    for c in ("pooled_auc", "minus_baseline", "neg_control_apps_median", "neg_control_l13_median"):
        t[c] = t[c].map(lambda v: f"{v:.3f}")
    for b in BOOMS:
        t[f"auc_{b}"] = t[f"auc_{b}"].map(lambda v: f"{v:.3f}" if isinstance(v, float) else v)
    n = oof[oof.model == "B0"]
    lines = ["# Experiments", "",
             "Built by `python -m capex.model` from `data/panel.csv`, following `docs/experiment_plan.md`.", "",
             f"Held out: {len(n)} builder firm-years in three booms, {int(n.bust_label.sum())} positive. "
             "Controls are in every training fold and never held out.", "",
             f"Selected system: **{selected}**.", "",
             "## Experiment table", "", t.to_markdown(index=False), "",
             "`auc_<boom>` is the AUC within the held-out boom where it has 3 or more positive firms; "
             "otherwise the percentile range of its positive firm-years among that boom's held-out scores. "
             "Intervals: 90%, firm bootstrap, 2,000 draws. The negative control compares the final model's "
             "median AI-era score for AI applications with that for AI layers 1-3."]
    (ROOT / "reports" / "experiments.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
