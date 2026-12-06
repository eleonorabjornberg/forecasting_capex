"""Parse 1990s/early-2000s 10-K full-submission text files.

Two sources inside one .txt filing:
  1. EX-27 Financial Data Schedules (filed until mid-2001). Tagged values, one schedule
     per period; restated prior-year schedules (EX-27.2, 27.3, ...) carry their own
     PERIOD-END, so every schedule is kept and keyed by its fiscal year.
  2. The financial statements themselves (cash flow, balance sheet, income statement),
     read line by line with label regexes. Each statement section has a units line
     ("In millions") and a header row of years that tells the column order.

Values are returned in dollars. Every value carries its source ("ex27" or "text") so
the panel can record provenance and the build can prefer EX-27 where both exist.
"""
from __future__ import annotations

import html
import math
import itertools
import re
from dataclasses import dataclass

# EX-27 tag -> canonical field. Article 5 (commercial companies) plus the utility
# article (UT) tags that some power companies used.
EX27_MAP = {
    "TOTAL-REVENUES": "revenue",
    "PP&E": "ppe_gross",
    "DEPRECIATION": "accum_depr",
    "TOTAL-ASSETS": "total_assets",
    "BONDS": "lt_debt",
    "CURRENT-ASSETS": "current_assets",
    "CURRENT-LIABILITIES": "current_liabilities",
    "NET-INCOME": "net_income",
    "INTEREST-EXPENSE": "interest_expense",
    "INCOME-PRETAX": "pretax_income",
    # utility article
    "GROSS-OPERATING-REVENUE": "revenue",
    "TOT-CAPITALIZATION-AND-LIAB": "total_assets",
    "LONG-TERM-DEBT-NET": "lt_debt",
    "TOTAL-INTEREST-EXPENSE": "interest_expense",
    "INCOME-BEFORE-INTEREST-EXPEN": "ebit_ut",
}
EX27_EQUITY = ("PREFERRED", "COMMON", "OTHER-SE")
MONTHS = {m: i for i, m in enumerate(
    "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split(), start=1)}


def fiscal_year(year: int, month: int) -> int:
    """Fiscal year named by the calendar year in which most of it falls."""
    return year if month >= 6 else year - 1


@dataclass
class Value:
    value: float
    source: str  # "ex27" or "text"
    detail: str  # tag name or matched label


def _num(tok: str) -> float | None:
    t = tok.replace("$", "").replace(",", "").strip()
    if t in ("", "-", "--", "---", "—", "–"):
        return 0.0
    neg = t.startswith("(") or t.endswith(")")
    t = t.strip("()").strip()
    if t.startswith("-"):
        neg, t = True, t[1:]
    try:
        v = float(t)
    except ValueError:
        return None
    return -v if neg else v


# ---------------------------------------------------------------- documents

def split_documents(txt: str) -> list[tuple[str, str]]:
    """Return (type, body) for each <DOCUMENT> in a full-submission file."""
    docs = []
    for m in re.finditer(r"<DOCUMENT>(.*?)</DOCUMENT>", txt, re.S | re.I):
        body = m.group(1)
        t = re.search(r"<TYPE>\s*([^\s<]+)", body)
        docs.append(((t.group(1).upper() if t else ""), body))
    return docs


def period_of_report(txt: str) -> tuple[int, int] | None:
    m = re.search(r"CONFORMED PERIOD OF REPORT:\s*(\d{4})(\d{2})(\d{2})", txt)
    return (int(m.group(1)), int(m.group(2))) if m else None


def html_to_text(body: str) -> str:
    if not re.search(r"<td", body, re.I):
        return body
    b = re.sub(r"(?is)<(script|style).*?</\1>", "", body)
    # <pre> blocks are laid out by their line breaks (PepsiCo FY2000-01 statements): keep them
    b = re.sub(r"(?is)<pre[^>]*>.*?</pre\s*>", lambda m: m.group().replace("\n", "<br>"), b)
    b = re.sub(r"\s*\n\s*", " ", b)  # source line breaks mean nothing in HTML; rows end at </tr>
    # inside tables, paragraph and line breaks sit within cells: keep each <tr> on one line
    b = re.sub(r"(?is)<table.*?</table>",
               lambda m: re.sub(r"(?i)<br\s*/?>|</p\s*>|</div\s*>", " ", m.group()), b)
    b = re.sub(r"(?i)</t[dh]\s*>", "   ", b)
    b = re.sub(r"(?i)<br\s*/?>|</tr\s*>|</p\s*>|</div\s*>|</table\s*>|<table[^>]*>|</h\d>", "\n", b)
    b = re.sub(r"<[^>]+>", " ", b)
    b = html.unescape(b).replace("\xa0", " ")
    # "(" and ")" often land in their own cells: glue them back to the number
    b = re.sub(r"\(\s*([\d,\.]+)\s*\)", r"(\1)", b)
    b = re.sub(r"\$\s+", "$", b)
    return b


# ---------------------------------------------------------------- EX-27

INCOME_FIELDS = ("net_income", "pretax_income", "interest_expense")
CREDIT_TAGS = ("CURRENT-LIABILITIES", "BONDS", "PREFERRED-MANDATORY", "PREFERRED", "COMMON", "OTHER-SE",
               "TOTAL-LIABILITY-AND-EQUITY")


def parse_ex27(txt: str) -> dict[int, dict[str, Value]]:
    """Every EX-27 schedule in the filing, keyed by fiscal year of its PERIOD-END.

    A schedule may hold several periods side by side (Dynegy 1995-1999: this year and the
    last), one column each. Some filers enter credits as negatives (liabilities, equity,
    revenue in parentheses); a negative TOTAL-LIABILITY-AND-EQUITY marks that convention.
    """
    out: dict[int, dict[str, Value]] = {}
    for typ, body in split_documents(txt):
        if not typ.startswith("EX-27"):
            continue
        cells = {t: v.split() for t, v in re.findall(r"<([A-Z0-9&\-]+)>\s+([^\n<]+)", body)}
        given = "MULTIPLIER" in cells
        mult = (_num(cells["MULTIPLIER"][0]) if given else None) or 1.0
        for k, pe_txt in enumerate(cells.get("PERIOD-END", [])):
            def cell(tag):
                c = cells.get(tag, [])
                return _num(c[k]) if k < len(c) else None
            ptype = cells.get("PERIOD-TYPE", [])
            if k < len(ptype) and ptype[k].upper() not in ("YEAR", "12-MOS"):
                continue  # skip quarterly schedules sometimes attached to 10-Ks
            pe = re.match(r"([A-Z]{3})-(\d{2})-(\d{4})", pe_txt)
            if not pe:
                continue
            fy = fiscal_year(int(pe.group(3)), MONTHS[pe.group(1)])
            credit_negative = (cell("TOTAL-LIABILITY-AND-EQUITY") or 0) < 0
            # a multi-column schedule is nonstandard (Micron's rounds to millions and leaves
            # debt out of BONDS): its values only fill what the statement text lacks
            src = "ex27" if len(cells["PERIOD-END"]) == 1 else "ex27-multi"
            vals: dict[str, Value] = {}
            for tag, field in EX27_MAP.items():
                v = cell(tag)
                if v is None:
                    continue
                if credit_negative and field in INCOME_FIELDS:
                    continue  # income lines follow no one sign rule there (Dynegy 1997 vs 1998)
                if credit_negative and (tag in CREDIT_TAGS or field == "revenue"):
                    v = -v
                vals.setdefault(field, Value(v * mult, src, tag + (" (credit sign)" if credit_negative else "")))
            eq = [cell(t) for t in EX27_EQUITY if t in cells]
            if eq and all(x is not None for x in eq):
                sign = -1 if credit_negative else 1
                vals["equity"] = Value(sign * sum(eq) * mult, src, "+".join(EX27_EQUITY))
                tle = cell("TOTAL-LIABILITY-AND-EQUITY")
                if tle is not None:
                    vals["total_liabilities"] = Value(
                        sign * tle * mult - vals["equity"].value, src, "TOTAL-LIABILITY-AND-EQUITY - equity")
            if "accum_depr" in vals:  # sign varies by filer; store as a positive amount
                vals["accum_depr"].value = abs(vals["accum_depr"].value)
            # the brief's WorldCom check: keep the multiplier for the report
            vals["_multiplier"] = Value(mult, "ex27", "MULTIPLIER" if given else "MULTIPLIER missing")
            # combined filings (a parent and its subsidiaries) carry one schedule per
            # registrant for the same period: keep the largest, which is the consolidated parent
            prev = out.get(fy)
            ta = vals.get("total_assets").value if "total_assets" in vals else 0
            if prev is None or ta > (prev["total_assets"].value if "total_assets" in prev else 0):
                out[fy] = vals
    return out


# ---------------------------------------------------------------- statements

NUM_TOKEN = re.compile(r"\(?-?[\d,]*\d(?:\.\d+)?\)?|-{1,3}|—|–")
BARE_YEAR = re.compile(r"(19|20)\d\d")


def _split_tail(line: str) -> tuple[str, list[str]] | None:
    """Split a statement line into its label and the numbers at its right end.

    A right-to-left token scan instead of one big regex: the regex version backtracked
    exponentially on long HTML-derived lines.
    """
    toks = [(m.start(), m.group()) for m in re.finditer(r"\S+", line)]
    nums: list[str] = []
    cut = len(line)
    for k in range(len(toks) - 1, -1, -1):
        start, t = toks[k]
        if t == "$":
            cut = start
            continue
        core = t.lstrip("$").rstrip("$")
        if core.startswith("(") and core[1:2] == "$":
            core = "(" + core[2:]
        if not NUM_TOKEN.fullmatch(core):
            break
        if k == 0 and BARE_YEAR.fullmatch(core):
            break  # a leading year ("2001   $534") is the row label
        nums.append(core)
        cut = start
    if not nums:
        return None
    return line[:cut], nums[::-1]


class _Tail:
    def search(self, line: str) -> bool:
        return _split_tail(line) is not None


NUM_TAIL = _Tail()
YEAR = re.compile(r"\b(19[89]\d|20[0-2]\d)\b")

SECTIONS = {
    "cf": r"(STATEMENTS?\s+OF\s+(CONSOLIDATED\s+)?CASH\s+FLOWS?|CASH\s+FLOWS?\s+STATEMENTS?)",
    "bs": r"(BALANCE\s+SHEETS?|STATEMENTS?\s+OF\s+(CONSOLIDATED\s+)?FINANCIAL\s+(POSITION|CONDITION))",
    "is": r"(STATEMENTS?\s+OF\s+(CONSOLIDATED\s+)?(OPERATIONS|INCOME|EARNINGS|(INCOME|OPERATIONS)\s+AND\s+COMPREHENSIVE)|INCOME\s+STATEMENTS?)",
}
SECTION_PROOF = {  # a real statement (not a table of contents) has one of these nearby
    "cf": r"operating activities|investing activities|investment activities|provided by|capital spending|^\W*operations\W*$|capital expenditures"
          r"|cash flows? from (operations|investing)|construction expenditures",  # Allegheny Energy
    "bs": r"total (current )?(assets|liabilities)|total liabilities",
    "is": r"net \(?(income|loss|earnings)",
}
# a heading line that proves a statement on its own (NGC's balance sheet labels no totals)
SECTION_PROOF_HEADING = {"bs": r"^\W*current liabilities:?\W*$"}

# label regexes, tried in order; the first matching line wins within a section
# construction in progress (decision 2026-12-06: kept in gross PP&E and also stored apart)
# a bare "under construction" row is the tail of a wrapped "Property ..., including $X under
# construction" whose value is gross PP&E (Allegheny), so a noun must come first
CIP_LABEL = (r"([\w-]+ ){0,2}(construction[- ](work[- ])?in[- ](progress|process)"
             r"|(plant|projects?|facilities) under construction)(,? (net|at cost))?\W*$")


LABELS = {
    "cf": {
        "capex": [r"capital expenditures?", r"purchases? (of|related to) property", r"additions? to (utility |electric )?(property|plant|fixed)", r"capital spending", r"property,? plant,? and equipment\W*$",
                  r"property(,? plant and equipment)? additions", r"acquisitions? of fixed assets",
                  r"purchases? of land, buildings", r"purchases? of properly,? plant",  # Genuine Parts FY2002 typo
                  r"expenditures for (property|plant|fixed)", r"acquisitions? of property", r"purchases? of (plant|equipment|fixed)",
                  r"investments? in property", r"capital additions", r"(utility )?construction expenditures",
                  r"payments? for (property|plant|capital)", r"property,? plant and equipment (additions|expenditures|purchases)",
                  r"cash paid for construction in progress"],  # Global Crossing FY1998
        "dna": [r"depreciation,? (depletion )?(and|&) amortization", r"depreciation and amortization", r"depreciation"],
        "_amort": [r"amortization(\W*$|(\s+and\s+impairment)?\s+of\s+(goodwill|(other\s+)?intangible|acquisition|acquired|purchased|cost in excess))"],
        "_ni": [r"(consolidated )?net (income|loss|earnings|\(loss\))"],  # Allegheny: "Consolidated net income"
        "ocf": [r"net cash (flows? )?(provided|used|generated|from|\(used)[\w\s\(\)]*operating activities",
                r"cash (flows? )?(provided|generated) by operat", r"net cash (provided|used)[\w\s\(\)]*operations",
                r"net operating cash", r"cash (provided|generated) (by|from) operations",
                r"total operating activities",  # P&G
                r"cash (flows? )?(provided|generated|used)[\w\s\(\)]* (by|from|in) operating activities"],  # Aquila
    },
    "bs": {
        "cip": [CIP_LABEL],
        "retained_earnings": [r"retained earnings", r"accumulated (deficit|earnings|losses)", r"(earnings|income) retained",
                              r"deficit accumulated", r"reinvested earnings", r"retained (deficit|losses)", r"^\s*deficit\b"],
        "total_assets": [r"total assets"],
        "current_assets": [r"total current assets"],
        "current_liabilities": [r"total current liabilities"],
        "equity": [r"total (common )?(stockholders?|shareholders?|share[- ]?owners?)['’]?s?\W*(\(deficit\)\W*)?(equity|investment|deficit)",
                   r"total (stockholders|shareholders)['’]? (equity|deficit) \(deficit\)",
                   r"(common )?(stockholders|shareholders|share-?owners)['’]? equity\W*$"],  # Reliant: no "total"; Aquila: "Common shareholders' equity"
        "total_liabilities": [r"total liabilities\s*$", r"total liabilities(?! and)"],
        "lt_debt": [r"long[- ]term debt", r"long[- ]term obligations", r"senior (notes|debt)",
                    r"long[- ]term financing obligations",  # El Paso 2002
                    r"long[- ]term borrowings"],  # Qwest
        "_nc_notes": [r"notes payable\W*$"],  # Zilog: its senior notes, below total current liabilities
        "_other_ltd": [r"other long[- ]term debt\W*$"],  # Mirant: next to its noncurrent notes payable
        # distressed debt (decision 2026-12-06: its own column, lt_debt stays noncurrent)
        "_lsc": [r"liabilities subject to compromise"],  # ICG FY2000-01, Global Crossing FY2002
        "_default_debt": [r"[\w\s,-]*(debt|borrowings|notes)[\w\s,-]*(in default|classified as current)\W*$"],  # McLeodUSA FY2001
        "_cur_debt": [r"current (portion|maturities) of (long[- ]term )?debt\W*$", r"notes payable\W*$",
                      r"short[- ]term debt\W*$"],  # PSINet FY2000, Zilog FY2001: all debt shown as current
        "_convert": [r"convertible (subordinated |senior )*(debt|notes|debentures)"],
        # AES: "Non-recourse debt" and "Recourse debt"; NRG: "Consolidated project-level, long-term,
        # non-recourse debt" and "Corporate level long-term, recourse debt"
        "_nonrecourse": [r"^\W*([\w\s,-]*\W)?non-?recourse debt\W*$"],
        "_recourse": [r"^\W*(?![\w\s,-]*non-?recourse)([\w\s,-]*\W)?recourse debt\W*$"],
        "_ppe_net": [r"(total )?property,? plant,? (and|&) equipment,?(\s*-+)? net", r"net property,? plant",  # "equipment -- net" (Qwest)
                     r"property and equipment,?(\s*-+)? net", r"(net )?land, buildings,? and equipment([\w\s,]*net)?\W*$",  # General Mills
                     r"property,? plant,? (and|&) equipment[\w\s,]*net of accumulated",
                     r"net (fixed assets|plant|property)", r"fixed assets,?( -)? net",
                     r"(total )?property,? plant,? (and|&) equipment\W*$"],
    },
    "is": {
        "revenue": [r"total (operating )?revenues?", r"total net revenues?", r"(net )?revenues?", r"(net )?sales",
                    r"(net )?operating revenues?"],  # Coca-Cola: "Net operating revenues"
        "operating_income": [r"operating income", r"(income|earnings) \(loss\) from operations", r"(loss|income|earnings) from operations",  # Qwest: "Earnings (loss)"
                             r"\(loss\) (income|earnings) from operations",  # LSI 2001: "(Loss)/income"
                             r"operating \(loss\) income", r"operating loss", r"(total )?operating (profit|earnings)"],
        "interest_expense": [r"interest expense", r"interest charges", r"interest and debt expense",  # El Paso
                             r"interest,? net\W*$"],  # General Mills: net interest listed with costs
        "pretax_income": [r"(income|loss|earnings)[\w\s\(\),]*before (\(?(provision|benefit|credit)\)?\s*)*((for|from) )?(income )?tax(es)?\b"],  # "tax": Level 3, TriQuint; "benefit (provision) for": Global Crossing
        # a loss firm with no income tax row reports no pretax line: its result before
        # extraordinary items is pretax (XO); taken only when the statement has no tax row
        "_before_extra": [r"(net )?(income|loss|earnings|\(loss\))[\w\s\(\),]*before (extraordinary|cumulative)"],
        # one pattern, so the first tax row wins (a later "Income tax benefit from exercise of
        # stock options" in the equity statement must not replace it)
        "_tax": [r"((income )?tax(es)?\s*\(?(expense|provision|benefit|credit)"  # "Tax benefit (provision)" (Global Crossing)
                 r"|\(?(provision|benefit|credit)\)?(\s*\(?(provision|benefit|credit)\)?)?\s*(for|from) (income )?tax"
                 r"|income taxes?\b|taxes on income)"],
        "net_income": [r"(consolidated )?net (\(loss\) )?(income|loss|earnings)"],  # Allegheny 1998: "Net (Loss) Income"
    },
}


def _units(head: str) -> float | None:
    h = head.lower()
    if re.search(r"in\s+millions|\(millions?\b|millions of dollars|\$ ?millions|dollars in millions", h):
        return 1e6
    if re.search(r"in\s+thousands|\(thousands?\b|thousands of dollars|\$ ?000|000'?s omitted|dollars in thousands|\(000", h):
        return 1e3
    return None


WRAP_END = re.compile(r"\b(and|of|or|before|by|for|from|to|in|on|less|net)\s*$", re.I)
REVENUE_HEADING = re.compile(r"^\W*(total\s+)?(net\s+)?(operating\s+)?(revenues?|sales)\W*$", re.I)
EQUITY_HEADING = re.compile(r"^\W*(common\s+)?(stockholders|shareholders|share-?owners)['’]?\s*(equity|investment|deficit)"
                            r"(\s*\(deficit\))?\W*$", re.I)


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip())


def _join_wrapped(lines: list[str]) -> list[str]:
    """Join label lines without numbers to the continuation lines (with the figures) below them."""
    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        j = i
        while (j + 1 < len(lines) and j - i < 3 and lines[j].strip() and not NUM_TAIL.search(lines[j])
               and lines[j + 1].strip()
               and (re.match(r"\s*[a-z(]", lines[j + 1])  # continuation starts lowercase
                    or WRAP_END.search(lines[j])  # "INCOME BEFORE INCOME TAXES AND" (Coca-Cola)
                    or re.match(r"\s*(before|and|net of|activities)\b", lines[j + 1], re.I)  # "... Operations / Before Income Taxes" (PepsiCo), "... operating / Activities" (J&J)
                    # a long pretax label goes on in the indented line below (Reliant)
                    or (re.search(r"before (provision for )?(income )?tax(es)?\b", lines[j], re.I)
                        and _indent(lines[j + 1]) > _indent(lines[j])))):
            j += 1
        if j > i and NUM_TAIL.search(lines[j]):
            out.append(" ".join(l.strip() for l in lines[i:j + 1]))
            i = j + 1
            continue
        out.append(ln)
        i += 1
    return out


def _row(line: str) -> tuple[str, list[float]] | None:
    sp = _split_tail(line)
    if not sp:
        return None
    label, toks = sp
    nums = [_num(t) for t in toks]
    if any(n is None for n in nums):
        return None
    # a note reference such as "(Note 6)" or "(NOTE 9)" is part of the label, not a figure
    # (also "(Notes 1 and 3)", J&J, whose last number reads as a figure)
    # and "(net of unamortized discount of $129 ...—See Note 11)", Qwest)
    if nums and re.search(r"\([^()]*\bnotes?\b[^()]*$", label, re.I) and re.fullmatch(r"\d{1,2}[a-z]?\)", toks[0], re.I):
        label, nums = f"{label}{toks[0]}", nums[1:]
    return label.strip(" .:$\t"), nums


def _sum_split_dna(lines: list[str]) -> list[str]:
    """'Depreciation and amortization:' with its parts listed below it becomes one summed row."""
    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        if re.match(r"^\W*depreciation(,|\s+and|\s+&)?[\w\s,&]*:\s*$", ln, re.I) and not _row(ln):
            parts, j = [], i + 1
            while j < len(lines) and len(parts) < 4:
                r = _row(lines[j])
                # parts sit indented under the heading (Grainger: property, "Goodwill and other
                # intangibles", capitalized software); the next item at the heading's level ends them
                if not r or not r[0] or re.search(r"change|increase|decrease|deferred|provision|gain|loss|net cash|^\W*other\b"
                                                   r"|tax|stock|write|impair", r[0], re.I) \
                        or (_indent(lines[j]) <= _indent(ln) and _indent(lines[i + 1]) > _indent(ln)):
                    break
                parts.append(r[1])
                j += 1
            n = min((len(p) for p in parts), default=0)
            if len(parts) >= 2 and n:
                sums = [sum(p[-n:][k] for p in parts) for k in range(n)]
                out.append("Depreciation and amortization (sum of parts)   " + "   ".join(f"{v:.0f}" for v in sums))
                i = j
                continue
        out.append(ln)
        i += 1
    return out


def find_sections(text: str, kind: str, span: int = 220) -> list[list[str]]:
    """All candidate statement sections of one kind, as lists of lines."""
    lines = text.splitlines()
    pat = re.compile(SECTIONS[kind], re.I)
    proof = re.compile(SECTION_PROOF[kind], re.I)
    out = []
    for i, ln in enumerate(lines):
        st = ln.strip()
        letters = re.sub(r"[^A-Za-z]", "", st)
        m = pat.search(ln)
        heading = m and (letters.isupper() or m.group().isupper()
                         # a short title in its own column: "Consolidated Statements of Earnings      Johnson &
                         # Johnson and Subsidiaries", "NEXTLINK Communications, Inc.     Consolidated Statements
                         # of Cash Flows" (XO), "(Consolidated Statements of Cash Flows" (J&J FY2002)
                         or any(len(seg) < 70 and re.match(r"\(?(consolidated\s+)?(statements?|balance)", seg, re.I)
                                for seg in re.split(r"\s{3,}", st)))
        # parent-only schedules (Schedule I, "of the registrant") are not the consolidated firm
        if heading and not re.search(r"notes? to|see accompanying|\bpage\b|consolidating|guarantor|condensed"
                                     r"|of (the )?registrant|parent company( only)?|unconsolidated", ln, re.I):
            block = lines[i: i + span]
            head_proof = re.compile(SECTION_PROOF_HEADING[kind], re.I) if kind in SECTION_PROOF_HEADING else None
            if any((proof.search(b) and NUM_TAIL.search(b)) or (head_proof and head_proof.search(b))
                   for b in _join_wrapped(block[:span])):
                out.append(block)
    return out


def _column_order(block: list[str]) -> str:
    """'desc' if the most recent year is the first column (the usual layout)."""
    for ln in block[:40]:
        ys = [int(y) for y in YEAR.findall(ln)]
        if len(ys) >= 2 and not NUM_TAIL.search(ln.replace(str(ys[0]), "")):
            return "asc" if ys[0] < ys[-1] else "desc"
        if len(ys) >= 2:
            return "asc" if ys[0] < ys[-1] else "desc"
    return "desc"


MONTH = re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2}\b", re.I)


def _caption_years(line: str) -> tuple[list[int], str] | None:
    """(column years, line without the caption) when a date caption repeats the column years."""
    ms = list(YEAR.finditer(line))
    ys = [int(m.group()) for m in ms]
    n = len(set(ys))
    if len(ys) == n or n < 2:
        return None
    head, tail = ms[:-n], ms[-n:]
    if len({int(m.group()) for m in tail}) != n or not {int(m.group()) for m in head} <= {int(m.group()) for m in tail}:
        return None
    phrase = line[:head[-1].end()]
    # one phrase: no column-width gap between the caption's years ("2001 and December 30, 2000")
    compact = all(b.start() - a.end() <= 30 and not re.search(r"\s{3}", line[a.end():b.start()])
                  for a, b in zip(head, head[1:]))
    apart = bool(re.search(r"\s{3}", line[head[-1].end():tail[0].start()]))
    if not (compact and apart and MONTH.search(phrase)):
        return None
    return [int(m.group()) for m in tail], " " * head[-1].end() + line[head[-1].end():]


def _year_header(line: str, nums: list[float]) -> bool:
    """A header row of years. One day of the month may lead it ("December 31  1997  1996")."""
    years = [1980 <= abs(n) <= 2029 for n in nums]
    if all(years):
        return True
    return (not years[0] and all(years[1:]) and 1 <= nums[0] <= 31 and len(nums) >= 3
            and bool(MONTH.search(line)))


def _ocf_subtotal(rows: list, found: dict) -> None:
    """Allegheny Energy leaves operating cash flow as an unlabeled subtotal under the
    operating rows. It is taken only when it equals their sum in some column."""
    if len(rows) < 3 or rows[-1][0]:
        return
    _, sub, _, o, n = rows[-1]
    # "Consolidated net (loss) income", "Extraordinary charge", then "Consolidated income before
    # extraordinary charge": the first two add up to the third, which starts the sum
    for k in range(len(rows) - 2, -1, -1):
        if re.search(r"income before (extraordinary|cumulative)", rows[k][0], re.I):
            rows = rows[k:]
            break
    m = len(sub)
    parts = [r[1] for r in rows[:-1] if r[0] and len(r[1]) == m]
    # a row with fewer figures than columns ("Restructuring liability  55,544  14,435") may sit
    # under any run of columns; every placing is tried, and all columns must add up
    short = [r[1] for r in rows[:-1] if r[0] and 0 < len(r[1]) < m]
    if len(parts) < 2 or m < n or len(short) > 8:
        return
    tol = (len(parts) + len(short)) * 0.5 + 0.01
    for offs in itertools.product(*[range(m - len(sr) + 1) for sr in short]):
        cols = [sum(p[k] for p in parts) for k in range(m)]
        for off, sr in zip(offs, short):
            for k, v in enumerate(sr):
                cols[off + k] += v
        if all(abs(cols[k] - sub[k]) <= tol for k in range(m)):
            found["ocf"] = (0, sub, "unlabeled subtotal of the operating rows", o, n)
            return


def parse_section(block: list[str], kind: str, fy: int, ncols: int) -> tuple[dict[int, dict[str, Value]], float | None]:
    units = _units("\n".join(block[:25]))
    order = _column_order(block)
    years = [fy - k for k in range(ncols)]
    if order == "asc":
        years = years[::-1]
    found: dict[str, tuple[int, list[float], str]] = {}
    labels = LABELS[kind]
    in_investing = False
    unlabeled: list[list[float]] = []
    # a firm leaving bankruptcy splits its last year into predecessor and successor
    # periods (ICG 2002: Jan 1-Oct 11 and Oct 12-Dec 31). For flows the two stubs add up
    # to the year; a balance sheet has no stubs.
    reorg = kind != "bs" and re.search(r"predecessor|successor|reorganized company|fresh[- ]start",
                                       "\n".join(block[:40]), re.I)
    seen_order = False
    irregular = False
    hdr_n = ncols
    joined = _join_wrapped(block)
    if kind == "cf":
        joined = _sum_split_dna(joined)
    in_equity = past_current = False
    rev_parts: list[list[float]] | None = None  # rows under a revenue heading with no numbers
    rev_total, rev_seen = None, []
    capex_parts: list[list[list[float]]] = [[]]  # runs of "Capital expenditures - <kind>" rows
    seg_capex: list[tuple[str, list[float]]] = []  # "Merchant capital expenditures" (Aquila)
    seq: list[tuple[str, list[float], bool, str, int]] = []  # rows read: label, figures, under the equity heading
    ops_start: int | None = None  # where a "Cash Flows from Operations:" heading opens the operating rows
    in_noncash = False  # below a supplemental / non-cash heading, rows are not cash flows
    for ln in joined:
        if kind == "cf" and ops_start is None and re.match(r"^\W*cash flows? from operati\w*\W*$", ln, re.I):
            ops_start = len(seq)
        if kind == "cf" and in_investing and re.search(r"supplemental|non-?cash (investing|financing)", ln, re.I) \
                and not NUM_TAIL.search(ln):
            in_noncash = True  # "Supplemental disclosure of significant non-cash investing ..." (Qwest)
        if kind == "cf" and re.search(r"investing|investment activities", ln, re.I):
            if not in_investing and ops_start is not None and "ocf" not in found:
                _ocf_subtotal(seq[ops_start:], found)
            in_investing = True
        if kind == "bs" and EQUITY_HEADING.match(ln):
            in_equity = True
        if kind == "bs" and re.match(r"^\W*total current liabilities", ln, re.I):
            past_current = True
        if kind == "is" and rev_total is None and REVENUE_HEADING.match(ln):
            rev_parts, rev_seen = [], []
        elif rev_parts is not None and not NUM_TAIL.search(ln) and re.search(r"[A-Za-z]{3}", ln) \
                and not re.search(r"<|\b(19|20)\d\d\b", ln):
            rev_parts = None  # the next heading ("Operating expenses") ends the revenue rows
            if rev_seen:
                rev_total = rev_seen[-1]
        ys = [int(y) for y in YEAR.findall(ln)]
        r = _row(ln)
        # A caption that names the years before the column headers ("Three years ended
        # December 29, 2001 ... 2001 2000 1999", Intel; "September 30, 2000 and 1999 ...
        # 2000 1999", Vitesse) repeats them without being columns. It is a caption when the
        # earlier years sit in one short date phrase with a month, apart from the columns.
        ln_h = ln
        cap = _caption_years(ln)
        if cap is not None:
            ys, ln_h = cap
            r = _row(ln_h)
        # prose that names years ("2001 and 2000; 340,502,883 shares issued", AMD) is not a header
        if len(ys) >= 2 and (r is None or _year_header(ln_h, r[1])) and not re.search(r"\d,\d{3}", r[0] if r else ""):
            # a header row of years: it sets the column order for the rows below it
            new_order = "asc" if ys[0] < ys[-1] else "desc"
            new_n = min(len(set(ys)), 5)  # the statement's own column count (some balance sheets show 3 years)
            if seen_order and (new_order != order or new_n != hdr_n) and (found or unlabeled):
                break  # a different table (the next statement, or selected data) starts here
            order, seen_order, hdr_n = new_order, True, new_n
            # a repeated year (1996 | 1995 | 1996 | 1997) means a transition-period column:
            # the columns are not one per fiscal year, so this table is not read
            irregular = len(ys) != len(set(ys)) and not reorg
            continue
        if not r or irregular or not seen_order:
            continue  # rows are read only under a header of years (quarterly tables have none)
        label, nums = r
        if nums and all(n == 0 for n in nums):
            continue  # dashes only: a heading over a breakdown, not a value
        if kind == "bs" and re.fullmatch(r"total", label, re.I):
            label = ""  # a bare "Total" (AES) is the unlabeled total of assets, or of liabilities and equity
        seq.append((label, nums, in_equity, order, hdr_n))
        if kind == "cf" and in_investing and not in_noncash:
            # Broadwing: "Capital expenditures - telephone plant" then "- other"; both are capex
            if re.match(r"^\W*capital expenditures?\s*[-–—:]\s*\w", label, re.I):
                capex_parts[-1].append(nums)
            elif capex_parts[-1]:
                capex_parts.append([])
            # Aquila FY2001-02: "Merchant capital expenditures" next to "Additions to utility plant";
            # a segment's own capital expenditures row is capex as well
            if re.match(r"^\W*(?!total\b|net\b)[a-z][\w-]* capital expenditures?\W*$", label, re.I):
                seg_capex.append((label, nums))
        if rev_parts is not None:
            # El Paso: "Operating revenues" over its parts, then their unlabeled total
            # Qwest: parts, their subtotal, more parts, then the total; the last total wins
            if label:
                rev_parts.append(nums)
            elif len(rev_parts) >= 2 and all(len(p_) == len(nums) for p_ in rev_parts) and all(
                    abs(sum(p_[k] for p_ in rev_parts) - nums[k]) <= len(rev_parts) + 0.01  # rounding: half a unit per part
                    for k in range(len(nums))):
                rev_seen.append((nums, order, hdr_n, [p_ for p_ in rev_parts]))
                rev_parts = [nums]
            else:
                rev_parts = None
                rev_total = rev_seen[-1] if rev_seen else None
        if not label:
            unlabeled.append((nums, order, hdr_n))
            continue
        # "(Loss)/ Income" (NRG) reads as "(loss) income"
        low = re.sub(r"\)\s*/\s*", ") ", label.lower())
        low = re.sub(r"(\w)\s*/\s*\(", r"\1 (", low)  # "Income/(loss)" (LSI Logic) reads as "income (loss)"
        if kind == "bs":  # "Notes payable (Notes 7 and 9)" (Mirant): the note reference is not the label
            low = re.sub(r"\s*\((see )?notes? [\w\s,&]*\)\W*$", "", low)
        for field, pats in labels.items():
            for rank, p in enumerate(pats):
                if field in found and found[field][0] <= rank:
                    break  # a better-ranked label (e.g. "Total revenues") already matched
                if re.search(r"^\W*" + p if not p.startswith("^") else p, low):
                    if field == "capex" and in_noncash:
                        continue  # "Accrued capital expenditures", "... financed with equipment credit facility"
                    if field == "capex" and not in_investing and "capital expenditure" not in low:
                        continue
                    if field == "capex" and re.search(r"\bin (business )?acquisitions\b|businesses acquired", low):
                        continue  # Orion Power: plants bought "in acquisitions", next to its own capex row
                    if field in ("dna", "_amort") and in_investing:
                        continue
                    if field == "net_income" and re.search(r"\bbefore\b|continuing operations|per (common )?share", low):
                        continue  # "Net earnings before prior years' effect..." (P&G), "Net loss from continuing operations" (Level 3)
                    if field == "revenue" and re.search(r"cost|expense|deferred|unearned|marketing|administrative|of (business|subsidiar|assets|investment|stock|shares|marketable|propert)|proceeds|gain|loss", low):
                        continue
                    if field == "_cur_debt" and past_current:
                        continue
                    if field in ("_nc_notes", "_nonrecourse", "_recourse") and not past_current:
                        continue  # notes payable or recourse debt among current liabilities are short-term (NRG 2001)
                    if field == "lt_debt" and re.search(r"current (portion|maturities)\s*$|due within|classified as current|in default", low) and not re.search(r"less|net of|exclud", low):
                        continue
                    found[field] = (rank, nums, label, order, hdr_n)
                    break
    if kind == "bs" and "total_assets" not in found:
        # some balance sheets leave the total-assets row unlabeled; it is the row that
        # repeats as the unlabeled total of liabilities and equity
        for i, (a, o, n) in enumerate(unlabeled):
            if len(a) >= n and any(a == b for b, _, _ in unlabeled[i + 1:]):
                found["total_assets"] = (0, a, "unlabeled total (= liabilities + equity)", o, n)
                break
    if kind == "cf" and "capex" in found and seg_capex and found["capex"][2] not in [l for l, _ in seg_capex]:
        base = found["capex"]
        segs = [n for _, n in seg_capex if len(n) == len(base[1])]
        if segs:
            found["capex"] = (base[0], [sum(c) for c in zip(base[1], *segs)],
                              f"{base[2]} + " + " + ".join(l for l, n in seg_capex if len(n) == len(base[1])),
                              base[3], base[4])
    runs = [r_ for r_ in capex_parts if len(r_) >= 2 and len({len(x) for x in r_}) == 1]
    if kind == "cf" and len(runs) == 1:
        found["capex"] = (-1, [sum(c) for c in zip(*runs[0])],
                          f"Capital expenditures (sum of {len(runs[0])} rows by kind)", order, hdr_n)
    if rev_total is None and rev_seen:
        rev_total = rev_seen[-1]
    if rev_total and ("revenue" not in found or found["revenue"][1] in rev_total[3]):
        # the parts' total beats no revenue row, or a revenue label that is one of the parts
        found["revenue"] = (0, rev_total[0], "unlabeled total of the rows under the revenue heading",
                            rev_total[1], rev_total[2])
    if kind == "bs" and "equity" not in found and "total_assets" in found:
        # equity left as an unlabeled subtotal under its heading (Coca-Cola, McLeodUSA): the
        # last unlabeled row of the equity section, directly above the total of liabilities
        # and equity (unlabeled, or "Total liabilities and share-owners' equity")
        ta = found["total_assets"][1]
        for k in range(len(seq) - 1, 0, -1):
            lab, nums, _, _, _ = seq[k]
            plab, pnums, peq, po, pn = seq[k - 1]
            if (not lab or re.match(r"total liabilities and", lab, re.I)) and nums == ta and not plab and peq and pnums != ta \
                    and all(abs(e) < abs(t) for e, t in zip(pnums, ta)):
                found["equity"] = (0, pnums, "unlabeled subtotal under the equity heading", po, pn)
                break
    out: dict[int, dict[str, Value]] = {}
    for field, (_, nums, label, order, ncols) in found.items():
        if reorg and len(nums) == ncols + 1:
            nums = nums[:-2] + [nums[-2] + nums[-1]] if order == "asc" else [nums[0] + nums[1]] + nums[2:]
            label = f"{label} (predecessor + successor periods)"
        years = [fy - k for k in range(ncols)]
        if order == "asc":
            years = years[::-1]
        if len(nums) < ncols:
            if len(nums) != 1:
                continue
            nums = nums + [None] * (ncols - 1) if order == "desc" else [None] * (ncols - 1) + nums
        if len(nums) > ncols:
            continue  # more figures than years: a stub period (e.g. pre/post reorganization) is in the row
        for y, v in zip(years, nums):
            if v is None:
                continue
            if field == "capex" or (field == "interest_expense" and not re.search(r"^\W*interest,? net", label, re.I)):
                v = abs(v)  # shown as outflows/negatives by most filers; "Interest, net" keeps its sign
            if field == "retained_earnings" and v > 0 and re.search(r"deficit|losses", label, re.I) \
                    and not re.search(r"retained earnings|earnings \(|\(deficit\)", label, re.I):
                v = -v  # "Accumulated deficit  1,234" is a negative balance
            out.setdefault(y, {})[field] = Value(v, "text", label[:60])
    # a first column "March 10, 1998 (inception) to December 31, 1998" (Orion Power) is a
    # partial period, not a fiscal year: its flows are dropped, as stub columns are
    if kind in ("is", "cf") and out and any(re.search(r"\(inception\)|inception\)?\s+(to|through)\b", ln, re.I)
                                            for ln in block[:15]):
        out.pop(min(out), None)
    return out, units


def parse_ppe_gross(block: list[str], fy: int, ncols: int) -> dict[int, Value]:
    """Gross PP&E is the numeric row just above 'accumulated depreciation'.

    Only accepted when gross - accumulated = the net row below, so a wrong row is rejected.
    """
    rows = [(_row(l), l) for l in _join_wrapped(block)]
    rows = [(r, l) for r, l in rows if r and len(r[1]) >= ncols]
    order = _column_order(block)
    years = [fy - k for k in range(ncols)]
    if order == "asc":
        years = years[::-1]
    for i, ((label, nums), _) in enumerate(rows):
        if re.search(r"accumulated depreciation|less.*depreciation", label, re.I) and 0 < i < len(rows) - 1:
            gross, acc, net = rows[i - 1][0][1][-ncols:], nums[-ncols:], rows[i + 1][0][1][-ncols:]
            ok = all(abs(abs(g) - abs(a) - abs(n)) <= 0.01 * max(abs(g), 1) for g, a, n in zip(gross, acc, net))
            if ok:
                return {y: Value(abs(g), "text", "row above accumulated depreciation") for y, g in zip(years, gross)}
            # components listed around the accumulated depreciation row with no subtotal (AES
            # FY2000-02: land, generation assets, (accumulated), construction in progress, net):
            # rows k..i-1, accumulated and rows down to the net row must sum to the net row
            acc = [abs(a) for a in nums[-ncols:]]
            for j in range(i + 1, min(i + 6, len(rows))):
                if not re.search(r"\bnet\b", rows[j][0][0] or "", re.I):
                    continue
                net = rows[j][0][1][-ncols:]
                below = [sum(rows[m][0][1][-ncols:][c] for m in range(i + 1, j)) for c in range(ncols)]
                for k in range(i - 1, max(i - 9, -1), -1):
                    above = [sum(rows[m][0][1][-ncols:][c] for m in range(k, i)) for c in range(ncols)]
                    if all(abs(ab - a + b - n) <= max(1.0, 0.002 * abs(n)) for ab, a, b, n in zip(above, acc, below, net)):
                        return {y: Value(abs(n) + a, "text", "net + accumulated depreciation (components sum to net)")
                                for y, n, a in zip(years, net, acc)}
                break
            return {}
    return {}


KEY_FIELDS = {"cf": ("capex", "ocf", "dna"), "is": ("revenue", "net_income"), "bs": ("total_assets", "equity")}


def _same(a: float, b: float) -> bool:
    """Equal up to a units factor of 1, 1,000 or 1,000,000."""
    if not a or not b:
        return False
    r = abs(a / b)
    return any(abs(r / s - 1) < 0.005 for s in (1, 1e3, 1e6, 1e-3, 1e-6))


def _annual_report_doc(doc_type: str, body: str, name: str = "", primary: bool = True) -> bool:
    """The 10-K itself, its annual report exhibit (EX-13), or an exhibit filed under another
    number whose description says it is the annual report (Qwest 1999: EX-1).

    Clorox FY2001-02 files its statements as EX-99 ("Financial Highlights", "Appendix A to
    proxy"). An EX-99 counts when the 10-K and its EX-13 hold no cash flow statement
    (primary=False) and it holds an auditor's report on the registrant itself (its name
    next to "We have audited"), so an acquired firm's statements do not, nor the tracking-stock
    group statements Peter Kiewit Sons' filed next to its consolidated ones.
    """
    if doc_type.startswith("10-K") or doc_type.startswith("EX-13"):
        return True
    d = re.search(r"<DESCRIPTION>([^\n]*)", body[:2000], re.I)
    if doc_type.startswith("EX-") and d and re.search(r"annual report|\bA/R\b", d.group(1), re.I):
        return True
    if doc_type.startswith("EX-99") and name and not primary:
        for m in re.finditer(r"we\s+have\s+audited", body, re.I):
            near = re.sub(r"<[^>]*>|&nbsp;|\s+", " ", body[max(0, m.start() - 300): m.end() + 300])
            if re.search(r"\b" + re.escape(name) + r"\b", near, re.I):
                return True
    return False


def _registrant(txt: str) -> str:
    """First word of the filer's conformed name ("CLOROX CO /DE/" -> "CLOROX")."""
    m = re.search(r"COMPANY CONFORMED NAME:\s*([A-Za-z0-9&]+)", txt[:5000])
    return m.group(1) if m and len(m.group(1)) >= 3 else ""


def report_text(txt: str) -> str:
    docs = split_documents(txt)
    text = "\n".join(html_to_text(b) for t, b in docs if _annual_report_doc(t, b))
    if find_sections(text, "cf"):
        return text
    name = _registrant(txt)
    return "\n".join(html_to_text(b) for t, b in docs if _annual_report_doc(t, b, name, primary=False))


def parse_statements(txt: str, fy: int, ex27: dict | None = None) -> tuple[dict[str, dict], dict[str, float | None], dict]:
    """Unscaled text values per statement kind, the units each statement states, diagnostics.

    A 10-K can hold several statements of each kind: selected data, the registrant's own,
    and those of subsidiaries or investees. The registrant's is the one that ties out:
    its total assets or revenue match the EX-27, and its cash flow statement starts from
    the income statement's net income. Otherwise the earliest complete one wins.
    """
    text = report_text(txt)
    ref = (ex27 or {}).get(fy, {})
    per_kind: dict[str, dict] = {}
    units: dict[str, float | None] = {}
    diag = {"sections": {}, "anchored": {}}
    for kind, ncols in (("is", 3), ("bs", 2), ("cf", 3)):
        secs = find_sections(text, kind)
        diag["sections"][kind] = len(secs)
        best, best_units, best_score, best_anchor = {}, None, None, False
        for pos, blk in enumerate(secs):
            vals, u = parse_section(blk, kind, fy, ncols)
            if kind == "bs":
                for y, v in parse_ppe_gross(blk, fy, ncols).items():
                    vals.setdefault(y, {})["ppe_gross"] = v
            cur = vals.get(fy, {})
            anchor = False
            if kind in ("bs", "is"):
                a = "total_assets" if kind == "bs" else "revenue"
                anchor = a in ref and a in cur and _same(ref[a].value, cur[a].value)
            else:
                ni = per_kind.get("is", {}).get(fy, {}).get("net_income")
                anchor = bool(ni and "_ni" in cur and _same(ni.value, cur["_ni"].value))
            # combined filings (a holding company and its subsidiaries) carry several complete
            # statements; without an EX-27 to tie to, the registrant's is the largest
            size = 0.0
            if kind in ("bs", "is") and ANCHORS[kind] in cur:
                size = abs(cur[ANCHORS[kind]].value) * (u or 1.0)
            score = (anchor, sum(f in cur for f in KEY_FIELDS[kind]), bool(u), size,
                     sum(not f.startswith("_") for f in cur), -pos)  # helper rows do not count
            if best_score is None or score > best_score:
                best, best_units, best_score, best_anchor = vals, u, score, anchor
        per_kind[kind], units[kind] = best, best_units
        diag["anchored"][kind] = best_anchor
    # retained earnings shown only in the statement of shareholders' equity (Aquila)
    ni = per_kind["is"].get(fy, {}).get("net_income")
    if "retained_earnings" not in per_kind["bs"].get(fy, {}) and ni and units["is"] \
            and units["bs"] in (None, units["is"]):
        for y, v in _retained_from_equity_statement(text, fy, ni.value).items():
            per_kind["bs"].setdefault(y, {}).setdefault("retained_earnings", v)
        units["bs"] = units["bs"] or units["is"]
    return per_kind, units, diag


RE_BALANCE_END = re.compile(r"^\W*balance,?\s*((at|as of)\s+)?(the\s+)?(end of (the\s+)?(year|period)|december)", re.I)


def _retained_from_equity_statement(text: str, fy: int, ni: float) -> dict[int, Value]:
    """Year-end retained earnings from a "RETAINED EARNINGS:" block of the equity statement:
    beginning balance, net income, dividends, "BALANCE END OF YEAR". Taken only when the
    block's net income for the year equals the income statement's, so the block is the
    registrant's and in the income statement's units."""
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if not re.match(r"^\W*retained (earnings|deficit)(\s*\((deficit|earnings)\))?\W*$", ln, re.I):  # Aquila 2002: "(Deficit)"
            continue
        hdr = None
        for k in range(i - 1, max(-1, i - 121), -1):
            ys = [int(y) for y in YEAR.findall(lines[k])]
            if MONTH.search(lines[k]) or re.search(r"\d,\d{3}", lines[k]):
                continue  # prose naming dates and share counts, not the column header
            r = _row(lines[k])
            if len(ys) >= 2 and len(ys) == len(set(ys)) and (r is None or _year_header(lines[k], r[1])):
                hdr = ys
                break
        if not hdr or hdr[0] != fy and hdr[-1] != fy:
            continue
        ni_row = None
        for ln2 in _join_wrapped(lines[i + 1: i + 14]):
            r = _row(ln2)
            if not r or not r[0]:
                continue
            if re.match(r"^\W*net (income|earnings|\(loss\)|loss)", r[0], re.I):
                ni_row = r[1]
            elif RE_BALANCE_END.match(r[0]):
                if ni_row and len(r[1]) == len(hdr) == len(ni_row) and _same(ni_row[hdr.index(fy)], ni):
                    return {y: Value(v, "text", "equity statement: retained earnings balance end of year")
                            for y, v in zip(hdr, r[1])}
                break
    return {}


ANCHORS = {"bs": "total_assets", "is": "revenue"}


def _match_scale(ref: float, raw: float) -> float | None:
    if not raw:
        return None
    for s in (1.0, 1e3, 1e6, 1e9):
        if abs(ref / (raw * s) - 1) < 0.02:
            return s
    return None


def _cip(lines: list[str], lo: int, hi: int, n: int) -> list[float] | None:
    """The construction-in-progress row among lines[lo:hi] with n numbers, if any."""
    for j in range(max(lo, 0), min(hi, len(lines))):
        r = _row(lines[j])
        if r and len(r[1]) == n and re.search(r"^\W*" + CIP_LABEL, r[0].lower()):
            return r[1]
    return None


def ppe_notes(body: str) -> list[tuple[list[float], list[float], list[float], str, list[float] | None]]:
    """(gross, accumulated depreciation, net, gross label, construction in progress) for every
    table that runs gross row / "accumulated depreciation" row / net row with gross -
    accumulated = net. Construction in progress is the table's own row, above the gross row
    or below the net row, or None."""
    lines = [ln for ln in body.splitlines() if ln.strip() and not re.fullmatch(r"[\s\-=_$|]+", ln)]
    lines = _join_wrapped(lines)  # "Less accumulated depreciation and / amortization" (Williams)
    out = []
    for i, ln in enumerate(lines):
        r = _row(ln)
        if not r or not re.search(r"accumulated depreciation", r[0], re.I) or not r[1]:
            continue
        acc = [abs(x) for x in r[1]]
        up = next((_row(lines[j]) for j in range(i - 1, max(i - 3, -1), -1) if _row(lines[j])), None)
        dn = next((_row(lines[j]) for j in range(i + 1, min(i + 3, len(lines))) if _row(lines[j])), None)
        if not up or not dn or not len(up[1]) == len(acc) == len(dn[1]):
            continue
        if all(abs(g - a - n) <= max(1.0, 0.002 * abs(n)) for g, a, n in zip(up[1], acc, dn[1])):
            gi = next(j for j in range(i - 1, max(i - 3, -1), -1) if _row(lines[j]))
            cip = _cip(lines, gi - 12, gi, len(acc))
            out.append((up[1], acc, dn[1], up[0] or "row above accumulated depreciation", cip))
            # land and construction in progress often sit below the depreciated subtotal
            # (Calpine, Global Crossing, Orion Power FY2000): add rows until one equals the
            # running sum; that row is the full net, and full net + accumulated = gross cost
            run, k = list(dn[1]), i + 1
            while _row(lines[k]) is None or _row(lines[k])[1] != dn[1]:
                k += 1
            for j in range(k + 1, min(k + 8, len(lines))):
                r2 = _row(lines[j])
                if not r2 or len(r2[1]) != len(acc):
                    continue
                if j > k + 1 and all(abs(x - y) <= max(1.0, 0.002 * abs(y)) for x, y in zip(r2[1], run)):
                    out.append(([x + a for x, a in zip(r2[1], acc)], acc, r2[1],
                                "net + accumulated depreciation (land and construction below subtotal)",
                                _cip(lines, k + 1, j, len(acc))))
                    break
                run = [x + y for x, y in zip(run, r2[1])]
    # tables laid out cost / accumulated depreciation / net in columns, one block per year
    # (Level 3): the total row reads cost, (accumulated), net with cost - accumulated = net
    for i, ln in enumerate(lines):
        r = _row(ln)
        if not r or len(r[1]) != 3 or r[1][1] >= 0 or r[0] and not re.search(r"total", r[0], re.I):
            continue
        c, a, n = r[1][0], -r[1][1], r[1][2]
        if c > 0 and n > 0 and abs(c - a - n) <= max(1.0, 0.002 * n) and \
                any(re.search(r"accumulated", lines[j], re.I) and
                    re.search(r"\bcost\b", " ".join(lines[max(0, j - 1): j + 2]), re.I)
                    for j in range(max(0, i - 60), i)):
            out.append(([c], [a], [n], "cost column of cost / accumulated depreciation / net table", None))
    return out


def ppe_allowances(body: str) -> dict[int, float]:
    """Accumulated depreciation stated inside row labels of the balance sheet's property block,
    "Buildings, less allowance for depreciation (2001--$101,914; 2000--$96,714)" (Genuine Parts
    FY2000-02), summed by year over the rows above the net property line."""
    lines = body.splitlines()
    for i, ln in enumerate(lines):
        if not re.match(r"^\W*net property,? plant,? and equipment", ln.strip(), re.I):
            continue
        block = []
        for k in range(i - 1, max(i - 12, -1), -1):
            if re.match(r"^\W*property,? plant,? and equipment:?\s*$", lines[k].strip(), re.I):
                break
            block.insert(0, lines[k])
        else:
            continue
        joined = " ".join(block)
        if not re.search(r"less (allowance|accumulated depreciation)", joined, re.I):
            continue
        out: dict[int, float] = {}
        for m in re.finditer(r"\(([^()]*?(?:19|20)\d\d\s*-+\s*\$?[\d,]+[^()]*)\)", joined):
            for y, v in re.findall(r"((?:19|20)\d\d)\s*-+\s*\$?([\d,]+)", m.group(1)):
                out[int(y)] = out.get(int(y), 0.0) + float(v.replace(",", ""))
        return out
    return {}


def parse_filing(txt: str) -> dict:
    """Parse one 10-K full-submission text. Returns fiscal year, EX-27 and text values (dollars)."""
    por = period_of_report(txt)
    ex27 = parse_ex27(txt)
    if por:
        fy = fiscal_year(*por)
    elif ex27:
        fy = max(ex27)
    else:
        return {"fy": None, "ex27": {}, "text": {}, "lease": None, "diag": {"error": "no period of report"}}
    # an EX-27 without a MULTIPLIER tag is in the statements' units (Intel, for one):
    # find them by matching its raw total assets against the balance sheet text
    for y, sched in ex27.items():
        if sched["_multiplier"].detail != "MULTIPLIER missing":
            continue
        pk0, u0, _ = parse_statements(txt, y)
        m, basis = None, None
        for kind in ("bs", "is"):
            a = ANCHORS[kind]
            t = pk0[kind].get(y, {}).get(a)
            if a in sched and t and u0.get(kind):
                m = _match_scale(t.value * u0[kind], sched[a].value)
                if m:
                    basis = f"{a} matched to {kind} text"
                    break
        for f_ in [k for k in sched if not k.startswith("_")]:
            if m:
                sched[f_].value *= m
            else:
                del sched[f_]  # units unknown: drop rather than guess
        sched["_multiplier"] = Value(m or 1.0, "ex27", f"MULTIPLIER missing; {m:g} from {basis}" if m
                                     else "MULTIPLIER missing; units unknown, schedule dropped")
    per_kind, units, diag = parse_statements(txt, fy, ex27)
    scale: dict[str, float | None] = {}
    how: dict[str, str] = {}
    ref = ex27.get(fy, {})
    # a declared MULTIPLIER can be wrong (Aquila FY1997 says 1,000 for figures in millions;
    # El Paso FY1998 says 1,000,000,000). When two or more statements state the same units
    # and the EX-27 is off from them by a power of 1,000, the statements win.
    lines = [units[k] for k in ("bs", "is", "cf") if units[k]]
    if "_multiplier" in ref and len(lines) >= 2 and len(set(lines)) == 1:
        u = lines[0]
        for kind in ("bs", "is"):
            a = ANCHORS[kind]
            raw = per_kind[kind].get(fy, {}).get(a)
            if a not in ref or not raw:
                continue
            m = _match_scale(ref[a].value, raw.value)
            if m and m != u:
                f, old = u / m, ref["_multiplier"].value
                for sched in ex27.values():
                    if sched.get("_multiplier") and sched["_multiplier"].value == old:
                        for k_, v in sched.items():
                            if not k_.startswith("_"):
                                v.value *= f
                        sched["_multiplier"] = Value(old * f, "ex27", f"MULTIPLIER {old:g} contradicts "
                                                     f"statement units {u:g}; rescaled")
            break
    for kind in ("bs", "is"):
        a = ANCHORS[kind]
        raw = per_kind[kind].get(fy, {}).get(a)
        inferred = _match_scale(ref[a].value, raw.value) if (a in ref and raw) else None
        if units[kind]:
            scale[kind], how[kind] = units[kind], "units line"
            if inferred and inferred != units[kind]:
                how[kind] = f"units line disagrees with EX-27 ({units[kind]:g} vs {inferred:g}); EX-27 used"
                scale[kind] = inferred
        elif inferred:
            scale[kind], how[kind] = inferred, "matched to EX-27"
        else:
            scale[kind], how[kind] = None, "unknown"
    # cash flow statements rarely repeat an anchor; use their own units line, else the
    # income statement's, else the balance sheet's, else the EX-27 multiplier
    if units["cf"]:
        scale["cf"], how["cf"] = units["cf"], "units line"
    elif scale.get("is"):
        scale["cf"], how["cf"] = scale["is"], "income statement units"
    elif scale.get("bs"):
        scale["cf"], how["cf"] = scale["bs"], "balance sheet units"
    elif "_multiplier" in ref:
        scale["cf"], how["cf"] = ref["_multiplier"].value, "EX-27 multiplier"
    else:
        scale["cf"], how["cf"] = None, "unknown"
    # restated prior-year schedules in the same filing share its units (El Paso FY1999 tags
    # its restated FY1998 schedule 1,000,000,000)
    cur_m = ref.get("_multiplier")
    for y, sched in ex27.items():
        m_ = sched.get("_multiplier")
        if y == fy or not cur_m or not m_ or m_.value == cur_m.value or "total_assets" not in sched \
                or "total_assets" not in ref:
            continue
        raw_ratio = (sched["total_assets"].value / m_.value) / (ref["total_assets"].value / cur_m.value)
        if 1 / 3 < raw_ratio < 3:
            f = cur_m.value / m_.value
            for k_, v in sched.items():
                if not k_.startswith("_"):
                    v.value *= f
            sched["_multiplier"] = Value(cur_m.value, "ex27", f"MULTIPLIER {m_.value:g} set to the filing's {cur_m.value:g}")
    # the cash flow statement starts from net income: its units must match the income statement's
    cf_ni = per_kind["cf"].get(fy, {}).get("_ni")
    is_ni = per_kind["is"].get(fy, {}).get("net_income")
    if cf_ni and is_ni and scale.get("is"):
        m = _match_scale(is_ni.value * scale["is"], cf_ni.value)
        if m and m != scale["cf"]:
            scale["cf"], how["cf"] = m, f"net income tie-out ({how['cf']} said {scale['cf'] or 0:g})"
    text: dict[int, dict[str, Value]] = {}
    # D&A should include amortization in both eras (XBRL D&A does): when the cash flow
    # statement shows depreciation alone with amortization on its own row, add them up
    # convertible notes on their own balance sheet row (Vitesse FY2000: 720m, next to 3.6m of
    # "Long-term debt") are long-term debt too, unless the debt row is already a total
    for y, fields in per_kind["bs"].items():
        d, c = fields.get("lt_debt"), fields.get("_convert")
        if c and not re.search(r"current|due within", c.detail, re.I):
            if d is None:
                fields["lt_debt"] = Value(c.value, c.source, c.detail)
            elif not re.search(r"total|convertible|including", d.detail, re.I):
                fields["lt_debt"] = Value(d.value + c.value, d.source, f"{d.detail} + {c.detail}")
        nr, rc = fields.get("_nonrecourse"), fields.get("_recourse")
        if "lt_debt" not in fields and nr and rc:
            fields["lt_debt"] = Value(nr.value + rc.value, nr.source, f"{nr.detail} + {rc.detail}")
        nc = fields.get("_nc_notes")
        if "lt_debt" not in fields and nc:
            oth = fields.get("_other_ltd")
            fields["lt_debt"] = Value(nc.value + (oth.value if oth else 0), nc.source,
                                      f"{nc.detail} (noncurrent)" + (f" + {oth.detail}" if oth else ""))
    # distressed debt: liabilities subject to compromise plus debt shown as in default or
    # classified as current; failing labels, a year with no long-term debt whose current debt
    # is at least half the prior year's long-term debt (PSINet FY2000, Zilog FY2001).
    # 0 when the balance sheet shows none.
    for y, fields in per_kind["bs"].items():
        parts = [fields[k] for k in ("_lsc", "_default_debt") if k in fields]
        prev = per_kind["bs"].get(y - 1, {}).get("lt_debt")
        cur, ltd = fields.get("_cur_debt"), fields.get("lt_debt")
        if parts:
            fields["distressed_debt"] = Value(sum(p.value for p in parts), "text", " + ".join(p.detail for p in parts))
        elif cur and prev and prev.value > 0 and (ltd is None or ltd.value == 0) and cur.value >= 0.5 * prev.value \
                and not ex27.get(y, {}).get("lt_debt", Value(0.0, "", "")).value:  # Intel FY1998: debt in EX-27 BONDS
            fields["distressed_debt"] = Value(cur.value, "text", f"{cur.detail} (no long-term debt left; prior year {prev.value:g})")
        elif "total_assets" in fields:
            fields["distressed_debt"] = Value(0.0, "text", "none on the balance sheet")
        dd = fields.get("distressed_debt")
        if dd and dd.value > 0 and "lt_debt" not in fields:
            fields["lt_debt"] = Value(0.0, "text", "no noncurrent debt row; all debt is distressed")
    # a loss with no income tax row anywhere in the statement, or a dash for the year's
    # tax: the result before extraordinary items and accounting changes is pretax income
    taxed = any("_tax" in f for f in per_kind["is"].values())
    for y, fields in per_kind["is"].items():
        be, tx = fields.get("_before_extra"), fields.get("_tax")
        if "pretax_income" not in fields and be and ((not taxed and be.value < 0) or (tx and tx.value == 0)):
            fields["pretax_income"] = Value(be.value, be.source, f"{be.detail} (no income tax)")
    for y, fields in per_kind["cf"].items():
        d, a = fields.get("dna"), fields.get("_amort")
        # "Depreciation" alone, or "Depreciation and impairment of property and equipment" (Alphabet)
        if d and a and re.search(r"depreciation", d.detail, re.I) and not re.search(r"amortiz|depletion", d.detail, re.I):
            fields["dna"] = Value(d.value + a.value, d.source, f"{d.detail} + {a.detail}")
    for kind, vals in per_kind.items():
        if not scale[kind]:
            continue  # values with unknown units are dropped and reported
        for y, fields in vals.items():
            for f, v in fields.items():
                if f.startswith("_"):
                    continue
                text.setdefault(y, {})[f] = Value(v.value * scale[kind], "text", f"{kind}:{v.detail}")
    diag["scale"] = how
    # EX-27 equity is PREFERRED + COMMON + OTHER-SE, and some filers leave retained earnings
    # out of all three (Intel FY1995: OTHER-SE 0). When the filing's own balance sheet ties
    # to the EX-27 and states a different equity, the balance sheet wins.
    te = text.get(fy, {}).get("equity")
    if diag["anchored"].get("bs") and te and "equity" in ref and not math.isclose(te.value, ref["equity"].value, rel_tol=0.02):
        old = ref["equity"].value
        ref["equity"] = Value(te.value, "ex27", f"equity from balance sheet text (EX-27 sum {old:.4g})")
        if "total_liabilities" in ref:
            tle = ref["total_liabilities"].value + old
            ref["total_liabilities"] = Value(tle - te.value, "ex27", "TOTAL-LIABILITY-AND-EQUITY - balance sheet equity")
    # many filers leave EX-27 BONDS at 0 and enter their debt under other tags (Calpine 1998,
    # PSINet 1999, AMD 1996-1999): a zero yields to the balance sheet's long-term debt
    for y, e in ex27.items():
        td = text.get(y, {}).get("lt_debt")
        if "lt_debt" in e and e["lt_debt"].value == 0 and td and td.value > 0:
            del e["lt_debt"]
    # some filers enter net PP&E under the EX-27 PP&E tag (Genuine Parts FY1995-99, Cypress
    # FY1997-99, XO FY1999). When PP&E equals the balance sheet's net PP&E, gross cost comes
    # from the statements (balance sheet, else property note); failing both, PP&E + DEPRECIATION.
    net_tagged = {}
    for y, e in ex27.items():
        net = per_kind["bs"].get(y, {}).get("_ppe_net")
        bg = per_kind["bs"].get(y, {}).get("ppe_gross")
        if bg and net and math.isclose(bg.value, net.value, rel_tol=1e-6):
            continue  # the "net" row is the gross row above accumulated depreciation (Dynegy)
        if "ppe_gross" in e and e.get("accum_depr") and e["accum_depr"].value > 0 and net and scale.get("bs") \
                and math.isclose(e["ppe_gross"].value, net.value * scale["bs"], rel_tol=0.005):
            net_tagged[y] = (e.pop("ppe_gross"), e.pop("accum_depr"))
            if bg:
                text.setdefault(y, {})["ppe_gross"] = Value(bg.value * scale["bs"], "text",
                                                            "bs:row above accumulated depreciation (EX-27 PP&E held net)")
                text[y]["accum_depr"] = Value((bg.value - net.value) * scale["bs"], "text", "bs:gross - net")
    # operating lease schedule (footnote), in dollars; notes share the statements' units
    body = report_text(txt)
    # gross PP&E from the property note when the balance sheet shows only the net amount
    # (most FY2000-2002 filings, which have no EX-27). A note table is used only when its
    # net row ties to the balance sheet's net PP&E for that year.
    if scale.get("bs"):
        notes = ppe_notes(body)
        for y, fields in per_kind["bs"].items():
            net = fields.get("_ppe_net")
            if not net or not net.value or "ppe_gross" in text.get(y, {}) or "ppe_gross" in ex27.get(y, {}):
                continue
            for gross, acc, nets, label, _ in notes:
                # the note may be in other units than the balance sheet (Reliant Resources
                # FY2001: note in millions, balance sheet in thousands)
                hit = next(((k, f) for k, n in enumerate(nets) for f in (1, 1e3, 1e-3)
                            if n and abs(n * f / net.value - 1) < 0.005), None)
                if hit:
                    k, f = hit
                    text.setdefault(y, {})["ppe_gross"] = Value(gross[k] * f * scale["bs"], "text",
                                                                f"note:{label} (net ties to balance sheet)")
                    if y in net_tagged:
                        text[y]["accum_depr"] = Value(acc[k] * f * scale["bs"], "text", f"note:{label}")
                    break
        for y, fields in per_kind["bs"].items():
            net = fields.get("_ppe_net")
            if not net or not net.value or "cip" in text.get(y, {}):
                continue
            for gross, acc, nets, label, cip in notes:
                hit = next(((k, f) for k, n in enumerate(nets) for f in (1, 1e3, 1e-3)
                            if n and abs(n * f / net.value - 1) < 0.005), None)
                if hit and cip:
                    k, f = hit
                    text.setdefault(y, {})["cip"] = Value(cip[k] * f * scale["bs"], "text",
                                                          "note:construction in progress (net ties to balance sheet)")
                    break
        allow = ppe_allowances(body)
        for y, a in allow.items():
            net = per_kind["bs"].get(y, {}).get("_ppe_net")
            if net and net.value and "ppe_gross" not in text.get(y, {}) and "ppe_gross" not in ex27.get(y, {}):
                text.setdefault(y, {})["ppe_gross"] = Value((net.value + a) * scale["bs"], "text",
                                                            "bs:net + allowances for depreciation stated in row labels")
    for y, (ppe, acc) in net_tagged.items():
        if "ppe_gross" not in text.get(y, {}):
            ex27[y]["ppe_gross"] = Value(ppe.value + acc.value, "ex27",
                                         "PP&E + DEPRECIATION (PP&E tag equals balance sheet net PP&E)")
            ex27[y]["accum_depr"] = acc
    lease = parse_operating_leases(body, fy)
    if lease:
        u = lease["units"] or scale.get("bs") or scale.get("is")
        if u:
            lease = {**lease, "p": [x * u for x in lease["p"]], "later": lease["later"] * u,
                     "sum": lease["sum"] * u, "units_used": u}
        else:
            lease = None
    diag["lease"] = bool(lease)
    return {"fy": fy, "ex27": ex27, "text": text, "lease": lease, "diag": diag}


# ---------------------------------------------------------------- operating leases

LEASE_TRIGGER = re.compile(r"minimum (annual |future )?(lease|rental)s? (payments|commitments|obligations|expense)|"
                           r"future (minimum )?(lease|rental) (payments|commitments|obligations)|"
                           r"operating lease (commitments|obligations|payments)|rental commitments|"
                           r"(lease|rental) (payments|commitments|obligations) (due )?under (non-?cancell?able|operating)", re.I)
PROSE_AMT = re.compile(r"\$\s*([\d,]+(?:\.\d+)?)\s*(million|thousand|billion)?,?\s*(?:in|for|during)\s+(?:fiscal\s+)?((?:19|20)\d\d)", re.I)
PROSE_LATER = re.compile(r"\$\s*([\d,]+(?:\.\d+)?)\s*(million|thousand|billion)?,?\s*(?:in the aggregate\s+)?(?:thereafter|in later years|for years thereafter)", re.I)
WORD_UNITS = {"thousand": 1e3, "million": 1e6, "billion": 1e9, None: None}
YEAR_LABEL = re.compile(r"^\W*(fiscal\s+)?(19[89]\d|20[0-2]\d)\b")
LATER = re.compile(r"^\W*(thereafter|later years|after\s+(19|20)\d\d|subsequent|beyond|20\d\d\s*(and|-|through)\s*(thereafter|beyond|later))", re.I)


def _pick_operating(header: str, rows: list[list[float]], interest_row: bool) -> list[float] | None:
    """The operating-lease amounts per row from a table that may also hold capital leases.

    Uses the numbers, not only the header: a capital-lease column is the one an
    'imputed interest' row sits under (normally the last); a total column equals the sum
    of the other operating columns.
    """
    h = header.lower()
    n = min(len(r) for r in rows)
    rows = [r[-n:] for r in rows]
    cols = list(range(n))
    has_capital = "capital" in h or "finance lease" in h
    if has_capital and n >= 2:
        same_line = [l for l in header.lower().splitlines() if "capital" in l and "operating" in l]
        if n == 2 and same_line:
            l = same_line[0]
            cols = [0] if l.find("operating") < l.find("capital") else [1]
        elif interest_row or n >= 2:
            cols = cols[:-1]  # capital leases sit in the last column
    elif not has_capital and interest_row:
        return None  # a capital-lease-only table
    if len(cols) == 1:
        return [r[cols[0]] for r in rows]
    # several operating columns: use a total column if one adds up, else sum them
    for t in cols:
        others = [c for c in cols if c != t]
        if all(abs(r[t] - sum(r[c] for c in others)) <= 0.01 * max(abs(r[t]), 1) for r in rows):
            return [r[t] for r in rows]
    return [sum(r[c] for c in cols) for r in rows]


def parse_operating_leases(text: str, fy: int) -> dict | None:
    """Future minimum operating lease payments for fy+1..fy+5 and thereafter.

    Handles tables with years as rows and with years as columns. When a filing has several
    lease tables, the one with the largest total is kept (no double counting, may undercount).
    """
    lines = text.splitlines()
    best = None
    for i, ln in enumerate(lines):
        # the trigger phrase may wrap onto the next line and carry doubled spaces
        if not LEASE_TRIGGER.search(" ".join((ln + " " + (lines[i + 1] if i + 1 < len(lines) else "")).split())):
            continue
        ctx = " ".join(lines[max(0, i - 6): i + 4]).lower()
        if "operating" not in ctx and "rental" not in ctx:
            continue
        units = _units(" ".join(lines[i: i + 4]))
        block = _join_wrapped(lines[i + 1: i + 50])
        header: list[str] = [lines[i]]
        labels, rows = [], []
        horiz = None
        interest_row = False
        for k, ln2 in enumerate(block):
            r = _row(ln2)
            ys = [int(y) for y in YEAR.findall(ln2)]
            if len(ys) >= 4 and not rows and (r is None or all(1980 <= abs(x) <= 2029 for x in r[1])):
                horiz = (ys, bool(re.search(r"thereafter|later|beyond", ln2, re.I)))
                continue
            if r is None:
                if rows and re.search(r"[a-z]{4}", ln2) and not re.search(r"^\W*(less|total|present|amount)", ln2.strip(), re.I):
                    break
                if not rows:
                    header.append(ln2)
                continue
            label, nums = r
            if horiz:
                labels.append(label)
                rows.append(nums)
                if re.match(r"\W*total", label, re.I):
                    break
                continue
            if YEAR_LABEL.match(label) or LATER.match(label):
                labels.append(label)
                rows.append(nums)
            elif re.match(r"\W*total", label, re.I):
                labels.append("total")
                rows.append(nums)
                interest_row = any(re.search(r"interest|present value", l, re.I) for l in block[k + 1: k + 4])
                break
            elif rows:
                break
            else:
                header.append(ln2)
        if not rows:
            # prose: "... are $5.2 million in 2001, $4.8 million in 2002 ... and $20 million thereafter"
            para = " ".join(" ".join(lines[i: i + 8]).split())
            seq = re.search(r"(?:19|20)\d\d\s+(?:through|to|-)\s+((?:19|20)\d\d)(\s+and\s+thereafter)?[^$]{0,80}((?:\$\s*[\d,\.]+\s*(?:million|thousand|billion)?,?\s*(?:and\s+)?){3,7})", para, re.I)
            if seq:
                last = int(seq.group(1))
                vals = re.findall(r"\$\s*([\d,\.]+)\s*(million|thousand|billion)?", seq.group(3))
                yrs = list(range(last - len(vals) + (2 if seq.group(2) else 1), last + 1))
                nums = [float(v.replace(",", "")) for v, _ in vals]
                sched = dict(zip(yrs, nums))
                later = nums[-1] if seq.group(2) and len(nums) == len(yrs) + 1 else 0.0
                unit = next((WORD_UNITS[u.lower()] for _, u in vals if u), None)
                p = [sched.get(fy + k, 0.0) for k in range(1, 6)]
                if sum(p) > 0:
                    cand = {"p": p, "later": later, "sum": sum(p) + later, "units": unit or units,
                            "validated": False, "prose": True}
                    if best is None or (False, cand["sum"]) > (best["validated"], best["sum"]):
                        best = cand
                continue
            amts = PROSE_AMT.findall(para)
            if len(amts) >= 3:
                sched = {int(y): float(v.replace(",", "")) for v, _, y in amts}
                unit = WORD_UNITS[(amts[0][1] or None) and amts[0][1].lower()]
                lt = PROSE_LATER.search(para)
                p = [sched.get(fy + k, 0.0) for k in range(1, 6)]
                if sum(p) > 0:
                    later = float(lt.group(1).replace(",", "")) if lt else 0.0
                    cand = {"p": p, "later": later, "sum": sum(p) + later, "units": unit or units,
                            "validated": False, "prose": True}
                    if best is None or (False, cand["sum"]) > (best["validated"], best["sum"]):
                        best = cand
            continue
        if horiz:
            ys_h, has_later = horiz
            r = rows[-1]  # the total row, or the only row
            if len(r) < len(ys_h):
                continue
            sched = dict(zip(ys_h, r[: len(ys_h)]))
            later = r[len(ys_h)] if has_later and len(r) > len(ys_h) else 0.0
            total = r[len(ys_h) + has_later] if len(r) > len(ys_h) + has_later else None
        else:
            if "capital" in "\n".join(header).lower() and "operating" not in "\n".join(header).lower() \
                    and "operating" not in lines[i].lower():
                continue
            vals = _pick_operating("\n".join(header), rows, interest_row)
            if vals is None:
                continue
            sched, later, total = {}, 0.0, None
            for lab, v in zip(labels, vals):
                if lab == "total":
                    total = v
                elif YEAR_LABEL.match(lab):
                    sched[int(YEAR_LABEL.match(lab).group(2))] = v
                else:
                    later = v
        p = [abs(sched.get(fy + k, 0.0)) for k in range(1, 6)]
        if sum(p) <= 0:
            continue
        later = abs(later or 0.0)
        s_ = sum(p) + later
        valid = total is not None and abs(s_ - abs(total)) <= 0.02 * max(abs(total), 1)
        cand = {"p": p, "later": later, "sum": s_, "units": units, "validated": valid}
        if best is None or (valid, s_) > (best["validated"], best["sum"]):
            best = cand
    return best


def lease_pv(p: list[float], later: float, rate: float) -> float:
    """Present value of a lease schedule; 'thereafter' spread at the year-5 payment (Damodaran)."""
    pv = sum(x / (1 + rate) ** (k + 1) for k, x in enumerate(p))
    if later > 0:
        annual = p[-1] if p[-1] > 0 else later
        n = min(int(-(-later // annual)), 30)
        rest = later
        for k in range(n):
            pay = min(annual, rest)
            pv += pay / (1 + rate) ** (6 + k)
            rest -= pay
    return pv
