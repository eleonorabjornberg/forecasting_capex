import numpy as np

from capex.boom_dating import fit_boom


def test_boom_found_between_two_breaks():
    y = np.log(np.array([1.0, 1.1, 0.9, 2.0, 2.2, 2.1, 1.0, 0.9]))
    s, e, _, conf = fit_boom(y)
    assert (s, e) == (3, 6) and 3 in conf


def test_boom_still_running_at_end_of_data():
    y = np.log(np.array([1.0, 1.1, 0.9, 1.0, 2.0, 2.2, 2.1]))
    s, e, _, _ = fit_boom(y)
    assert s == 4 and e == len(y)


def test_single_spike_does_not_make_a_boom():
    # one outlier year cannot be a boom on its own (segments hold two years or more)
    y = np.log(np.array([1.0, 1.1, 5.0, 1.0, 1.1, 0.9, 1.0]))
    s, e, _, _ = fit_boom(y)
    assert e - s >= 2


def test_falling_series_has_no_boom_at_the_start():
    y = np.log(np.array([2.0, 2.1, 2.0, 1.0, 1.1, 0.9]))
    s, _, _, _ = fit_boom(y)
    assert s != 0


def test_six_years_cannot_reach_five_percent():
    from capex.boom_dating import p_floor
    assert p_floor(6, 2, 6) > 0.05 and p_floor(17, 12, 17) < 0.01


def test_short_series_passes_at_its_floor_and_ended_boom_takes_reference():
    import pandas as pd
    from capex.boom_dating import choose_starts
    res = pd.DataFrame([
        # chips, data centers: significant and running
        {"group": "chips", "start_median_firm": 2017, "end_median_firm": "ongoing", "p_median_firm": 0.001, "p_floor_median_firm": 0.0005},
        {"group": "dc", "start_median_firm": 2023, "end_median_firm": "ongoing", "p_median_firm": 0.02, "p_floor_median_firm": 0.0005},
        # energy: six years, p 0.068 under its clean-step floor 0.072
        {"group": "energy", "start_median_firm": 2022, "end_median_firm": "ongoing", "p_median_firm": 0.068, "p_floor_median_firm": 0.072},
        # applications: long series, p 0.061 misses 0.05
        {"group": "apps", "start_median_firm": 2011, "end_median_firm": "2022", "p_median_firm": 0.061, "p_floor_median_firm": 0.001},
    ])
    groups = {g: "ai" for g in res.group}
    out = choose_starts(res, groups, {"ai": 2021}, 0.05).set_index("group").boom_start
    assert out["energy"] == 2022 and out["apps"] == 2022 and out["chips"] == 2017
