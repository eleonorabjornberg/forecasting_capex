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
