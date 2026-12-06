import pandas as pd

from capex.labels import choose_horizon, label, read_petition


def test_petition_plain_text():
    t = ('Item 3. Bankruptcy or Receivership. On July 21, 2002, WorldCom, Inc. (the "Company") and certain '
         'of its subsidiaries filed voluntary petitions for relief under chapter 11 of title 11')
    p = read_petition(t, "2002-07-22")
    assert p["petition_date"] == "2002-07-21" and p["chapter"] == "11" and p["date_source"] == "8-K text"


def test_petition_html_and_wording():
    t = "<B>MINNEAPOLIS; </B>May&nbsp;14, 2003 &#150; NRG Energy, Inc. today filed voluntary petitions for reorganization under Chapter&nbsp;11"
    assert read_petition(t, "2003-05-16")["petition_date"] == "2003-05-14"
    t = "On April 18, 2001, the Company had filed a voluntary bankruptcy petition under Chapter 11 of the U.S Bankruptcy Code"
    assert read_petition(t, "2001-04-18")["petition_date"] == "2001-04-18"


def test_petition_abbreviated_month():
    t = "ENGLEWOOD, Colo. (Nov. 14, 2000) ICG COMMUNICATIONS FILES VOLUNTARY PETITIONS FOR CHAPTER 11 BANKRUPTCY PROTECTION"
    assert read_petition(t, "2000-11-14")["petition_date"] == "2000-11-14"


def test_other_firms_bankruptcy_is_not_a_petition():
    # Winstar bought assets of Midcom, a firm in Chapter 11: no petition by the registrant
    t = 'we acquired substantially all of Midcom\'s assets. Midcom was an entity in bankruptcy under Chapter 11 of the U.S. Bankruptcy Code.'
    assert read_petition(t, "2000-03-30") is None


def test_date_falls_back_to_filing_date():
    t = "The Company filed a voluntary petition under Chapter 11 of the Bankruptcy Code."
    p = read_petition(t, "2003-05-16")
    assert p["petition_date"] == "2003-05-16" and p["date_source"] == "8-K filing date"


def _rows():
    # A files 10-Ks each March 1998-2002 and petitions in June 2004; B never petitions
    r = [{"firm": f, "era": "past", "fiscal_year": y, "filed_10k": f"{y + 1}-03-15"} for f in "AB" for y in range(1997, 2002)]
    return pd.DataFrame(r)


def test_horizon_is_the_shortest_that_reaches_every_petition():
    ev = pd.DataFrame({"firm": ["A"], "petition_date": ["2004-06-01"]})
    h, table = choose_horizon(_rows(), ev)
    assert h == 3  # last 10-K 2002-03-15 is 2.2 years before the petition
    assert list(table.H) == [1, 2, 3] and table.missed.iloc[0] == "A"


def test_labels_positive_within_horizon_and_empty_after_petition():
    rows = _rows()
    panel = rows.drop(columns="filed_10k")
    panel = pd.concat([panel, pd.DataFrame([{"firm": "C", "era": "ai", "fiscal_year": 2024}])], ignore_index=True)
    prov = rows.rename(columns={"filed_10k": "filed"})
    ev = pd.DataFrame({"firm": ["A"], "petition_date": ["2002-01-15"], "sec_accession": ["0000000000-02-000001"]})
    out, h, _ = label(panel, prov, ev)
    a = out[out.firm == "A"].set_index("fiscal_year").bust_label
    # A's FY2001 10-K (filed 2002-03-15) came after the petition: not labeled
    assert pd.isna(a[2001])
    # H = 1: only the FY2000 10-K (filed 2001-03-15) is within a year before the petition
    assert h == 1 and a[2000] == 1 and a[1999] == 0
    assert (out[out.firm == "B"].bust_label == 0).all()
    assert pd.isna(out[out.firm == "C"].bust_label).all()
    assert out[out.firm == "C"].bust_label_source.iloc[0].startswith("AI era")


def test_bust_wave_cuts_at_the_largest_gap():
    from capex.labels import bust_wave
    pet = pd.Series(pd.to_datetime(["2001-05-01", "2003-07-14", "2005-12-20", "2013-02-28", "2017-06-14"]),
                    index=list("ABCDE"))
    assert list(bust_wave(pet, pd.Timestamp("2003-03-31")).index) == ["A", "B", "C"]
