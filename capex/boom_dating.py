"""Estimate each group's boom years from its own capex data.

    Runs inside `python -m capex.build`, which uses the result for years_since_boom_start.
    python -m capex.boom_dating     # re-estimate alone from data/history.csv

Rule (no hand-set threshold): a boom is capex running ahead of the depreciation of the
existing asset base, so the series is the group's aggregate capex / D&A (sum over firms
reporting both, at least three firms a year). The model is a square wave on
log(capex / D&A): a normal level, a higher boom level from the start year up to the end
year, then the normal level again. The end may fall after the data ends (a boom still
running). Start and end are the pair that fits best by least squares; the only constraint
is that each segment holds at least two years. This is the "epidemic" change-point model
(Levin and Kline 1985); unlike a single break fitted up to the peak, one spike year cannot
decide it.

Uncertainty: the set of start years whose best fit is close to the overall best (profile
likelihood, chi-square 1 df at 90%), and a permutation p-value for "there is a boom at
all". Robustness: the same fit on the median firm's ratio, which no single large firm
drives.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from capex.sec_client import ROOT

MIN_SEG = 2
MIN_FIRMS = 3
CHI2_90 = 2.706
N_PERM = 2000


def fit_boom(y: np.ndarray) -> tuple[int, int, float, list[int]]:
    """Best (start, end) indices of the high segment y[start:end], its SSE and the 90% set of starts.

    end == len(y) means the boom runs to the end of the data. Returns start -1 if no
    segment sits above the rest.
    """
    n = len(y)
    best: dict[int, tuple[float, int]] = {}  # start -> (sse, end)
    for s in range(MIN_SEG, n - MIN_SEG + 1):
        for e in range(s + MIN_SEG, n + 1):
            if 0 < n - e < MIN_SEG:
                continue  # a closing normal segment, if any, needs two years too
            inside, outside = y[s:e], np.concatenate([y[:s], y[e:]])
            if inside.mean() <= outside.mean():
                continue  # a boom is a higher level
            sse = ((inside - inside.mean()) ** 2).sum() + ((outside - outside.mean()) ** 2).sum()
            if s not in best or sse < best[s][0]:
                best[s] = (sse, e)
    if not best:
        return -1, -1, np.nan, []
    s_best = min(best, key=lambda k: best[k][0])
    sse_min = max(best[s_best][0], 1e-12)
    conf = [s for s, (sse, _) in best.items() if n * np.log(max(sse, 1e-12) / sse_min) <= CHI2_90]
    return s_best, best[s_best][1], best[s_best][0], sorted(conf)


def perm_pvalue(y: np.ndarray, rng: np.random.Generator) -> float:
    """Share of shuffled series whose best boom fits at least as well (relative to no boom)."""
    def gain(v):
        s, _, sse, _ = fit_boom(v)
        return 0.0 if s < 0 else 1 - sse / max(((v - v.mean()) ** 2).sum(), 1e-12)
    g0 = gain(y)
    hits = sum(gain(rng.permutation(y)) >= g0 for _ in range(N_PERM))
    return (hits + 1) / (N_PERM + 1)


def group_series(h: pd.DataFrame) -> pd.DataFrame:
    h = h[(h.capex > 0) & (h.dna > 0)]
    agg = h.groupby("fiscal_year").agg(capex=("capex", "sum"), dna=("dna", "sum"), firms=("firm", "nunique"))
    agg["agg_ratio"] = agg.capex / agg.dna
    agg["median_ratio"] = h.assign(r=h.capex / h.dna).groupby("fiscal_year")["r"].median()
    return agg[agg.firms >= MIN_FIRMS]


def date_group(s: pd.Series, rng) -> dict:
    s = s.dropna()
    years = list(s.index)
    if len(s) < 2 * MIN_SEG:
        return {"note": f"too few years ({len(s)})"}
    y = np.log(s.values)
    st, en, _, conf = fit_boom(y)
    if st < 0:
        return {"note": "no higher segment"}
    out_idx = list(range(st)) + list(range(en, len(y)))
    return {"start": years[st], "end": years[en - 1] if en < len(y) else None,
            "set90": f"{years[conf[0]]}-{years[conf[-1]]}",
            "normal": float(np.exp(y[out_idx].mean())), "boom": float(np.exp(y[st:en].mean())),
            "p_value": perm_pvalue(y, rng), "years_used": f"{years[0]}-{years[-1]}"}


def estimate(hist: pd.DataFrame, seed: int = 0) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Boom estimates per era and group, and the yearly group series behind them."""
    rng = np.random.default_rng(seed)
    rows, series = [], []
    for (era, group), h in hist.groupby(["era", "group"]):
        g = group_series(h)
        if g.empty:
            continue
        series.append(g.assign(era=era, group=group).reset_index())
        a, m = date_group(g.agg_ratio, rng), date_group(g.median_ratio, rng)
        rows.append({"era": era, "group": group, "years_used": a.get("years_used"),
                     "start": a.get("start"), "end": a.get("end") or ("ongoing" if a.get("start") else None),
                     "start_set90": a.get("set90"), "p_value": a.get("p_value"),
                     "normal_ratio": a.get("normal"), "boom_ratio": a.get("boom"),
                     "start_median_firm": m.get("start"),
                     "end_median_firm": m.get("end") or ("ongoing" if m.get("start") else None),
                     "start_set90_median_firm": m.get("set90"), "p_median_firm": m.get("p_value"),
                     "note": a.get("note", "") or m.get("note", "")})
    return pd.DataFrame(rows), pd.concat(series)


def choose_starts(res: pd.DataFrame, groups: dict[str, str], windows: dict[str, int], p_max: float) -> pd.DataFrame:
    """Start year per group for years_since_boom_start.

    A group keeps its own estimate when the boom is significant (p < p_max) and still
    running when the panel window opens. Every other group (controls, and groups whose
    only boom ended earlier) gets its era's reference year: the median of the qualifying
    starts in that era, so it is lined up with the booms it is compared against.
    """
    r = res.set_index("group")
    own = {}
    for g, era in groups.items():
        if g not in r.index or pd.isna(r.loc[g, "start"]):
            continue
        end = r.loc[g, "end"]
        running = end == "ongoing" or int(end) >= windows[era]
        if r.loc[g, "p_value"] < p_max and running:
            own[g] = int(r.loc[g, "start"])
    ref = {era: int(np.median([own[g] for g in own if groups[g] == era])) for era in set(groups.values())
           if any(groups[g] == era for g in own)}
    rows = []
    for g, era in sorted(groups.items(), key=lambda x: (x[1], x[0])):
        if g in own:
            rows.append({"era": era, "group": g, "boom_start": own[g], "rule": "own estimate"})
        else:
            rows.append({"era": era, "group": g, "boom_start": ref[era],
                         "rule": f"era reference (median of own estimates in {era})"})
    return pd.DataFrame(rows)


def write(res: pd.DataFrame, ser: pd.DataFrame, starts: pd.DataFrame | None = None) -> None:
    res.to_csv(ROOT / "data" / "boom_starts.csv", index=False, float_format="%.4g")
    ser.to_csv(ROOT / "data" / "boom_series.csv", index=False, float_format="%.4g")
    lines = ["# Boom dates estimated from the data\n", __doc__.split("\n\n", 1)[1].strip() + "\n",
             "## Estimates\n", res.to_markdown(index=False, floatfmt=".3g") + "\n"]
    if starts is not None:
        lines += ["## Start year used for years_since_boom_start\n", choose_starts.__doc__.split("\n\n", 1)[1]
                  .replace("\n    ", " ").strip() + "\n", starts.to_markdown(index=False) + "\n"]
    lines.append("## Group aggregate capex / D&A by year\n")
    piv = ser.pivot_table(index="fiscal_year", columns=["era", "group"], values="agg_ratio")
    piv.columns = [g for _, g in piv.columns]
    lines.append(piv.round(2).to_markdown() + "\n")
    lines.append("## Firms per group-year\n")
    pf = ser.pivot_table(index="fiscal_year", columns=["era", "group"], values="firms")
    pf.columns = [g for _, g in pf.columns]
    lines.append(pf.to_markdown() + "\n")
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "boom_dating.md").write_text("\n".join(lines))


def main() -> None:
    res, ser = estimate(pd.read_csv(ROOT / "data" / "history.csv"))
    write(res, ser)
    print(res.to_string(index=False))


if __name__ == "__main__":
    main()
