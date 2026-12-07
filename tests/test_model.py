import numpy as np
import pandas as pd

import capex.model as m


def _toy(seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for g in m.BOOMS + ["control_past"]:
        for i in range(6):
            for y in range(1996, 2001):
                lab = int(g != "control_past" and i < 2 and y >= 1999)
                r = {"firm": f"{g}-{i}", "group": g, "fiscal_year": y, "years_since_boom_start": y - 1995,
                     "bust_label": lab}
                for f in m.BUILD + m.CREDIT:
                    r[f] = rng.normal() + (1.5 * lab if f == "capex_to_dna" else 0)
                rows.append(r)
    return pd.DataFrame(rows)


def test_prep_uses_training_rows_only():
    df = _toy()
    train, test = df.iloc[:60].copy(), df.iloc[60:].copy()
    test["capex_to_dna"] = 1e9  # an extreme test value must not move the clip bounds or medians
    p = m.Prep(m.BUILD).fit(train)
    assert p.hi["capex_to_dna"] < 1e3 and p.med["capex_to_dna"] == train.capex_to_dna.clip(
        p.lo["capex_to_dna"], p.hi["capex_to_dna"]).median()
    assert np.isfinite(p.transform(test)).all()


def test_missing_values_get_flags():
    df = _toy()
    df.loc[0:4, "roic"] = np.nan
    p = m.Prep(m.BUILD).fit(df)
    assert "roic" in p.flags and p.transform(df).shape[1] == len(m.BUILD) + 1


def test_lobo_never_trains_on_the_held_out_boom(monkeypatch):
    seen = []
    real = m.fit_score

    def spy(train, test, spec, c=None):
        held = set(test.group)
        if len(held) == 1 and held <= set(m.BOOMS):
            seen.append((held, set(train.group)))
        return real(train, test, spec, c)

    monkeypatch.setattr(m, "fit_score", spy)
    m.lobo(_toy(), m.SPECS[1])
    assert seen and all(not (held & trained) for held, trained in seen)


def test_c_is_chosen_without_the_held_out_boom():
    df = _toy()
    train = df[df.group != "telecom_fiber"]
    c1 = m.choose_c(train, m.SPECS[1])
    train2 = train.copy()
    c2 = m.choose_c(train2, m.SPECS[1])
    assert c1 == c2 and c1 in m.C_GRID


def test_baseline_ranks_by_capex_to_dna():
    df = _toy()
    s = m.fit_score(df, df, m.SPECS[0])
    assert np.array_equal(s, df.capex_to_dna.to_numpy())


def test_negative_control():
    sc = pd.DataFrame({"group": ["ai_applications", "ai_chips", "ai_energy"], "score": [0.1, 0.5, 0.7]})
    assert m.negative_control(sc)["holds"]
