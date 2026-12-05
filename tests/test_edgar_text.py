"""EX-27 and statement parsing, checked against WorldCom's FY1999 10-K.

Fixture: https://www.sec.gov/Archives/edgar/data/723527/0000931763-00-000735.txt
Expected values were read by hand from the filing ($ millions).
"""
from pathlib import Path

import pytest

from capex.edgar_text import _num, _row, fiscal_year, parse_ex27, parse_filing

FIX = Path(__file__).parent / "fixtures" / "worldcom_10k_fy1999.txt"
M = 1e6


@pytest.fixture(scope="module")
def wcom():
    return parse_filing(FIX.read_text(encoding="latin-1"))


def test_fiscal_year_of_filing(wcom):
    assert wcom["fy"] == 1999


def test_ex27_values_with_multiplier(wcom):
    e = wcom["ex27"][1999]
    assert e["_multiplier"].value == 1e6
    assert e["revenue"].value == 37_120 * M
    assert e["ppe_gross"].value == 33_728 * M
    assert e["total_assets"].value == 91_072 * M
    assert e["lt_debt"].value == 13_128 * M


def test_restated_ex27_schedules_keyed_by_their_own_year(wcom):
    # EX-27.2 and 27.3 are restated FY1998 and FY1997 schedules, not FY1999
    assert wcom["ex27"][1998]["revenue"].value == 18_169 * M
    assert wcom["ex27"][1998]["ppe_gross"].value == 26_843 * M
    assert 1997 in wcom["ex27"]


def test_cash_flow_statement(wcom):
    t = wcom["text"]
    assert t[1999]["capex"].value == 8_716 * M
    assert t[1999]["dna"].value == 4_354 * M
    assert t[1999]["ocf"].value == 11_005 * M
    # three-year columns map to the right years
    assert t[1998]["capex"].value == 5_486 * M
    assert t[1997]["capex"].value == 3_153 * M


def test_dna_comes_from_cash_flow_not_income_statement(wcom):
    assert wcom["text"][1999]["dna"].detail.startswith("cf:")


def test_balance_sheet_text(wcom):
    t = wcom["text"]
    assert t[1999]["retained_earnings"].value == -928 * M
    assert t[1998]["retained_earnings"].value == -4_869 * M
    assert t[1999]["ppe_gross"].value == 33_728 * M  # agrees with EX-27
    assert t[1999]["total_assets"].value == 91_072 * M


def test_income_statement_text(wcom):
    t = wcom["text"][1999]
    assert t["operating_income"].value == 7_888 * M
    assert t["pretax_income"].value == 7_164 * M
    assert t["interest_expense"].value == 966 * M


def test_number_parsing():
    assert _num("(8,716)") == -8716
    assert _num("$ 4,013") == 4013
    assert _num("-") == 0
    assert _row("  Capital expenditures   (8,716)   (5,486)   (3,153)") == (
        "Capital expenditures", [-8716, -5486, -3153])


def test_fiscal_year_rule():
    assert fiscal_year(2000, 6) == 2000   # Microsoft, June year-end
    assert fiscal_year(2000, 5) == 1999   # Oracle, May year-end
    assert fiscal_year(2000, 1) == 1999   # retailer, January year-end


def test_quarterly_ex27_ignored():
    doc = """<DOCUMENT>\n<TYPE>EX-27\n<TEXT>\n<MULTIPLIER> 1,000\n<PERIOD-TYPE> 3-MOS\n<PERIOD-END> MAR-31-2000\n<TOTAL-REVENUES> 5\n</TEXT>\n</DOCUMENT>"""
    assert parse_ex27(doc) == {}


def test_operating_lease_schedule(wcom):
    # WorldCom note 9: operating total column, capital leases (last column) excluded
    lease = wcom["lease"]
    assert lease["validated"]
    assert lease["p"][0] == 2_193 * M and lease["later"] == 3_889 * M
    assert lease["sum"] == 12_850 * M


def test_lease_pv_spreads_thereafter():
    from capex.edgar_text import lease_pv
    assert lease_pv([100] * 5, 0, 0.0) == 500
    assert abs(lease_pv([100] * 5, 250, 0.0) - 750) < 1e-9
    assert lease_pv([100] * 5, 0, 0.10) < 500
