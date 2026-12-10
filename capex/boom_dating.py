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
all" from 20,000 shuffles. Each series draws its shuffles from a seed fixed by its own name,
and fits equal up to rounding count as ties, so the p-values are the same on every machine
and one group's data cannot move another group's result. Robustness: the same fit on the median firm's ratio, which no single large firm
drives.
"""
from __future__ import annotations

import zlib

import numpy as np
import pandas as pd

from capex.sec_client import ROOT

MIN_SEG = 2
MIN_FIRMS = 3
CHI2_90 = 2.706
N_PERM = 20000
TIE = 1e-9  # gains closer than this are equal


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


def _pairs(n: int) -> tuple[np.ndarray, np.ndarray]:
    """Every (start, end) that fit_boom considers, as index arrays."""
    ss, ee = [], []
    for s in range(MIN_SEG, n - MIN_SEG + 1):
        for e in range(s + MIN_SEG, n + 1):
            if not 0 < n - e < MIN_SEG:
                ss.append(s)
                ee.append(e)
    return np.array(ss), np.array(ee)


def gains(Y: np.ndarray) -> np.ndarray:
    """Share of variance the best boom explains, for each row of Y (one series per row); the
    same fit as fit_boom, computed from cumulative sums so that many series run at once."""
    Y = np.atleast_2d(Y)
    m, n = Y.shape
    s, e = _pairs(n)
    c1 = np.concatenate([np.zeros((m, 1)), np.cumsum(Y, axis=1)], axis=1)
    c2 = np.concatenate([np.zeros((m, 1)), np.cumsum(Y ** 2, axis=1)], axis=1)
    n_in = (e - s).astype(float)
    n_out = n - n_in
    sum_in = c1[:, e] - c1[:, s]
    sum_out = c1[:, [n]] - sum_in
    mean_in, mean_out = sum_in / n_in, sum_out / n_out
    sse = c2[:, [n]] - sum_in * mean_in - sum_out * mean_out
    sse = np.where(mean_in > mean_out, sse, np.inf)  # a boom is a higher level
    sst = np.maximum(c2[:, n] - c1[:, n] ** 2 / n, 1e-12)
    best = sse.min(axis=1)
    return np.where(np.isfinite(best), 1 - best / sst, 0.0)


def perm_pvalue(y: np.ndarray, rng: np.random.Generator) -> float:
    """Share of shuffled series whose best boom fits at least as well (relative to no boom).

    A shuffle that fits as well as the data, up to rounding (TIE), counts as a hit, so the
    p-value does not depend on how a machine sums floating-point numbers."""
    g0 = gains(y)[0]
    shuffled = rng.permuted(np.tile(y, (N_PERM, 1)), axis=1)
    hits = int((gains(shuffled) >= g0 - TIE).sum())
    return (hits + 1) / (N_PERM + 1)


def seed_for(*key) -> int:
    """A seed fixed by the series' name, so one series' draws do not depend on any other's."""
    return zlib.crc32("/".join(map(str, key)).encode())


def p_floor(n: int, start: int, end: int) -> float:
    """Smallest permutation p-value a boom at y[start:end] in n years can reach: that of a
    clean step of the same shape. A boom over the last four of six years cannot get below
    about 0.07."""
    y = np.zeros(n)
    y[start:end] = 1.0
    y += np.arange(n) * 1e-6  # break ties
    return perm_pvalue(y, np.random.default_rng(seed_for("floor", n, start, end)))


def group_series(h: pd.DataFrame) -> pd.DataFrame:
    h = h[(h.capex > 0) & (h.dna > 0)]
    agg = h.groupby("fiscal_year").agg(capex=("capex", "sum"), dna=("dna", "sum"), firms=("firm", "nunique"))
    agg["agg_ratio"] = agg.capex / agg.dna
    agg["median_ratio"] = h.assign(r=h.capex / h.dna).groupby("fiscal_year")["r"].median()
    return agg[agg.firms >= MIN_FIRMS]


def date_group(s: pd.Series, key: tuple) -> dict:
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
            "p_value": perm_pvalue(y, np.random.default_rng(seed_for(*key))), "p_floor": p_floor(len(y), st, en),
            "years_used": f"{years[0]}-{years[-1]}"}


def estimate(hist: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Boom estimates per era and group, and the yearly group series behind them. Each series
    draws its permutations from its own seed (seed_for), so the result for one group does
    not change when another group's data does."""
    rows, series = [], []
    for (era, group), h in hist.groupby(["era", "group"]):
        g = group_series(h)
        if g.empty:
            continue
        series.append(g.assign(era=era, group=group).reset_index())
        a, m = date_group(g.agg_ratio, (era, group, "aggregate")), date_group(g.median_ratio, (era, group, "median_firm"))
        rows.append({"era": era, "group": group, "years_used": a.get("years_used"),
                     "start": a.get("start"), "end": a.get("end") or ("ongoing" if a.get("start") else None),
                     "start_set90": a.get("set90"), "p_value": a.get("p_value"),
                     "p_floor": a.get("p_floor"), "normal_ratio": a.get("normal"), "boom_ratio": a.get("boom"),
                     "start_median_firm": m.get("start"),
                     "end_median_firm": m.get("end") or ("ongoing" if m.get("start") else None),
                     "start_set90_median_firm": m.get("set90"), "p_median_firm": m.get("p_value"),
                     "p_floor_median_firm": m.get("p_floor"),
                     "note": a.get("note", "") or m.get("note", "")})
    return pd.DataFrame(rows), pd.concat(series)


SERIES = {"aggregate": ("start", "end", "p_value", "p_floor"),
          "median_firm": ("start_median_firm", "end_median_firm", "p_median_firm", "p_floor_median_firm")}


def choose_starts(res: pd.DataFrame, groups: dict[str, str], windows: dict[str, int], p_max: float,
                  series: str = "median_firm") -> pd.DataFrame:
    """Start year per group for years_since_boom_start.

    The estimate on the median firm's capex / D&A is used (decision 2026-12-05): unlike the
    group aggregate, a few large firms cannot move it, and it gave the same AI-era starts
    whichever year the data window opened. A group keeps its own estimate when the boom is
    significant and still running when the panel window opens. Significant means p < p_max,
    or, when the series is too short for a boom of the fitted shape to reach p_max even as a
    clean step (AI energy: last four of six years, smallest possible p about 0.07), p no
    higher than that clean step's (decision 2026-12-05). Every other
    group (controls, and groups whose only boom ended earlier) gets its era's reference
    year: the median of the qualifying starts in that era, so it is lined up with the
    booms it is compared against.
    """
    c_start, c_end, c_p, c_floor = SERIES[series]
    r = res.set_index("group")
    own = {}
    for g, era in groups.items():
        if g not in r.index or pd.isna(r.loc[g, c_start]):
            continue
        end = r.loc[g, c_end]
        running = end == "ongoing" or int(end) >= windows[era]
        p, floor = r.loc[g, c_p], r.loc[g, c_floor] if c_floor in r.columns else 0.0
        significant = p < p_max or (floor >= p_max and p <= floor)
        if significant and running:
            own[g] = int(r.loc[g, c_start])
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
        # Join on any whitespace: Python 3.13+ strips docstring indentation at compile time.
        paragraph = " ".join(choose_starts.__doc__.split("\n\n", 1)[1].split())
        lines += ["## Start year used for years_since_boom_start\n", paragraph + "\n", starts.to_markdown(index=False) + "\n"]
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
