import pandas as pd

from capex.failure import error_slice
from capex.xbrl import annual_series


def _facts():
    f = [{"form": "10-K", "fp": "FY", "start": "2021-01-01", "end": "2021-12-31", "val": 100, "filed": "2022-02-01",
          "accn": "a"},
         {"form": "10-K", "fp": "FY", "start": "2021-01-01", "end": "2021-12-31", "val": 90, "filed": "2023-02-01",
          "accn": "b"}]
    return {"facts": {"us-gaap": {"T": {"units": {"USD": f}}}}}


def test_latest_filing_wins_by_default_and_first_when_as_filed():
    assert annual_series(_facts(), "T", True)[2021][0] == 90
    assert annual_series(_facts(), "T", True, as_filed=True)[2021][0] == 100


def test_error_slice_flags_a_bust_that_never_reaches_the_top_half():
    oof = pd.DataFrame({"model": "B0", "group": "g", "firm": ["A", "A", "B", "C", "D", "E"],
                        "fiscal_year": [1, 2, 1, 1, 1, 1], "years_since_boom_start": [1, 2, 1, 1, 1, 1],
                        "bust_label": [1, 1, 1, 0, 0, 0], "score": [6, 5, 1, 4, 3, 2]})
    busts, survivors, _ = error_slice(oof)
    assert busts.set_index("firm").missed.to_dict() == {"A": False, "B": True}
    assert survivors.firm.iloc[0] == "C"


def test_gross_ppe_that_excludes_cip_is_rebuilt_from_net_plus_depreciation():
    from capex.xbrl import extract

    def fact(v):
        return {"facts": None, "form": "10-K", "fp": "FY", "end": "2024-12-31", "val": v, "filed": "2025-02-01",
                "accn": "a"}
    tags = {"PropertyPlantAndEquipmentGross": 199829, "PropertyPlantAndEquipmentNet": 171036,
            "AccumulatedDepreciationDepletionAndAmortizationPropertyPlantAndEquipment": 79390,
            "ConstructionInProgressGross": 50597}
    facts = {"facts": {"us-gaap": {k: {"units": {"USD": [fact(v)]}} for k, v in tags.items()}}}
    spec = {"ppe_gross": {"duration": False, "tags": ["PropertyPlantAndEquipmentGross"]},
            "ppe_net": {"duration": False, "tags": ["PropertyPlantAndEquipmentNet"]},
            "accum_depr": {"duration": False,
                           "tags": ["AccumulatedDepreciationDepletionAndAmortizationPropertyPlantAndEquipment"]},
            "cip": {"duration": False, "tags": ["ConstructionInProgressGross"]}}
    assert extract(facts, spec)[2024]["ppe_gross"].value == 171036 + 79390
