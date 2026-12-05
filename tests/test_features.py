import numpy as np
import pandas as pd

from capex.features import add_features

BASE = dict(firm="A", era="past", revenue=100.0, capex=50.0, dna=10.0, ocf=30.0, ppe_gross=200.0,
            total_assets=400.0, current_assets=80.0, current_liabilities=60.0, lt_debt=100.0, debt_incl_oplease=100.0, debt_ex_oplease=100.0,
            total_liabilities=250.0, equity=150.0, retained_earnings=40.0, operating_income=20.0,
            pretax_income=12.0, interest_expense=8.0)


def frame(*rows):
    return pd.DataFrame([{**BASE, **r} for r in rows])


def test_ratios():
    d = add_features(frame({"fiscal_year": 1999})).iloc[0]
    assert d.capex_to_revenue == 0.5
    assert d.capex_to_dna == 5
    assert d.asset_turnover == 0.25
    assert d.implied_asset_life == 20
    assert d.funding_gap == (50 - 30) / 50
    assert np.isclose(d.roic, (12 + 8) * 0.79 / 250)  # EBIT = pretax + interest
    assert d.wc_to_ta == 20 / 400
    assert d.re_to_ta == 0.1
    assert d.ebit == 20 and d.ebit_source == "pretax+interest"
    assert d.equity_to_liabilities == 150 / 250


def test_growth_needs_consecutive_years():
    d = add_features(frame({"fiscal_year": 1998, "capex": 25.0, "revenue": 80.0, "lt_debt": 50.0, "debt_incl_oplease": 50.0, "debt_ex_oplease": 50.0},
                           {"fiscal_year": 1999}, {"fiscal_year": 2001}))
    d = d.set_index("fiscal_year")
    assert np.isclose(d.loc[1999, "capex_growth_minus_revenue_growth"], 1.0 - 0.25)
    assert d.loc[1999, "debt_growth"] == 1.0
    assert np.isnan(d.loc[2001, "debt_growth"])  # 2000 is missing


def test_bad_denominators_give_nan_not_inf():
    d = add_features(frame({"fiscal_year": 1999, "revenue": 0.0, "dna": -1.0, "capex": 0.0})).iloc[0]
    assert np.isnan(d.capex_to_revenue) and np.isnan(d.implied_asset_life) and np.isnan(d.funding_gap)


def test_roic_uses_the_same_ebit_as_altman():
    d = add_features(frame({"fiscal_year": 1999, "pretax_income": 30.0, "interest_expense": 10.0})).iloc[0]
    assert d.ebit == 40 and np.isclose(d.roic, 40 * 0.79 / 250)
    d = add_features(frame({"fiscal_year": 1999, "pretax_income": None})).iloc[0]
    assert d.ebit_source == "operating_income" and np.isclose(d.roic, 20 * 0.79 / 250)


def test_main_debt_measure_excludes_operating_leases():
    d = add_features(frame({"fiscal_year": 1999, "debt_incl_oplease": 150.0})).iloc[0]
    assert np.isclose(d.roic, 20 * 0.79 / 250) and np.isclose(d.roic_incl_oplease, 20 * 0.79 / 300)
