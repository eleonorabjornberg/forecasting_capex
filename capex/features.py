"""Ratio features for the panel.

Ratios with a zero or negative denominator are left missing (NaN), never infinite.
Growth rates need the previous fiscal year of the same firm and era.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

TAX_RATE = 0.21  # flat US statutory rate since 2018, applied to both eras (see README)


def _div(a: pd.Series, b: pd.Series) -> pd.Series:
    out = a / b.where(b > 0)
    return out.replace([np.inf, -np.inf], np.nan)


def _growth(df: pd.DataFrame, col: str) -> pd.Series:
    g = df.groupby(["firm", "era"], sort=False)
    prev = g[col].shift(1)
    prev_year = g["fiscal_year"].shift(1)
    prev = prev.where(prev_year == df["fiscal_year"] - 1)
    return _div(df[col], prev) - 1


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["firm", "era", "fiscal_year"]).copy()
    df["capex_to_revenue"] = _div(df["capex"], df["revenue"])
    df["capex_to_dna"] = _div(df["capex"], df["dna"])
    df["capex_growth_minus_revenue_growth"] = _growth(df, "capex") - _growth(df, "revenue")
    df["asset_turnover"] = _div(df["revenue"], df["total_assets"])
    df["implied_asset_life"] = _div(df["ppe_gross"], df["dna"])
    df["funding_gap"] = _div(df["capex"] - df["ocf"], df["capex"])
    # one EBIT for ROIC and the Altman input (decision 2026-12-05, card r2-ebit):
    # pretax income + interest expense; operating income when either piece is missing
    ebit = df["pretax_income"] + df["interest_expense"]
    df["ebit_source"] = np.where(ebit.notna(), "pretax+interest",
                                 np.where(df["operating_income"].notna(), "operating_income", ""))
    df["ebit"] = ebit.fillna(df["operating_income"])
    # two debt measures (card r2-debt): the model uses debt ex operating leases, which has
    # the same accounting and coverage in both eras; the _incl_oplease columns are the check
    for suffix, debt in (("", "debt_ex_oplease"), ("_incl_oplease", "debt_incl_oplease")):
        df["debt_growth" + suffix] = _growth(df, debt)
        roic = _div(df["ebit"] * (1 - TAX_RATE), df[debt] + df["equity"])
        df["roic" + suffix] = roic.where(df["ebit"].notna() & df[debt].notna() & df["equity"].notna())
    df["wc_to_ta"] = _div(df["current_assets"] - df["current_liabilities"], df["total_assets"])
    df["re_to_ta"] = _div(df["retained_earnings"], df["total_assets"])
    df["ebit_to_ta"] = _div(df["ebit"], df["total_assets"])
    df["equity_to_liabilities"] = _div(df["equity"], df["total_liabilities"])
    return df
