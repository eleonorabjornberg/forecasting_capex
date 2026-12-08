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


def test_vectorized_gain_matches_the_loop_fit():
    import numpy as np
    from capex.boom_dating import fit_boom, gains
    rng = np.random.default_rng(0)
    for n in (4, 7, 12, 17):
        for _ in range(50):
            y = rng.normal(size=n)
            s, _, sse, _ = fit_boom(y)
            g = 0.0 if s < 0 else 1 - sse / ((y - y.mean()) ** 2).sum()
            assert abs(g - gains(y)[0]) < 1e-12


def test_one_groups_data_does_not_move_another_groups_p_value():
    import numpy as np
    import pandas as pd
    from capex.boom_dating import estimate
    rows = []
    for g, boom in (("a", range(5, 9)), ("b", range(3, 7))):
        for f in range(3):
            for y in range(12):
                rows.append({"era": "past", "group": g, "firm": f"{g}{f}", "fiscal_year": 1990 + y,
                             "capex": 2.0 + (y in boom) + 0.1 * f + 0.01 * y, "dna": 1.0})
    h = pd.DataFrame(rows)
    r1, _ = estimate(h)
    h2 = h.copy()
    h2.loc[h2.group == "a", "capex"] *= np.linspace(1, 1.3, (h2.group == "a").sum())
    r2, _ = estimate(h2)
    cols = ["p_value", "p_median_firm"]
    assert r1.set_index("group").loc["b", cols].equals(r2.set_index("group").loc["b", cols])
    assert estimate(h.sample(frac=1, random_state=1))[0].equals(r1)


def test_a_shuffle_that_fits_as_well_as_the_data_counts_as_a_hit():
    import numpy as np
    from capex.boom_dating import N_PERM, perm_pvalue
    y = np.zeros(6)  # every shuffle fits exactly as well (no boom at all)
    assert perm_pvalue(y, np.random.default_rng(0)) == 1.0 and N_PERM == 20000
