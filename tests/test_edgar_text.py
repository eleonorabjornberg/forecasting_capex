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


def test_transition_period_table_is_not_read():
    # ICG switched from a September to a December year end: the header repeats 1996
    from capex.edgar_text import parse_section
    block = ["Consolidated Statements of Cash Flows",
             "                       1996      1995      1996      1997      1998",
             "Operating activities:",
             "  Net loss            (100)      (10)      (20)     (300)     (400)",
             "  Depreciation and amortization   30,030     4,833     9,691    56,501   101,545"]
    vals, _ = parse_section(block, "cf", 1998, 3)
    assert not any("dna" in v for v in vals.values())


def test_note_reference_is_part_of_the_label():
    assert _row("Long-term debt (Note 6)             2,022        2,217") == ("Long-term debt (Note 6)", [2022, 2217])


def test_rows_need_a_header_of_years_and_no_stub_column():
    from capex.edgar_text import parse_section
    quarterly = ["Statement of Operations Data:",
                 "Revenue    136,397   121,252   124,071   118,276   112,171"]
    assert parse_section(quarterly, "is", 2002, 3)[0] == {}
    stub = ["Consolidated Statements of Operations",
            "                2000       2001       2002",
            "Revenue      598,283    499,996    333,167    86,937"]
    assert not any("revenue" in v for v in parse_section(stub, "is", 2002, 3)[0].values())
    dated = ["Consolidated Statement of Income",
             "Year ended December 31     1997      1996      1995",
             "Total Operating Revenues  2,369,491 2,327,649 2,315,211"]
    assert parse_section(dated, "is", 1997, 3)[0][1997]["revenue"].value == 2_369_491


def test_predecessor_and_successor_stubs_add_up_to_the_year():
    from capex.edgar_text import parse_section
    block = ["Consolidated Statements of Operations",
             "                                       Predecessor Company      Reorganized Company",
             "                          2000       2001       2002            2002",
             "Revenue                598,283    499,996    333,167          86,937"]
    vals, _ = parse_section(block, "is", 2002, 3)
    assert vals[2002]["revenue"].value == 333_167 + 86_937
    assert vals[2000]["revenue"].value == 598_283


def test_loss_slash_income_labels():
    # NRG 2002: "Operating (Loss)/ Income" and "(Loss)/ Income ... Before Income Taxes"
    from capex.edgar_text import parse_section
    block = ["Consolidated Statements of Operations",
             "                                          2002        2001       2000",
             "Operating (Loss)/ Income            (2,588,016)    617,956    483,664",
             "(Loss)/ Income From Continuing Operations Before Income Taxes  (3,073,043)  246,264  237,832",
             "Net (Loss)/ Income                  (3,464,282)    265,204    182,935"]
    vals, _ = parse_section(block, "is", 2002, 3)
    assert vals[2002]["operating_income"].value == -2_588_016
    assert vals[2002]["pretax_income"].value == -3_073_043


def test_capex_label_purchases_related_to_property():
    # NVIDIA FY2013-2021 tagged capex with its own XBRL tag; the 10-K text has this label
    from capex.edgar_text import parse_section
    block = ["Consolidated Statements of Cash Flows",
             "                                          2021        2020       2019",
             "Cash flows from investing activities:",
             "Purchases related to property and equipment and intangible assets  (1,128)  (489)  (600)"]
    vals, _ = parse_section(block, "cf", 2020, 3)  # NVIDIA's "fiscal 2021" ends Jan 2021: our 2020
    assert vals[2020]["capex"].value == 1_128 and vals[2018]["capex"].value == 600


def test_annual_report_filed_under_another_exhibit_number():
    # Qwest's FY1999 10-K filed its annual report (with the statements) as EX-1
    from capex.edgar_text import _annual_report_doc
    assert _annual_report_doc("EX-1", "<TYPE>EX-1\n<DESCRIPTION>FINANCIAL STATEMENT'S IN THE COMPANY'S 1999 A/R\n")
    assert _annual_report_doc("EX-13", "")
    assert not _annual_report_doc("EX-23.1", "<TYPE>EX-23.1\n<DESCRIPTION>CONSENT OF ARTHUR ANDERSEN LLP\n")


def test_caption_date_that_repeats_a_column_year_is_not_a_column():
    # Intel FY2001: "Three years ended December 29, 2001 (In millions) 2001 2000 1999"
    from capex.edgar_text import parse_section
    block = ["Consolidated statements of cash flows",
             "Three years ended December 29, 2001  (In millions)       2001      2000      1999",
             "Cash flows provided by (used for) operating activities:",
             "Net income                                    1,291    10,535     7,314",
             "Cash flows provided by (used for) investing activities:",
             "Additions to property, plant and equipment  (7,309)   (6,674)   (3,403)"]
    vals, _ = parse_section(block, "cf", 2001, 3)
    assert vals[2001]["capex"].value == 7_309 and vals[1999]["capex"].value == 3_403
    # a caption date that is itself the first column keeps its year
    block[1] = "Year ended December 31, 2001       2000      1999"
    vals, _ = parse_section(block, "cf", 2001, 3)
    assert vals[2001]["capex"].value == 7_309


def test_amortization_and_impairment_row_is_found():
    # Alphabet: "Depreciation and impairment of property and equipment" plus a separate
    # "Amortization and impairment of intangible assets" row; the two are added up
    from capex.edgar_text import parse_section
    block = ["Consolidated Statements of Cash Flows",
             "                                                         2015     2014     2013",
             "Operating activities",
             "Depreciation and impairment of property and equipment   4,132    3,523    2,781",
             "Amortization and impairment of intangible assets          931    1,456    1,158"]
    vals, _ = parse_section(block, "cf", 2015, 3)
    assert vals[2013]["dna"].value == 2_781 and vals[2013]["_amort"].value == 1_158


def test_ex27_with_two_columns_and_credit_signs():
    # Dynegy FY1997: this year and last side by side, credits entered as negatives
    ex = """<DOCUMENT>
<TYPE>EX-27.1
<TEXT>
<MULTIPLIER> 1,000
<PERIOD-TYPE>                   YEAR                   YEAR
<PERIOD-END>                               DEC-31-1997             DEC-31-1996
<TOTAL-ASSETS>                               4,516,903               4,186,810
<CURRENT-LIABILITIES>                      (1,753,094)             (1,548,987)
<PREFERRED>                                   (75,418)                       0
<COMMON>                                       (1,518)                 (1,498)
<OTHER-SE>                                   (942,189)             (1,039,817)
<TOTAL-LIABILITY-AND-EQUITY>               (4,516,903)             (4,186,810)
<TOTAL-REVENUES>                          (13,378,380)             (7,260,202)
<INCOME-PRETAX>                              (149,895)                 169,645
</TEXT>
</DOCUMENT>"""
    r = parse_ex27(ex)
    assert r[1997]["total_assets"].value == 4_516_903_000 and r[1996]["total_assets"].value == 4_186_810_000
    assert r[1997]["revenue"].value == 13_378_380_000
    assert r[1997]["current_liabilities"].value == 1_753_094_000
    assert r[1997]["equity"].value == (75_418 + 1_518 + 942_189) * 1000
    assert "pretax_income" not in r[1997]  # income lines have no reliable sign there
    assert r[1997]["revenue"].source == "ex27-multi"


def test_caption_listing_both_balance_sheet_dates():
    from capex.edgar_text import _caption_years
    assert _caption_years("September  30, 2000 and 1999          2000        1999")[0] == [2000, 1999]
    assert _caption_years("December 29, 2001 and December 30, 2000       2001      2000")[0] == [2001, 2000]
    # a transition table's repeated year is a column, not a caption
    assert _caption_years("        1996        1995        1996        1997") is None


def test_convertible_notes_row_adds_to_long_term_debt():
    from capex.edgar_text import parse_section
    block = ["CONSOLIDATED BALANCE SHEETS",
             "                                         2000        1999",
             "Total current assets                  877,142     334,515",
             "Long-term debt                          3,587       1,703",
             "Convertible subordinated debt         720,000           -",
             "Total liabilities                     795,664     100,000"]
    vals, _ = parse_section(block, "bs", 2000, 2)
    assert vals[2000]["lt_debt"].value == 3_587 and vals[2000]["_convert"].value == 720_000


def test_balance_sheet_without_total_labels_is_found():
    # NGC (Dynegy) 1997: no "Total assets" label anywhere; the CURRENT LIABILITIES heading proves it
    from capex.edgar_text import find_sections
    text = "\n".join(["CONSOLIDATED BALANCE SHEETS", "(in thousands)",
                      "                         1997        1996",
                      "Cash                    23,047      50,209",
                      "                     4,516,903   4,186,810",
                      "CURRENT LIABILITIES",
                      "Accounts payable     1,404,736   1,305,726",
                      "LONG-TERM DEBT       1,002,054     988,597"])
    assert len(find_sections(text, "bs")) == 1
    assert find_sections(text.replace("BALANCE SHEETS", "STATEMENTS OF CASH FLOWS"), "cf") == []


def test_property_note_gives_gross_ppe():
    # Hershey FY2001: the balance sheet shows net PP&E only; the note has gross / accumulated / net
    from capex.edgar_text import ppe_notes
    body = "\n".join(["Land                                        $54,432      $53,725",
                      "Machinery and equipment                   2,312,662    2,208,701",
                      "Property, plant and equipment, gross      2,900,756    2,764,845",
                      "Accumulated depreciation                 (1,365,855)  (1,179,457)",
                      "Property, plant and equipment, net       $1,534,901   $1,585,388",
                      "Total                                     2,235,760    1,407,647",
                      "Less accumulated depreciation               (519,747)    (338,475)",
                      "Net capitalized costs                     1,716,013    1,000,000"])  # does not tie: ignored
    notes = ppe_notes(body)
    assert len(notes) == 1 and notes[0][0] == [2_900_756, 2_764_845] and notes[0][2][0] == 1_534_901


def test_equity_left_as_unlabeled_subtotal_under_its_heading():
    # Coca-Cola FY2001: no "Total share-owners' equity" row, only the subtotal above the grand total
    from capex.edgar_text import parse_section
    block = ["CONSOLIDATED BALANCE SHEETS", "(In millions)",
             "December 31,                       2001        2000",
             "TOTAL CURRENT ASSETS              7,171       6,620",
             "                                 22,417      20,834",
             "TOTAL CURRENT LIABILITIES         8,429       9,321",
             "LONG-TERM DEBT                    1,219         835",
             "SHARE-OWNERS' EQUITY",
             "Reinvested earnings              23,443      21,265",
             "                                 25,048      22,609",
             "Less treasury stock, at cost     13,682      13,293",
             "                                 11,366       9,316",
             "                               $ 22,417    $ 20,834"]
    vals, _ = parse_section(block, "bs", 2001, 2)
    assert vals[2001]["total_assets"].value == 22_417 and vals[2001]["equity"].value == 11_366
    # both totals may carry labels (FY2002)
    block[4] = "TOTAL ASSETS                     22,417      20,834"
    block[-1] = "TOTAL LIABILITIES AND SHARE-OWNERS' EQUITY   $ 22,417    $ 20,834"
    assert parse_section(block, "bs", 2001, 2)[0][2000]["equity"].value == 9_316


def test_bare_total_and_bare_equity_labels():
    from capex.edgar_text import parse_section
    aes = ["CONSOLIDATED BALANCE SHEETS", "(Amounts in Millions)",
           "                  2001        2000",
           "Total current assets   4,653     5,784",
           "Total                $36,736   $33,038",
           "Total current liabilities 5,041  5,039",
           "Non-recourse debt     14,673    12,696",
           "Recourse debt          4,913     3,458",
           "Total stockholders' equity 5,539 5,542",
           "Total                $36,736   $33,038"]
    v = parse_section(aes, "bs", 2001, 2)[0][2001]
    assert v["total_assets"].value == 36_736 and v["_nonrecourse"].value == 14_673 and v["_recourse"].value == 4_913
    rri = ["CONSOLIDATED BALANCE SHEETS", "(Thousands of Dollars)",
           "                                   2001          2000",
           "TOTAL ASSETS ................ $13,214,392   $12,253,556",
           "STOCKHOLDERS' EQUITY:",
           "Stockholders' equity ........   2,332,450     6,103,882"]
    assert parse_section(rri, "bs", 2001, 2)[0][2001]["equity"].value == 2_332_450


def test_wrapped_pretax_labels():
    from capex.edgar_text import parse_section
    head = ["CONSOLIDATED STATEMENTS OF INCOME", "(In millions)",
            "Year Ended December 31,         2001        2000        1999",
            "NET OPERATING REVENUES       $ 20,092    $ 19,889    $ 19,284"]
    for wrapped in (["INCOME BEFORE INCOME TAXES AND", " CUMULATIVE EFFECT OF ACCOUNTING CHANGE   5,670   3,399   3,819"],
                    ["Income from Continuing Operations", "  Before Income Taxes          5,670       3,399       3,819"],
                    ["INCOME BEFORE INCOME TAXES, CUMULATIVE EFFECT OF ACCOUNTING",
                     "   CHANGE AND EXTRAORDINARY ITEM ....   5,670   3,399   3,819"]):
        v = parse_section(head + wrapped + ["NET INCOME   $ 3,969   $ 2,177   $ 2,431"], "is", 2001, 3)[0][2001]
        assert v["revenue"].value == 20_092 and v["pretax_income"].value == 5_670 and v["net_income"].value == 3_969


def test_net_income_before_an_accounting_change_is_not_net_income():
    from capex.edgar_text import parse_section
    block = ["CONSOLIDATED STATEMENT OF EARNINGS", "(Millions)",
             "                                              1993      1992      1991",
             "NET EARNINGS BEFORE PRIOR YEARS' EFFECT OF ACCOUNTING CHANGE   269   1,872   1,773",
             "NET EARNINGS (LOSS)                            (656)    1,872     1,773"]
    assert parse_section(block, "is", 1993, 3)[0][1993]["net_income"].value == -656


def test_prose_naming_years_is_not_a_header():
    # AMD FY2001: "2001 and 2000; 340,502,883 shares issued and outstanding in 2001" used to
    # read as a header with a repeated year and stop the balance sheet
    from capex.edgar_text import parse_section
    block = ["CONSOLIDATED BALANCE SHEETS", "(Thousands)                       2001          2000",
             "Total current assets       2,353,109     2,657,689",
             "Common stock, par value $0.01; 750,000,000 shares authorized in",
             "2001 and 2000; 340,502,883 shares issued and outstanding in 2001",
             "and 314,137,160 in 2000                          3,405         3,141",
             "Total stockholders' equity  3,555,055     3,171,667"]
    assert parse_section(block, "bs", 2001, 2)[0][2001]["equity"].value == 3_555_055


def test_unconsolidated_parent_statements_are_skipped():
    from capex.edgar_text import find_sections
    text = "\n".join(["STATEMENTS OF UNCONSOLIDATED BALANCE SHEETS", "    2001   2000",
                      "Total assets   4,080   3,233", "Total liabilities  100  90"])
    assert find_sections(text, "bs") == []
