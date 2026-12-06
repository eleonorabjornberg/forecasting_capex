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


def test_pretax_label_variants_and_interest_and_debt_expense():
    from capex.edgar_text import parse_section
    head = ["CONSOLIDATED STATEMENTS OF OPERATIONS", "(In millions)",
            "                                    2002      2001      2000",
            "Total revenues                     3,116     3,659     3,505"]
    for label in ("Loss from Continuing Operations Before Income Tax",  # Level 3
                  "LOSS FROM CONTINUING OPERATIONS BEFORE BENEFIT (PROVISION) FOR INCOME TAXES"):  # Global Crossing
        v = parse_section(head + [f"{label} ....   (398)   (22,325)   (1,409)"], "is", 2002, 3)[0][2002]
        assert v["pretax_income"].value == -398
    v = parse_section(head + ["Interest and debt expense ....   1,155   1,040   776"], "is", 2002, 3)[0][2002]
    assert v["interest_expense"].value == 1_155  # El Paso


def _statement_text(rows):
    return "\n".join(["<DOCUMENT>", "<TYPE>10-K", "<TEXT>", "CONFORMED PERIOD OF REPORT: 20011231",
                      "CONSOLIDATED STATEMENTS OF OPERATIONS", "(In thousands)",
                      "                                    2001          2000          1999"] + rows
                     + ["</TEXT>", "</DOCUMENT>"])


def test_loss_with_no_tax_row_is_pretax():
    # XO: no income tax row at all, so the loss before extraordinary items is pretax income
    from capex.edgar_text import parse_filing
    rows = ["Total revenue                 1,259,000       747,000       274,000",
            "Interest expense, net          (465,401)     (304,817)     (230,000)",
            "Net loss before extraordinary item   (2,431,135)   (1,101,299)   (558,692)",
            "Net loss                      (2,431,135)   (1,101,299)   (558,692)"]
    r = parse_filing(_statement_text(rows))
    assert r["text"][2001]["pretax_income"].value == -2_431_135_000
    # with a tax row the rule does not apply
    r = parse_filing(_statement_text(rows[:2] + ["Income tax benefit    10,000   5,000   1,000"] + rows[2:]))
    assert "pretax_income" not in r["text"][2001]


def test_revenue_as_unlabeled_total_under_its_heading():
    # Qwest FY1997: parts, a subtotal, another part, then the total; El Paso has one level
    from capex.edgar_text import parse_section
    block = ["CONSOLIDATED STATEMENTS OF OPERATIONS", "(In thousands)",
             "                                        1997      1996      1995",
             "Revenue:",
             "  Carrier services.............. $ 55,644  $ 57,573  $  67,789",
             "  Commercial services...........   59,649    34,265     20,412",
             "                                  115,293    91,838     88,201",
             "  Network construction services.  581,410   139,158     36,901",
             "                                  696,703   230,996    125,102",
             "Operating expenses:",
             "  Telecommunications services...   91,166    80,368     81,215",
             "                                  673,222   243,010    161,158",
             "Net earnings (loss)..............  14,523    (6,967)   (25,131)"]
    v = parse_section(block, "is", 1997, 3)[0]
    assert v[1997]["revenue"].value == 696_703 and v[1995]["revenue"].value == 125_102
    # a total that is not the sum of the rows above it is not revenue
    block[8] = "                                  700,000   230,996    125,102"
    assert parse_section(block, "is", 1997, 3)[0][1997]["revenue"].value == 115_293


def test_several_note_references_stay_in_the_label():
    assert _row("Property, plant and equipment, net (Notes 1 and 3)      7,719      7,409") == \
        ("Property, plant and equipment, net (Notes 1 and 3)", [7_719, 7_409])


def test_statement_heading_followed_by_company_name():
    # J&J FY2001: "Consolidated Statements of Earnings      Johnson & Johnson and Subsidiaries"
    from capex.edgar_text import find_sections
    text = "\n".join(["Consolidated Statements of Earnings           Johnson & Johnson and Subsidiaries",
                      "(Dollars in Millions)      2001     2000     1999",
                      "SALES TO CUSTOMERS       $ 33,004   29,846   28,007",
                      "NET EARNINGS             $  5,668    4,953    4,273"])
    assert len(find_sections(text, "is")) == 1


def test_property_note_with_wrapped_accumulated_depreciation_row():
    from capex.edgar_text import ppe_notes
    body = "\n".join(["Construction in progress      346,385    2,313,128",
                      "                            4,954,032    5,469,920",
                      "  Less accumulated depreciation and",
                      "     amortization........            (600,819)    (330,936)",
                      "                           $4,353,213   $5,138,984"])
    assert ppe_notes(body)[0][0] == [4_954_032, 5_469_920]


def test_net_ppe_label_variants():
    from capex.edgar_text import parse_section
    for label in ("Property, plant and equipment -- net", "Land, Buildings and Equipment at cost, net"):
        block = ["CONSOLIDATED BALANCE SHEETS", "            2001      2000",
                 f"{label} ......   29,977    25,760", "Total assets    73,781    73,501"]
        assert parse_section(block, "bs", 2001, 2)[0][2001]["_ppe_net"].value == 29_977


def test_capex_split_by_kind_is_summed():
    from capex.edgar_text import parse_section
    block = ["CONSOLIDATED STATEMENTS OF CASH FLOWS", "(Millions)        1997      1996      1995",
             "Net cash provided by operating activities   329.4   300.0   280.0",
             "Cash Flows From Investing Activities:",
             "  Capital expenditures - telephone plant      (143.9)    (99.3)   (90.3)",
             "  Capital expenditures - other                 (88.9)    (56.9)   (25.0)",
             "  Acquisitions, net of cash acquired            (13.9)    (62.7)       --"]
    v = parse_section(block, "cf", 1997, 3)[0]
    assert abs(v[1997]["capex"].value - 232.8) < 1e-9 and abs(v[1996]["capex"].value - 156.2) < 1e-9


def test_net_loss_from_continuing_operations_is_not_net_income():
    from capex.edgar_text import parse_section
    block = ["CONSOLIDATED STATEMENTS OF OPERATIONS", "(dollars in millions)",
             "                                  2002      2001      2000",
             "Revenue                          3,148     3,535     2,958",
             "Net Loss from Continuing Operations   (1,113)   (5,448)   (1,409)",
             "Net Loss                         $(858)  $(4,978)  $(1,455)"]
    assert parse_section(block, "is", 2002, 3)[0][2002]["net_income"].value == -858


def test_split_dna_parts_stop_at_the_heading_level():
    # Grainger: three indented parts, then "Tax benefit of stock incentive plans" at the heading's level
    from capex.edgar_text import _sum_split_dna
    rows = ["  Depreciation and amortization:",
            "    Property, buildings, and equipment ....     81,898     72,446     58,212",
            "    Intangibles and goodwill ..............      8,746     15,941     15,900",
            "    Capitalized software ..................     16,249      9,840      4,600",
            "  Tax benefit of stock incentive plans ....      3,198      3,424      4,100"]
    out = _sum_split_dna(rows)
    assert out[0].split()[-3:] == ["106893", "98227", "78712"] and out[1].startswith("  Tax benefit")


def test_statement_title_after_company_name_in_its_own_column():
    # XO FY1999: "NEXTLINK Communications, Inc.     Consolidated Statements of Cash Flows"
    from capex.edgar_text import find_sections
    text = "\n".join(["NEXTLINK Communications, Inc.          Consolidated Statements of Cash Flows",
                      "(Dollars in thousands)            1999        1998       1997",
                      "Net loss                     $ (1,183,094)  $ (278,612)  $ (163,442)",
                      "Net cash used in operating activities   (358,916)   (45,135)   (60,224)",
                      "Capital expenditures         (611,511)   (306,012)   (183,232)"])
    assert len(find_sections(text, "cf")) == 1


def test_capex_label_with_properly_typo():
    # Genuine Parts FY2002: "Purchases of properly, plant and equipment"
    from capex.edgar_text import parse_section
    block = ["CONSOLIDATED STATEMENTS OF CASH FLOWS", "(In Thousands)        2002      2001",
             "Net cash provided by operating activities   453,000   430,000",
             "Investing activities",
             "Purchases of properly, plant and equipment    (64,758)   (91,200)"]
    assert parse_section(block, "cf", 2002, 2)[0][2002]["capex"].value == 64_758


def test_pre_block_inside_html_keeps_its_lines():
    # PepsiCo FY2000: an HTML 10-K whose statements sit in <pre> blocks
    from capex.edgar_text import html_to_text
    body = ("<table><tr><td>Cover</td></tr></table>\n<P><B>Consolidated Balance Sheet</B><BR>\n<PRE>\n"
            "                          2000      1999\n"
            "Total Current Assets...  4,604     4,173\n"
            "Total Assets..........  18,339    17,551\n</PRE>")
    lines = [l for l in html_to_text(body).split("\n") if "Total" in l]
    assert len(lines) == 2 and lines[1].split()[-2:] == ["18,339", "17,551"]


def test_units_header_in_the_singular():
    # AMD FY2002: "(Thousand except par value and number of share amounts)"
    from capex.edgar_text import _units
    assert _units("(Thousand except par value and number of share amounts)") == 1e3
    assert _units("(Million)") == 1e6


def test_inception_period_column_is_not_a_fiscal_year():
    # Orion Power: "March 10, 1998 (inception) to December 31, 1998" next to two full years
    from capex.edgar_text import parse_section
    block = ["CONSOLIDATED STATEMENTS OF CASH FLOWS", "(Dollars in Thousands)",
             "                        March 10, 1998", "                        (inception) to   Year Ended   Year Ended",
             "                        December 31,     December 31, December 31,",
             "                            1998            1999         2000",
             "Net cash provided by operating activities   (2,335)   10,456   (2,756)"]
    v = parse_section(block, "cf", 2000, 3)[0]
    assert set(v) == {1999, 2000}


def test_noncurrent_notes_payable_is_long_term_debt():
    # Zilog: its senior notes are a "Notes payable" row below total current liabilities;
    # notes payable among current liabilities are short-term
    from capex.edgar_text import parse_section
    block = ["CONSOLIDATED BALANCE SHEETS", "(In thousands)          1999       1998",
             "Notes payable ...........    1,000      2,000",
             "Total current liabilities    78,451     58,953",
             "Notes payable ...........  280,000    280,000",
             "Total assets ............  284,286    300,000"]
    assert parse_section(block, "bs", 1999, 2)[0][1999]["_nc_notes"].value == 280_000
    head = block[:3] + ["Total assets ............  284,286    300,000"]
    assert "_nc_notes" not in parse_section(head, "bs", 1999, 2)[0][1999]


def test_property_bought_in_acquisitions_is_not_capex():
    # Orion Power FY2001: plants bought in acquisitions, then its own capex on the next row
    from capex.edgar_text import parse_section
    block = ["CONSOLIDATED STATEMENTS OF CASH FLOWS", "(Dollars in Thousands)        2001        2000",
             "Net cash provided by (used in) operating activities      171,227      (2,756)",
             "CASH FLOWS FROM INVESTING ACTIVITIES:",
             "  Purchase of property, equipment and related assets in acquisitions    (26,336)  (1,975,252)",
             "  Purchase of property and equipment in operations        (475,863)    (137,881)"]
    assert parse_section(block, "cf", 2001, 2)[0][2001]["capex"].value == 475_863


def test_operating_cash_flow_as_unlabeled_subtotal():
    # Allegheny Energy: "Cash Flows from Operations:" over its rows, then their unlabeled total.
    # Rows with fewer figures than columns may sit under any column; all columns must add up.
    from capex.edgar_text import find_sections, parse_section
    block = ["Consolidated Statement of Cash Flows", "(Thousands of Dollars)       1996      1995      1994",
             "Cash Flows from Operations:",
             "Consolidated net income      210,047   239,692   263,197",
             "Depreciation                 263,246   256,316   223,883",
             "Restructuring liability       55,544    14,435",
             "Cumulative effect                                (72,333)",
             "Other, net                    (8,780)  (14,685)    9,957",
             "                             520,057   495,758   424,704",
             "Cash Flows from Investing:",
             "Utility construction expenditures   (289,454)  (319,050)  (508,254)"]
    assert find_sections("\n".join(block), "cf")  # "Cash Flows from Investing" proves the statement
    v = parse_section(block, "cf", 1996, 3)[0]
    assert v[1996]["ocf"].value == 520_057 and v[1994]["ocf"].value == 424_704
    assert v[1995]["capex"].value == 319_050 and v[1996]["_ni"].value == 210_047
    # a subtotal that does not add up is not operating cash flow
    bad = block[:8] + ["                             520,157   495,758   424,704"] + block[9:]
    assert "ocf" not in parse_section(bad, "cf", 1996, 3)[0][1996]


def test_income_before_extraordinary_starts_the_operating_sum():
    # Allegheny 1998: net (loss) income, the extraordinary charge, then income before it
    from capex.edgar_text import parse_section
    block = ["Consolidated Statement of Cash Flows", "(Thousands of Dollars)       1998      1997      1996",
             "Cash Flows from Operations:",
             "Consolidated net (loss) income    (12,418)   281,296   210,047",
             "Extraordinary charge, net of taxes  275,426",
             "Consolidated income before extraordinary charge   263,008   281,296   210,047",
             "Depreciation                 270,379   265,750   263,246",
             "                             533,387   547,046   473,293",
             "Cash Flows from Investing:"]
    assert parse_section(block, "cf", 1998, 3)[0][1998]["ocf"].value == 533_387


def test_net_loss_income_label_is_net_income():
    from capex.edgar_text import parse_section
    block = ["CONSOLIDATED STATEMENTS OF INCOME", "(In thousands)      2001      2000",
             "Total revenues         1,000     2,000",
             "Consolidated Net (Loss) Income    (12,418)   281,296"]
    assert parse_section(block, "is", 2001, 2)[0][2001]["net_income"].value == -12_418


def test_ex99_with_registrant_audit_report_when_10k_has_no_statements():
    # Clorox FY2001-02: the statements are in an EX-99 with the auditors' report on Clorox
    from capex.edgar_text import report_text
    stmt = ("CONSOLIDATED STATEMENTS OF CASH FLOWS\nIN MILLIONS.     2001    2000    1999\n"
            "Net cash provided by operations    747   681   617\n")
    audit = "We have audited the accompanying consolidated balance sheets of The Clorox Company\n"
    sub = ("<SEC-HEADER>\nCOMPANY CONFORMED NAME:\t\t\tCLOROX CO /DE/\n</SEC-HEADER>\n"
           "<DOCUMENT>\n<TYPE>10-K\n<TEXT>\nItem 8. See Exhibit 99.\n</TEXT>\n</DOCUMENT>\n"
           "<DOCUMENT>\n<TYPE>EX-99\n<DESCRIPTION>FINANCIAL HIGHLIGHTS\n<TEXT>\n" + stmt + audit
           + "</TEXT>\n</DOCUMENT>\n")
    assert "Net cash provided by operations" in report_text(sub)
    # another firm's audited statements in an EX-99 are not read
    assert "Net cash provided" not in report_text(sub.replace("The Clorox Company", "Acme Inc"))
    # nor is any EX-99 when the 10-K holds its own cash flow statement
    own = sub.replace("Item 8. See Exhibit 99.", stmt.replace("747", "1"))
    assert "747" not in report_text(own)


def test_split_debt_rows_below_current_liabilities():
    # NRG: recourse and non-recourse debt with longer labels, also listed among current
    # liabilities; Mirant: noncurrent notes payable with a note reference plus other debt
    from capex.edgar_text import parse_section, parse_filing
    nrg = ["CONSOLIDATED BALANCE SHEETS", "(In thousands)        2001        2000",
           "Revolving line of credit, non-recourse debt     40,000      --",
           "Corporate level, recourse debt          600,000      --",
           "Total current liabilities             1,950,604     562,990",
           "Project-level, long-term, non-recourse debt   4,871,432   2,146,953",
           "Corporate level long-term, recourse debt      2,972,400   1,503,896",
           "Total assets                         12,000,000   6,000,000"]
    v = parse_section(nrg, "bs", 2001, 2)[0][2001]
    assert v["_nonrecourse"].value == 4_871_432 and v["_recourse"].value == 2_972_400
    mir = ["CONSOLIDATED BALANCE SHEETS", "(In millions)        2000      1999",
           "Total current liabilities ......   9,775     3,228",
           "Notes payable (Notes 7 and 9) ....   5,206     4,557",
           "Other long-term debt (Notes 7 and 9) ...   390     397",
           "Total assets ..........   22,000    15,000"]
    txt = "\n".join(["<DOCUMENT>", "<TYPE>10-K", "<TEXT>", "CONFORMED PERIOD OF REPORT: 20001231"] + mir
                    + ["</TEXT>", "</DOCUMENT>"])
    assert parse_filing(txt)["text"][2000]["lt_debt"].value == 5_596_000_000


def test_more_debt_and_equity_labels():
    from capex.edgar_text import parse_section
    block = ["CONSOLIDATED BALANCE SHEETS", "(In millions)        2002      2001",
             "Long-term financing obligations ....   16,106    12,891",
             "Common shareholders' equity          1,607.9   2,551.6",
             "Total assets                        30,000    40,000"]
    v = parse_section(block, "bs", 2002, 2)[0][2002]
    assert v["lt_debt"].value == 16_106 and v["equity"].value == 1_607.9


def test_retained_earnings_from_equity_statement():
    # Aquila: retained earnings only in the equity statement, tied by its net income row
    from capex.edgar_text import _retained_from_equity_statement
    text = "\n".join([
        "Dollars in millions, except per share          2001         2000       1999",
        "COMMON STOCK: authorized 400,000,000 at December 31, 2001 and",
        "  December 31, 2000 and 93,605,700 at December 31, 1999); authorized",
        "Retained Earnings (Deficit):",
        "  Balance beginning of year                    334.5        239.3      190.0",
        "  Net income                                   279.4        206.8      160.5",
        "  Dividends on common stock                   (134.6)      (111.6)    (111.2)",
        "BALANCE END OF YEAR                            479.3        334.5      239.3"])
    v = _retained_from_equity_statement(text, 2001, 279.4)
    assert v[2001].value == 479.3 and v[1999].value == 239.3
    assert _retained_from_equity_statement(text, 2001, 300.0) == {}  # another entity's block


def test_property_note_with_land_and_construction_below_subtotal():
    # Global Crossing FY2000: the net subtotal excludes construction in progress
    from capex.edgar_text import ppe_notes
    body = "\n".join([
        "   Transmission equipment ..........   8,389    2,645",
        "   Accumulated depreciation ........    (723)     (81)",
        "                                       7,666    2,564",
        "   Construction in progress ........   2,364    2,377",
        "     Total property and equipment, net  $10,030  $4,941"])
    full = [n for n in ppe_notes(body) if n[2] == [10_030, 4_941]]
    assert full and full[0][0] == [10_753, 5_022]


def test_property_note_in_cost_accumulated_net_columns():
    # Level 3 FY2000: one block per year, columns cost / accumulated depreciation / book value
    from capex.edgar_text import ppe_notes
    body = "\n".join([
        "                                                            Accumulated   Book",
        "                                                     Cost   Depreciation Value",
        "2000",
        "Network Infrastructure.............................   3,420      (62)     3,358",
        "Construction-in-Progress...........................   3,167      --       3,167",
        "                                                    $10,317    $(934)    $9,383"])
    assert ([10_317], [934], [9_383]) == ppe_notes(body)[-1][:3]
    assert not [n for n in ppe_notes(body.replace("Cost", "Gross")) if n[2] == [9_383]]


def test_balance_sheet_ppe_components_without_subtotal():
    # AES FY2001: land, assets, (accumulated), construction in progress, net; no gross subtotal
    from capex.edgar_text import parse_ppe_gross
    block = ["(in millions)                              2001        2000",
             "     Property, Plant and Equipment:",
             "           Land                             599         656",
             "           Electric generation assets    21,406      18,357",
             "           Accumulated depreciation      (3,314)     (2,632)",
             "           Construction in progress       4,743       2,861",
             "           Property, plant, and equipment - net  23,434   19,242"]
    v = parse_ppe_gross(block, 2001, 2)
    assert v[2001].value == 26_748 and v[2000].value == 21_874
    assert parse_ppe_gross(block[:-1] + ["   Property, plant and equipment - net  23,000  19,242"], 2001, 2) == {}


def test_allowances_for_depreciation_in_row_labels():
    # Genuine Parts FY2001
    from capex.edgar_text import ppe_allowances
    body = "\n".join([
        "Property, Plant and Equipment:",
        "   Land                                                     37,465            40,790",
        "   Buildings, less allowance for depreciation (2001--$101,914; 2000--$96,714)   127,639   136,416",
        "   Machinery and equipment, less allowance for depreciation",
        "      (2001--$341,933; 2000--$340,228)                     180,028           218,054",
        "        Net Property, Plant and Equipment                  345,132           395,260"])
    assert ppe_allowances(body) == {2001: 443_847, 2000: 436_942}


def test_ex27_ppe_tag_holding_net_ppe():
    # XO FY1999: the PP&E tag equals balance sheet net PP&E, so gross = PP&E + DEPRECIATION
    from capex.edgar_text import parse_filing
    ex = ["<DOCUMENT>", "<TYPE>EX-27", "<TEXT>", "<MULTIPLIER> 1,000", "<PERIOD-END> DEC-31-1999",
          "<PP&E> 1,180,021", "<DEPRECIATION> 174,134", "<TOTAL-ASSETS> 4,597,108", "</TEXT>", "</DOCUMENT>"]
    bs = ["CONSOLIDATED BALANCE SHEETS", "(in thousands)                    1999         1998",
          "Total current assets            2,000,000    1,000,000",
          "Property and equipment, net     1,180,021      600,000",
          "Total assets                    4,597,108    2,000,000"]
    txt = "\n".join(["CONFORMED PERIOD OF REPORT: 19991231", "<DOCUMENT>", "<TYPE>10-K", "<TEXT>"] + bs
                    + ["</TEXT>", "</DOCUMENT>"] + ex)
    r = parse_filing(txt)
    assert r["ex27"][1999]["ppe_gross"].value == 1_354_155_000


def test_noncash_capex_rows_and_segment_capex():
    from capex.edgar_text import parse_section
    qwest = ["CONSOLIDATED STATEMENTS OF CASH FLOWS", "(in thousands)          1997       1996",
             "Net cash used in operating activities   (36,488)   32,524",
             "Cash flows from investing activities:",
             " Expenditures for property and equipment.......   (345,788)  (57,122)",
             "   Net cash used in investing activities.......   (356,824)  (52,622)",
             "Supplemental disclosure of significant non-cash investing and financing activities:",
             " Accrued capital expenditures..................  $  76,267  $ 28,000",
             " Capital expenditures financed with equipment credit facility  $ 22,604  $ --"]
    v = parse_section(qwest, "cf", 1997, 2)[0]
    assert v[1997]["capex"].value == 345_788 and v[1996]["capex"].value == 57_122
    aquila = ["CONSOLIDATED STATEMENTS OF CASH FLOWS", "In millions        2001     2000",
              "Cash provided from operating activities   300.0   200.0",
              "Cash Flows From Investing Activities:",
              "   Additions to utility plant                 (252.4)       (138.7)",
              "   Merchant capital expenditures              (273.6)        (56.1)"]
    assert parse_section(aquila, "cf", 2001, 2)[0][2001]["capex"].value == 526.0


def test_distressed_debt_column():
    from capex.edgar_text import parse_filing
    def filing(rows, fy):
        bs = ["CONSOLIDATED BALANCE SHEETS", f"(in millions)              {fy}       {fy - 1}"] + rows
        return "\n".join([f"CONFORMED PERIOD OF REPORT: {fy}1231", "<DOCUMENT>", "<TYPE>10-K", "<TEXT>"] + bs
                         + ["</TEXT>", "</DOCUMENT>"])
    mcleod = filing(["Current maturities of long-term debt     17.3     27.3",
                     "Long-term debt classified as current  3,918.9       --",
                     "Total current liabilities            4,500.0    900.0",
                     "Long-term debt, less current maturities   27.9  2,732.2",
                     "Total assets                         6,000.0  9,000.0"], 2001)
    t = parse_filing(mcleod)["text"][2001]
    assert t["distressed_debt"].value == 3_918_900_000 and t["lt_debt"].value == 27_900_000
    psinet = filing(["Current portion of debt              3,680.1    115.0",
                     "Total current liabilities            4,000.0    500.0",
                     "Long-term debt                            --  3,184.3",
                     "Total assets                         3,000.0  5,000.0"], 2000)
    t = parse_filing(psinet)["text"]
    assert t[2000]["distressed_debt"].value == 3_680_100_000 and t[1999]["distressed_debt"].value == 0


def test_operating_income_slash_and_earnings_labels():
    # LSI Logic: "Income/(loss) from operations" and "(Loss)/income ..."; Qwest: "Earnings (loss) from operations"
    from capex.edgar_text import parse_section
    for label in ("Income/(loss) from operations", "(Loss)/income from operations", "Earnings (loss) from operations"):
        block = ["(In thousands)                 1999        1998        1997",
                 "Revenues                   2,089,444   1,516,891   1,322,626",
                 f"{label}             198,172    (128,359)     194,936",
                 "Income taxes                  40,000      10,000      50,000"]
        vals, _ = parse_section(block, "is", 1999, 3)
        assert vals[1999]["operating_income"].value == pytest.approx(198172), label
        assert vals[1998]["operating_income"].value == pytest.approx(-128359), label


def test_construction_in_progress_rows():
    from capex.edgar_text import CIP_LABEL, ppe_notes
    import re
    ok = ["construction in progress", "construction-in-progress", "construction work in progress",
          "network construction in progress", "telephone plant under construction", "construction in process"]
    bad = ["under construction", "allowance for funds used during construction", "contributions in aid of construction",
           "amounts under construction included above", "construction expenditures"]
    assert all(re.search(r"^\W*" + CIP_LABEL, s) for s in ok)
    assert not any(re.search(r"^\W*" + CIP_LABEL, s) for s in bad)
    # Calpine: construction in progress below the depreciated subtotal
    body = """
    Buildings, machinery and equipment        3,000       2,000
    Less accumulated depreciation               (500)       (400)
                                              2,500       1,600
    Land                                         100          90
    Construction in progress                   4,400       2,000
                                              7,000       3,690
    """
    full = [n for n in ppe_notes(body) if n[2] == [7_000, 3_690]]
    assert full and full[0][4] == [4_400, 2_000]
    # components above the gross row
    body2 = """
    Land                                         100          90
    Machinery                                  2,000       1,800
    Construction in progress                     300         250
                                              2,400       2,140
    Less accumulated depreciation               (900)       (800)
                                              1,500       1,340
    """
    assert ppe_notes(body2)[0][4] == [300, 250]
