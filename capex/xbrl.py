"""Annual values from the SEC XBRL companyfacts API, with the tag used for each value.

Only 10-K facts with fp == FY are used. A 10-K reports the current year and one or two
comparative years, all stamped with the filing's own fy, so the fiscal year here comes
from each fact's period end date, not from its fy field. Where several filings report
the same period, the panel keeps the first 10-K's value, as filed (decision 2026-12-07,
card r18-ai-asfiled), the same rule as the past era; as_filed=False takes the most recently
filed value instead (with any restatement), for the era-break test in capex/failure.py.
"""
from __future__ import annotations

from datetime import date

from capex.edgar_text import Value, fiscal_year


def _days(start: str, end: str) -> int:
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def _neg(d: str) -> int:
    return -date.fromisoformat(d).toordinal()


def annual_series(facts: dict, tag: str, duration: bool, as_filed: bool = False) -> dict[int, tuple[float, str, str]]:
    """{fiscal_year: (value, filed, accn)} for one us-gaap tag in USD. as_filed keeps the first
    filing's value instead of the latest (used only by the era-break test in capex/failure.py)."""
    units = facts.get("facts", {}).get("us-gaap", {}).get(tag, {}).get("units", {})
    out: dict[int, tuple[float, str, str]] = {}
    for f in units.get("USD", []):
        if not f.get("form", "").startswith("10-K") or f.get("fp") != "FY":
            continue
        if duration:
            if "start" not in f or not 350 <= _days(f["start"], f["end"]) <= 380:
                continue
        elif "start" in f:
            continue
        end = date.fromisoformat(f["end"])
        fy = fiscal_year(end.year, end.month)
        prev = out.get(fy)
        # latest filing wins; for the same filing, the later period end wins (52/53-week years)
        key = (f["filed"], f["end"])
        if as_filed:
            key = (_neg(f["filed"]), f["end"])
            prev_key = None if prev is None else (_neg(prev[1]), prev[3])
        else:
            prev_key = None if prev is None else (prev[1], prev[3])
        if prev is None or key > prev_key:
            out[fy] = (float(f["val"]), f["filed"], f["accn"], f["end"])
    return {y: v[:3] for y, v in out.items()}


def extract(facts: dict, spec: dict, as_filed: bool = False) -> dict[int, dict[str, Value]]:
    """Apply the per-field fallback lists in config/tags.yaml."""
    out: dict[int, dict[str, Value]] = {}
    for field, cfg in spec.items():
        for tag in cfg["tags"]:
            for fy, (val, filed, accn) in annual_series(facts, tag, cfg["duration"], as_filed).items():
                slot = out.setdefault(fy, {})
                if field not in slot:  # earlier tags in the list take priority, year by year
                    slot[field] = Value(val, "xbrl", f"{tag} ({accn})")
                elif cfg.get("pick") == "max" and val > slot[field].value:
                    # every tag on a max list is a part of the same total, so the largest is
                    # the most complete (Intel tags a small segment item DepreciationAndAmortization)
                    slot[field] = Value(val, "xbrl", f"{tag} ({accn})")
        # when the best value is depreciation alone (no D&A total tagged, as at Intel), add
        # the amortization of intangibles: the same sum the past era takes from a
        # depreciation-only cash flow row. A firm that tags a total keeps it.
        # Several sums may exist (Intuit's cash flow amortization line is AdjustmentForAmortization;
        # AmortizationOfIntangibleAssets holds only part of it): the largest is the most complete.
        sums: dict[int, Value] = {}
        for parts in cfg.get("sum_of", []):
            series = [annual_series(facts, t, cfg["duration"], as_filed) for t in parts]
            for fy in set.intersection(*(set(x) for x in series)):
                val = sum(x[fy][0] for x in series)
                if fy not in sums or val > sums[fy].value:
                    sums[fy] = Value(val, "xbrl", " + ".join(parts) + f" ({series[0][fy][2]})")
        alone = tuple(p[0] + " (" for p in cfg.get("sum_of", []))
        for fy, v in sums.items():
            slot = out.setdefault(fy, {})
            if field not in slot or slot[field].detail.startswith(alone):
                slot[field] = v
    for fy, slot in out.items():
        # gross PP&E: when no gross tag, rebuild it as net + accumulated depreciation
        if "ppe_gross" not in slot and "ppe_net" in slot and "accum_depr" in slot:
            slot["ppe_gross"] = Value(slot["ppe_net"].value + slot["accum_depr"].value, "xbrl",
                                      "ppe_net + accum_depr")
        # a gross tag that leaves construction in progress out (Alphabet from FY2024: "Property and
        # equipment, in service", with "assets not yet in service" on its own line): when net plus
        # accumulated depreciation equals that gross plus construction in progress, use net plus
        # accumulated depreciation, so gross PP&E includes construction in progress as everywhere else
        elif all(k in slot for k in ("ppe_gross", "ppe_net", "accum_depr", "cip")) and slot["cip"].value > 0:
            full = slot["ppe_net"].value + slot["accum_depr"].value
            if abs(full - slot["ppe_gross"].value - slot["cip"].value) <= 0.005 * full:
                slot["ppe_gross"] = Value(full, "xbrl", "ppe_net + accum_depr (the gross tag excludes "
                                                        "construction in progress)")
        if "total_liabilities" not in slot and "liabilities_and_equity" in slot and "equity" in slot:
            slot["total_liabilities"] = Value(slot["liabilities_and_equity"].value - slot["equity"].value,
                                              "xbrl", "LiabilitiesAndStockholdersEquity - equity")
        slot.pop("liabilities_and_equity", None)
    return out
