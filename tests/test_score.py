import pandas as pd

from capex.model import BUILD, Prep
from capex.score import analogues, boom_start, place


def _past():
    rows = []
    for i in range(20):
        r = {f: float(i) for f in BUILD}
        r.update(firm=f"F{i}", group="telecom_fiber", fiscal_year=1990 + i, years_since_boom_start=i % 2,
                 capex_to_dna=float(i), bust_label=int(i >= 15))
        rows.append(r)
    return pd.DataFrame(rows)


def test_place_percentile_and_bust_rate_at_same_stage():
    past = _past()
    firm = pd.DataFrame({"fiscal_year": [2023], "capex_to_dna": [14.5]})
    r = place(firm, past, start=2023).iloc[0]  # stage 0: past rows i = 0, 2, ..., 18
    assert r.stage == 0 and r.past_peers == 10
    assert r.percentile_among_past == 0.8  # 0..14 even: 8 of 10 below
    assert r.past_at_or_above == 2 and r.bust_rate_at_or_above == 1.0  # i = 16, 18


def test_place_widens_to_neighboring_stages_when_few_peers():
    past = _past()
    firm = pd.DataFrame({"fiscal_year": [2025], "capex_to_dna": [1.0]})
    r = place(firm, past, start=2023).iloc[0]  # stage 2 has no rows; stage 1 to 3 has 10
    assert r.stage == 2 and r.past_peers == 10


def test_place_without_layer_uses_all_past_builders():
    r = place(pd.DataFrame({"fiscal_year": [2023], "capex_to_dna": [None]}), _past(), start=None).iloc[0]
    assert r.stage is None and r.past_peers == 20 and pd.isna(r.percentile_among_past)


def test_analogues_are_nearest_within_one_stage():
    past = _past()
    prep = Prep(BUILD).fit(past)
    row = past.iloc[7].copy()
    row["fiscal_year"] = 2024
    near = analogues(row, past, prep, start=2023)
    assert near.firm.iloc[0] == "F7" and near.distance.iloc[0] == 0


def test_boom_start_reads_the_panel():
    panel = pd.DataFrame({"group": ["ai_chips", "ai_chips"], "fiscal_year": [2021, 2022],
                          "years_since_boom_start": [4, 5]})
    assert boom_start(panel, "chips") == 2017 and boom_start(panel, None) is None
