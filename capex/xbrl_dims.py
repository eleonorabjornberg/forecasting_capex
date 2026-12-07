"""Construction in progress from a 10-K's XBRL instance, where the firm tags it only as a
dimension of PP&E (Meta, Microsoft, Amazon, the chip firms).

The companyfacts API carries facts without dimensions only, so it never shows
PropertyPlantAndEquipmentGross [PropertyPlantAndEquipmentByTypeAxis = ConstructionInProgressMember].
This module reads the instance document of each 10-K instead (decision 2026-12-06, card
r17-cip-dims). As for the other AI-era fields, a year's value is the first 10-K's that reports
it (as filed, decision 2026-12-07, card r18-ai-asfiled); as_filed=False takes the latest instead.
"""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from datetime import date

from capex.edgar_index import filings
from capex.edgar_text import Value, fiscal_year
from capex.sec_client import SECClient

ARCHIVE = "https://www.sec.gov/Archives/edgar/data"
# PP&E tags that can carry the construction-in-progress member, in order of preference
TAGS = ("PropertyPlantAndEquipmentGross",
        "PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetBeforeAccumulatedDepreciationAndAmortization",
        "PropertyPlantAndEquipmentNet")
MEMBER = re.compile(r"Construction(InProgress|InProcess|WorkInProgress)|Assets?UnderConstruction", re.I)  # Alphabet FY2025: AssetUnderConstructionMember
TOTAL = re.compile(r"(ConstructionInProgress|ConstructionInProcess|ConstructionWorkInProgress|AssetsUnderConstruction|AssetUnderConstruction)Member")
AXIS = re.compile(r"PropertyPlantAndEquipment", re.I)
XBRLI = "{http://www.xbrl.org/2003/instance}"
XBRLDI = "{http://xbrl.org/2006/xbrldi}"


def _local(qname: str) -> str:
    return qname.split("}")[-1].split(":")[-1]


def parse_instance(xml: bytes) -> dict[int, tuple[float, str, str]]:
    """{fiscal_year: (value, tag, member)} for PP&E facts whose only dimension is a
    construction-in-progress member of a PP&E axis, at an instant, in USD."""
    root = ET.fromstring(xml)
    ctx = {}
    for c in root.iter(f"{XBRLI}context"):
        inst = c.find(f"{XBRLI}period/{XBRLI}instant")
        dims = [(m.get("dimension", ""), (m.text or "").strip()) for m in c.iter(f"{XBRLDI}explicitMember")]
        typed = list(c.iter(f"{XBRLDI}typedMember"))
        if inst is None or len(dims) != 1 or typed:
            continue
        axis, member = dims[0]
        if AXIS.search(_local(axis)) and MEMBER.search(_local(member)):
            ctx[c.get("id")] = (date.fromisoformat(inst.text.strip()[:10]), _local(member))
    units = {u.get("id") for u in root.iter(f"{XBRLI}unit")
             if (m := u.find(f"{XBRLI}measure")) is not None and (m.text or "").strip().lower().endswith("usd")}
    # (fiscal year, tag) -> {member: value}; a member can repeat across duplicate contexts
    parts: dict[tuple[int, str], dict[str, float]] = {}
    for el in root:
        tag = _local(el.tag)
        if tag not in TAGS or el.get("contextRef") not in ctx or el.get("unitRef") not in units:
            continue
        if not (el.text or "").strip() or el.get("{http://www.w3.org/2001/XMLSchema-instance}nil") == "true":
            continue
        end, member = ctx[el.get("contextRef")]
        parts.setdefault((fiscal_year(end.year, end.month), tag), {})[member] = float(el.text)
    found: dict[int, tuple[float, str, str]] = {}
    for (fy, tag), members in parts.items():
        total = [m for m in members if TOTAL.fullmatch(m)]
        if total:
            val, label = members[total[0]], total[0]
        else:  # parts only (Snowflake: capitalized software and other): their sum is the total
            val, label = sum(members.values()), " + ".join(sorted(members))
        prev = found.get(fy)
        if prev is None or TAGS.index(tag) < TAGS.index(prev[1]):
            found[fy] = (val, tag, label)
    return found


def instance(client: SECClient, cik: int, f: dict) -> bytes | None:
    """The 10-K's XBRL instance: the extracted inline-XBRL file, else the .xml the index lists."""
    folder = f"{ARCHIVE}/{cik}/{f['accessionNumber'].replace('-', '')}"
    if f.get("primaryDocument", "").endswith(".htm"):
        body = client.get(f"{folder}/{f['primaryDocument'][:-4]}_htm.xml")
        if body:
            return body
    idx = client.get(f"{folder}/index.json")
    if not idx:
        return None
    names = [i["name"] for i in json.loads(idx)["directory"]["item"]]
    xml = [n for n in names if n.endswith(".xml") and not re.search(r"_(cal|def|lab|pre)\.xml$|FilingSummary", n)]
    return client.get(f"{folder}/{xml[0]}") if xml else None


def cip(client: SECClient, ciks: list[int], years: set[int], as_filed: bool = True) -> dict[int, Value]:
    """Construction in progress for the given fiscal years from the 10-Ks that report them."""
    if not years:
        return {}
    tenks = []
    for cik in ciks:
        for f in filings(client, cik):
            if f["form"] != "10-K" or not f["reportDate"]:
                continue
            d = date.fromisoformat(f["reportDate"])
            fy = fiscal_year(d.year, d.month)
            if fy in years or fy - 1 in years:  # a 10-K also shows the year before
                tenks.append((f["filingDate"], cik, f))
    out: dict[int, tuple[str, Value]] = {}
    for filed, cik, f in sorted(tenks, key=lambda t: t[0]):
        body = instance(client, cik, f)
        if not body:
            continue
        for fy, (val, tag, member) in parse_instance(body).items():
            if fy in years and not (as_filed and fy in out):  # as filed: the first 10-K keeps the year
                out[fy] = (filed, Value(val, "xbrl-dim", f"{tag} [{member}] ({f['accessionNumber']})"))
    return {fy: v for fy, (_, v) in out.items()}
