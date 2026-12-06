"""XBRL companyfacts extraction on a small synthetic payload."""
from pathlib import Path

import yaml

from capex.xbrl import annual_series, extract

SPEC = yaml.safe_load((Path(__file__).parents[1] / "config" / "tags.yaml").read_text())["xbrl"]


def fact(val, end, filed, start=None, form="10-K", fp="FY", accn="a"):
    f = {"val": val, "end": end, "filed": filed, "form": form, "fp": fp, "accn": accn, "fy": 2099}
    if start:
        f["start"] = start
    return f


def payload(**tags):
    return {"facts": {"us-gaap": {t: {"units": {"USD": fs}} for t, fs in tags.items()}}}


def test_period_end_sets_year_and_latest_filing_wins():
    p = payload(Revenues=[
        fact(100, "2022-06-30", "2022-08-01", start="2021-07-01"),
        fact(105, "2022-06-30", "2023-08-01", start="2021-07-01"),   # restated in next 10-K
        fact(30, "2022-06-30", "2022-08-01", start="2022-04-01"),    # a quarter: ignored
        fact(999, "2022-06-30", "2022-05-01", start="2021-07-01", form="10-Q", fp="Q4"),
    ])
    s = annual_series(p, "Revenues", duration=True)
    assert s == {2022: (105.0, "2023-08-01", "a")}


def test_fallback_tags_year_by_year():
    p = payload(
        Revenues=[fact(10, "2021-12-31", "2022-02-01", start="2021-01-01")],
        RevenueFromContractWithCustomerExcludingAssessedTax=[
            fact(11, "2021-12-31", "2022-02-01", start="2021-01-01"),
            fact(12, "2022-12-31", "2023-02-01", start="2022-01-01")],
    )
    out = extract(p, SPEC)
    assert out[2021]["revenue"].value == 10 and out[2021]["revenue"].detail.startswith("Revenues ")
    assert out[2022]["revenue"].value == 12
    assert out[2022]["revenue"].detail.startswith("RevenueFromContractWithCustomerExcludingAssessedTax")


def test_gross_ppe_rebuilt_from_net_plus_accumulated():
    p = payload(
        PropertyPlantAndEquipmentNet=[fact(70, "2023-12-31", "2024-02-01")],
        AccumulatedDepreciationDepletionAndAmortizationPropertyPlantAndEquipment=[fact(30, "2023-12-31", "2024-02-01")],
    )
    out = extract(p, SPEC)
    assert out[2023]["ppe_gross"].value == 100
    assert out[2023]["ppe_gross"].detail == "ppe_net + accum_depr"


def test_instant_facts_exclude_durations():
    p = payload(Assets=[fact(5, "2023-12-31", "2024-02-01", start="2023-01-01"),
                        fact(500, "2023-12-31", "2024-02-01")])
    assert extract(p, SPEC)[2023]["total_assets"].value == 500


def test_max_pick_takes_the_most_complete_tag():
    from capex.xbrl import extract

    def fact(val):
        return {"units": {"USD": [{"start": "2018-01-01", "end": "2018-12-31", "val": val,
                                   "form": "10-K", "fp": "FY", "filed": "2019-02-01", "accn": "a"}]}}
    facts = {"facts": {"us-gaap": {"DepreciationAndAmortization": fact(200), "Depreciation": fact(7520)}}}
    spec = {"dna": {"duration": True, "pick": "max", "tags": ["DepreciationAndAmortization", "Depreciation"]}}
    assert extract(facts, spec)[2018]["dna"].value == 7520


def test_depreciation_plus_intangibles_amortization_when_no_total():
    # Intel tags Depreciation and AmortizationOfIntangibleAssets but no D&A total
    p = payload(Depreciation=[fact(10757, "2025-12-27", "2026-01-30", start="2024-12-29")],
                AmortizationOfIntangibleAssets=[fact(949, "2025-12-27", "2026-01-30", start="2024-12-29")])
    assert extract(p, SPEC)[2025]["dna"].value == 11706


def test_a_tagged_total_is_kept_over_the_sum():
    p = payload(DepreciationDepletionAndAmortization=[fact(2843, "2025-01-26", "2025-02-26", start="2024-01-29")],
                Depreciation=[fact(2000, "2025-01-26", "2025-02-26", start="2024-01-29")],
                AmortizationOfIntangibleAssets=[fact(888, "2025-01-26", "2025-02-26", start="2024-01-29")])
    assert extract(p, SPEC)[2024]["dna"].value == 2843
