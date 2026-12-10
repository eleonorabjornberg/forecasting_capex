# AI use log

Course requirement: material prompts, what the AI generated, how it was verified, and corrections.
Tool: Claude Code (model Claude Opus 5.5), run in this repository.

## 2026-12-05: data pipeline

**Prompt (summary).** Build one command that writes `data/panel.csv` (one row per firm per fiscal year) and `reports/data_quality.md` from public SEC data: EX-27 schedules and cash flow statements in EDGAR full-submission text for the 1995-2002 boom firms, and the XBRL companyfacts API for AI firms and controls. Firm lists in `firms.yaml`; WorldCom FY1999 as a unit test; no modeling. Full brief kept in the session transcript.

**Plan stage.** Claude read the brief, fetched the WorldCom FY1999 10-K and confirmed the test values before writing code. It proposed the semiconductor, AI-application and control lists, which I approved with the plan. Points it raised: the 10-K carries three EX-27s (two restated prior years), the first "Depreciation and amortization" line is on the income statement, and EX-27 stops after mid-2001.

**Correction.** Claude's first plan said it would `git init` a new repo. The repo already existed on GitHub; I told it to clone it, commit locally only and leave pushing to me.

**Decisions, round 1 (my answers on the decision-card page, 2026-12-05).**

| Item | Decision |
|---|---|
| Broadwing | Broadwing Inc. (CIK 716133), the listed stock |
| XO / Nextlink | Join CIKs 1015126 and 1111634 into one firm |
| Dynegy | CIK 879215, the public parent |
| 360networks | Drop and log (filed 20-F) |
| Restatements | Use figures as filed; only 10-Ks up to FY2002 |
| Lease liabilities | Count finance and operating leases as debt in the AI era |
| EBIT for Altman Z'' | Pretax income + interest expense, pending a consistency review with ROIC |
| Generated outputs | I commit them myself after review |
| SEC User-Agent | Kept in a gitignored `.env` |

**Correction.** Claude's proposed boom start years mixed sources: the Telecommunications Act for telecom, judgment calls for power and semiconductors, ChatGPT's launch for AI, and my BEA scan as an alternative. I asked for one consistent rule tied to the definition of an infrastructure boom (investment rising well above trend, ahead of demand).

**Corrections found through the quality report (round 2, 2026-12-05).** Claude built the report first and then used its range checks to find parser bugs. Each was traced to the filing text and fixed in code, not by editing values:
- A regular expression for trailing numbers backtracked catastrophically and made the build take minutes per filing; replaced with a token scan.
- Intel's EX-27 has no MULTIPLIER, so its values were read as dollars (Cypress ROIC 102). The first fix assumed the statements' units, which broke General Mills, whose EX-27 is in full dollars. The final rule matches the EX-27 to the statement text.
- Aquila (FY1997) and El Paso (FY1998) declare the wrong MULTIPLIER; two agreeing statement units lines now win. McLeodUSA's cash flow units are tied to income statement net income.
- "Sales of businesses" (PepsiCo) and "Sales and marketing" (PSINet) were read as revenue; guarantor and consolidating statements (Fairchild) and parent-only schedules (AES) were picked over the consolidated ones.
- Intel tags a small segment item as DepreciationAndAmortization for 2015-2019, which made AI chips look like a 4x capex boom. D&A now takes the largest tag each year.
- Capex was missing for whole firms that call it "capital spending" or "property additions"; past-era capex gaps fell from 19% to 11%.

**Boom dating.** Following my request for one data-driven rule, Claude wrote `capex/boom_dating.py`. Its first version fitted a single break up to each group's peak; a bad 1995 value for Metromedia Fiber set the telecom peak, which showed the method could be moved by one year. The current version fits a normal / boom / normal step over the whole series. Results and the open questions they raise (semiconductors date to 1993-1997, AI chips and applications show no AI-era boom) are on the round-2 decision cards.

**Decisions, round 2 (my answers on the decision-card page, 2026-12-05).** Every card showed the numbers from the rebuilt panel.

| Item | Decision |
|---|---|
| Boom start years | Use the group-aggregate estimates from `capex/boom_dating.py` |
| Semiconductors | Use 1993, as the data dates the boom (1993-1997) |
| AI chips and applications | Add chip firms to reach three and refit. Claude resolved NVIDIA (CIK 1045810) and Texas Instruments (97476); GlobalFoundries files 20-F |
| EBIT | Pretax income + interest expense, operating income when missing, for both ROIC and the Altman input |
| Debt measure | `debt_ex_oplease` in the model; `debt_incl_oplease` as a robustness check |
| Total liabilities | Fill gaps as total assets minus equity, logged in provenance |
| Remaining gaps | Leave them; the modeling session imputes and adds missing flags |
| Allegheny Energy | Drop FY2000-02 |

Claude turned "use the estimates" into one rule in code: a group keeps its own start when its boom is significant (p < 0.10) and still running when the panel window opens; otherwise it gets the median start of its era (controls 1996 and 2021, AI applications 2021).

**Result to review.** With four firms, AI chips still date to 2011 (90% set 2011-2016; the median firm says 2016), because 2009-10 are the post-crisis low. Under the rule it keeps that start, so its `years_since_boom_start` runs 10-14 in the panel while the other AI groups run 0-4.

**Hand check against the filings.** Claude printed each value next to the statement row or EX-27 tag it came from, and I read them side by side: revenue, capex, D&A and total assets for Level 3, Qwest and McLeodUSA FY1999; Calpine FY2000, Dynegy FY1999 and AES FY1998; AMD and Micron FY1999 and Atmel FY1998; Procter & Gamble FY1998, Coca-Cola and Hershey FY1999. All match the right column. The check found one systematic problem: 49 of 345 past-era D&A values came from a cash flow row that says "Depreciation" alone, with amortization on a separate row (McLeodUSA FY1999: 105.6m against 190.7m total). AI-era D&A includes amortization, so the parser now adds the two rows; 43 values changed and 6 have no amortization row. The same check showed that Intel's EX-27 leaves retained earnings out of equity (2.6bn against 12.1bn on the balance sheet); the balance sheet now wins when the two disagree. AI-era values come straight from XBRL facts and were not hand-checked against the 10-K documents.

**Verification.** 26 tests pass, including the WorldCom FY1999 values read by hand. A rebuild from the cache makes zero network requests.

## 2026-12-05: parser hardening (round 3)

**Prompt.** "Keep building", after I squashed and pushed the branch myself. Instruction relayed from another session: Claude makes no commits in this repo and adds no Co-Authored-By lines; I commit.

**What Claude changed, and how it was checked.** After each change it rebuilt the panel and diffed every past-era field against the previous build, then read the filing rows behind the values that moved.
- Capex for Kimberly-Clark, Clorox and General Mills: headings such as "Consolidated Cash Flow Statement" and "Investment Activities" were not recognized. Past-era capex gaps fell from 11% to 6.5%.
- ICG changed its year end from September to December in 1996, and Fairchild from May to December in 1999. Their tables carry three- or seven-month columns, and both filed a 10-K for the short period. Tables whose year header repeats a year are now skipped, and a transition-period 10-K gives its balance sheet only.
- Quarterly tables with no header of years, and rows with more figures than years (pre- and post-bankruptcy stubs), are no longer read. Rows were being shifted into the wrong years: Dynegy 2000 revenue went from 8.2bn to 29.4bn, NRG 2000 net income from -2.6bn to +183m, McLeodUSA 2000 capex from 631m to 1,239m.
- "(Note 6)" in a label was read as the number -6, which dropped J&J's long-term debt.
- A header like "Year ended December 31 1997 1996 1995" was not recognized because of the 31, so Allegheny's parent statement was missed.
- **Correction against my round-1 decision.** I chose figures as filed, but the build let the latest filing win, so later 10-Ks' restated columns replaced the original ones (WorldCom 2001 total assets 33.7bn restated against 103.9bn as filed; Clorox FY1997 revenue 3.6bn after a 1999 pooling merger against 2.5bn as filed). Each year now comes from its own 10-K first. This moved the estimated telecom boom start from 1996 to 1997 (90% set 1996-1997).

**Known limits.** FY2002 rows for firms that emerged from bankruptcy (WorldCom, NRG, ICG) lose most balance sheet values, because their statements split the year into stubs. NVIDIA reports no capex tag in its 10-K XBRL for FY2013-2021, which thins the AI chips history (the panel years are complete). AI-era values are still not hand-checked against the 10-K documents (done in round 4). 29 tests pass.

## 2026-12-05: gaps and AI-era check (round 4)

**Prompt.** "do this", on the three open items from round 3: FY2002 balance sheets for WorldCom, NRG and ICG; NVIDIA capex for FY2013-2021; AI-era values not checked against the 10-K documents.

**FY2002 rows.** Claude rewrote the year-header rule so a header needs years only (or one leading day of the month next to a month name), and let a table with predecessor and successor columns add the two stubs for flows. WorldCom, NRG and ICG now have FY2002 balance sheets, flows and EBIT (WorldCom: revenue 32.2bn, total assets 26.5bn, equity -22.3bn). NRG needed two label fixes: "(Loss)/ Income" and "Stockholder's (Deficit)/ Equity".

**Two errors found on the way, both in the past era.**
- Qwest's FY2000 10-K reports US West's history: US West was the accounting acquirer in the 2000 merger. Its 1998-1999 columns had filled Qwest's gaps (1999 capex 3.9bn and operating cash flow 4.5bn, against Qwest's own 1.9bn and -38m). A later 10-K now fills a year only if its total assets for that year are within half of the year's own 10-K, and a flagged filing is not used for earlier years either. Revenue is no test, because netting energy trading revenue in 2002 (EITF 02-3) cut Mirant's and Dynegy's restated revenue with no change of firm. The rule changed Qwest 1998-1999 and El Paso 2000 (the Coastal pooling); the other flags are for years their own 10-K already covered. Qwest's own FY1999 statements were in an exhibit filed as EX-1, which the parser now reads.
- Intel FY2000-2002 were empty: the header "Three years ended December 29, 2001 ... 2001 2000 1999" repeats 2001 and was taken for a transition table. A caption date whose year appears again among the columns is now dropped. Intel FY2001 now reads revenue 26,539m, capex 7,309m and D&A 6,469m (depreciation 4,131 plus amortization 2,338).

**NVIDIA capex and Alphabet D&A.** companyfacts has only standard us-gaap tags. NVIDIA tagged capex with its own tag for FY2012-2020, and Alphabet did the same for D&A for FY2013-2020. For AI-era years with capex or D&A missing, the build now reads the 10-K document's cash flow statement (source `text-10k`, listed in `data/provenance_history.csv` because these are history years). Each document is also checked against XBRL in the years both cover, and dropped if they disagree by more than 2%; none did. NVIDIA capex now runs from 183m (FY2012) to 1,128m (FY2020), matching the 10-K rows "Purchases related to property and equipment and intangible assets".

**AI-era check against the 10-K documents.** For 15 firms (Microsoft, Meta, CoreWeave; Constellation, Vistra, NRG; Intel, Micron, NVIDIA; Salesforce, Palantir, Snowflake; plus Oracle, Texas Instruments, Sherwin-Williams and Intuit, whose D&A moved), Claude read the FY2025 10-K's statement rows with the same text parser and compared revenue, capex, D&A, operating cash flow, total assets and equity with the panel. 204 of 209 comparable values match within 0.5%. Microsoft's, Oracle's and Texas Instruments' flows, which the parser misses, were read off the printed rows instead and match, apart from Microsoft's D&A below. The check found one systematic problem: where a firm tags depreciation alone, XBRL D&A left out the amortization of intangibles that the cash flow statement adds (Intel 10,757m against 11,706m; Oracle, Texas Instruments, Sherwin-Williams, Intuit). That is the same gap round 2 fixed for the past era, and the build now adds the amortization tag in that case.

What still differs, and why it stays:
- NRG D&A: XBRL takes the income statement's 1,406m, which includes 510m of amortized customer contract costs; the cash flow line is 896m.
- Intel equity: the panel holds parent equity (114,281m); the balance sheet's total includes noncontrolling interests (126,360m).
- Microsoft D&A: the cash flow line ("Depreciation, amortization, and other", 34,153m) carries Microsoft's own tag, so the panel uses the note figures (22.0bn depreciation plus 6.0bn amortization), rounded to $0.1bn.
- Alphabet D&A from FY2021: depreciation only, since Alphabet stopped tagging intangibles amortization.

**Result to review.** The AI-era boom starts are not stable. After the D&A corrections the group-aggregate estimate is 2018 for AI data centers (90% set 2012-2021; it was 2021 in round 3, and 2013 and 2024 at steps in between), 2016 for AI chips and 2022 for AI energy; applications and controls take the median, 2018. The median-firm fit still dates data centers to 2023 (90% set 2021-2023). The aggregate series starts in the post-2009 low and rises in steps (cloud build-out from about 2013, then 2021 on), and one square wave cannot fit both.

**Verification.** 37 tests pass. An offline rebuild makes zero network requests. Every rebuild was diffed against the previous one; all changes are listed above.

**Decision (mine): boom starts from the median firm, cutoff 0.05.** Claude reran the dating on four window starts (2009, 2011, 2013, 2015). The group aggregate moved with the window and with each D&A correction; the median-firm fit gave the same AI-era starts every time (data centers 2023, chips 2017, energy 2022). I chose the median firm for both eras, which reverses my round-2 choice of the aggregate. Past starts move by one or two years: telecom 1996, merchant power 1997, semiconductors 1994, past controls 1996. On the median firm, AI applications shows a weak 2011-2022 boom (p = 0.061), which at the old 0.10 cutoff would have given it its own 2011 start; I lowered the cutoff to 0.05 so it takes the era reference year. At 0.05, AI energy would have failed too, but only because six years cannot reach 0.05: a clean step of the same shape gets p = 0.072. I chose to let a series that short pass when its p is no higher than that clean step's (0.068 here). Resulting starts: AI chips 2017, data centers 2023, energy 2022; applications and AI controls 2022. 39 tests pass; the panel's other columns are unchanged.

## 2026-12-05: past-era gaps (round 5)

**Prompt.** "keep building".

**What Claude changed.** It ranked the remaining past-era gaps by firm, traced the largest to the filing, and rebuilt and diffed the history after each change. Every changed value is listed in the diffs; the ones that moved an existing number are below.
- Dynegy (then NGC) had no balance sheet for 1995-1998. Its EX-27 holds two years side by side and enters credits as negatives, and its balance sheet labels no totals, so neither source was read. The EX-27 parser now reads one schedule per column and flips the signs of credits when the liabilities-and-equity total is negative. It skips income lines in such schedules, because Dynegy's 1997 schedule signs profits normally and its 1998 schedule signs them as credits. A multi-column schedule only fills what the statement text lacks: Micron's rounds to millions and leaves its debt out of BONDS. A standalone CURRENT LIABILITIES heading now proves a balance sheet.
- 25 firm-years took long-term debt of 0 from an EX-27 whose BONDS tag was left at 0 while the balance sheet showed debt: AMD 1994-1999 (1,372m in 1998), PSINet 1999 (3,185m), Calpine 1998 (952m), Atmel, LSI Logic, National Semiconductor, Conexant, Amkor, Micron. The balance sheet now wins over a zero.
- Convertible notes on their own balance sheet row were left out of long-term debt: Vitesse 2000 went from 3.6m to 724m, Exodus 1999 from 776m to 1,526m; Atmel and IDT also changed.
- Vitesse's balance sheet caption "September 30, 2000 and 1999" repeated the column years and was taken for a transition table. A caption is now recognized when its years sit in one short date phrase with a month, apart from the column headers (this replaces the round-4 rule written for Intel).
- PepsiCo, Kimberly-Clark, Colgate-Palmolive, Grainger and Level 3 label operating income "Operating profit" or "Operating earnings" (PepsiCo 1999: 2,818m).
- Eleven negative interest expenses (Micron, National Semiconductor, AMD 1997 and others: net interest income in the EX-27) are now dropped like other values that cannot be true; EBIT for those years falls back to operating income.

**Result.** Past-era firm-years missing each field, before and after: long-term debt 60 to 42, operating income 93 to 64, gross PP&E 156 to 141, total assets 33 to 28, equity 48 to 42, retained earnings 48 to 41, EBIT 14 to 9. The panel gained three firm-years (Vitesse 1997-1998, ON Semiconductor 1998). Capex and D&A are unchanged, so the boom starts did not move.

**Still open.** Most remaining operating-income gaps are consumer controls that show no such subtotal (J&J, Hershey, General Mills); their EBIT comes from pretax income plus interest. PepsiCo shows only net PP&E on its balance sheet, so its gross PP&E is missing in all years. Nine firm-years keep a long-term debt of 0 from EX-27 with no debt row in the text to check against. 43 tests pass; an offline rebuild makes zero network requests.

## 2026-12-05: gross PP&E and cash flow gaps (round 6)

**Prompt.** "keep building".

**What Claude changed.**
- Gross PP&E was missing for 141 past-era firm-years, mostly FY2000-2002: without an EX-27, many balance sheets show only net PP&E, and the gross figure sits in the property note. The parser now reads note tables that run gross / accumulated depreciation / net and add up, and uses one only when its net row matches the balance sheet's net PP&E for that year within 0.5% (Hershey FY2001: 2,900.8m gross, 1,534.9m net). Calpine's notes hold several such tables and none ties to the balance sheet, so Calpine stays missing rather than taking a partial table. 77 values in 26 firms now come from notes.
- Operating cash flow labels "Total operating activities" (P&G) and "Cash provided from operating activities" (Aquila) were not recognized; P&G had none for any year (1999: 5,544m).
- Dynegy's FY1996 10-K was read from the parent-only cash flow statement ("Statements of cash flows of the registrant"): D&A 2.0m instead of 73.2m. Parent-only schedules are now excluded like condensed and consolidating statements. Claude found this through the implied-asset-life range check (911 years).
- Helper rows the parser reads but does not report no longer count toward choosing among several balance sheets in one filing; counting them switched Allegheny's 1999 balance sheet to a subsidiary's. The same fix moved Level 3's 1994 history values to the consolidated statement that its 1994 revenue already came from (capex 513m with MFS still consolidated, against 76m).

**Result.** Past-era firm-years missing gross PP&E fell from 156 (round 4) to 68, operating cash flow from 40 to 23. 44 tests pass; an offline rebuild makes zero network requests. Capex and D&A changed only for Dynegy 1996 and Level 3 1994; the boom starts did not move.

## 2026-12-05: balance sheet and EBIT gaps (round 7)

**Prompt.** "keep building".

**What Claude changed.**
- Coca-Cola and McLeodUSA leave shareholders' equity as an unlabeled subtotal under the equity heading. The parser now takes the last unlabeled row of the equity section when the row right below it is the total of liabilities and equity (Coca-Cola FY2001: 11,366m; McLeodUSA FY2001: 27.0m). Coca-Cola's revenue line "Net operating revenues" is now recognized too, so its FY2000-02 revenue and equity are filled.
- Labels that wrap onto a second line were joined only when the second line started in lowercase. They are now also joined after a line ending in "and", "of" and similar words (Coca-Cola's "INCOME BEFORE INCOME TAXES AND / CUMULATIVE EFFECT..."), before a line starting with "Before" (PepsiCo), and for a pretax label that goes on in an indented line (Reliant). PepsiCo's pretax income for FY1995-99 and Mirant's and Reliant's for FY1999-2002 come from this.
- A wrapped share-count note in AMD's FY2001 balance sheet ("2001 and 2000; 340,502,883 shares issued...") read as a header of years and stopped the table. Lines with figures like 340,502,883 in their label are no longer headers.
- AES's FY1996-2002 10-Ks carry the parent's unconsolidated balance sheet next to the consolidated one, and the parser had read the parent's for FY2000-02 (current liabilities 73m against 4,882m). Unconsolidated statements are now skipped like parent-only ones. AES's consolidated balance sheet labels its totals "Total" and splits debt into recourse and non-recourse rows; the two are added for long-term debt (FY2001: 19,586m).
- The same-entity check compared later 10-Ks with whichever value the year's own 10-K gave last, which could be a text value the selection would not use. It now uses the value the selection uses (EX-27 first).
- A "Net earnings before..." row is no longer read as net income (P&G FY1993 had read 269m before a 925m accounting charge; net income is the bottom line, -656m). This moved net income to the bottom line in 12 other firm-years, among them Coca-Cola FY2002 (3,050m after a 926m accounting charge) and XO FY2001-02.
- General Mills reports "Interest, net" with its costs; it is now read as interest expense with its sign, which completes General Mills' EBIT for FY2000-02.
- McLeodUSA's FY2001 debt in default (3,918.9m) is classified as current, so long-term debt is the 27.9m left as noncurrent, the same definition as everywhere else. The debt still counts in total liabilities.

**Result.** Past-era panel firm-years missing equity fell from 42 to 32, pretax income from 57 to 37, total liabilities from 42 to 29, total assets from 28 to 22 and EBIT from 9 to 5. 50 tests pass; an offline rebuild makes zero network requests. Capex and D&A did not change, and neither did the boom starts.

## 2026-12-05: pretax income and revenue gaps (round 8)

**Prompt.** "keep building".

**What Claude changed.**
- Pretax labels with "before income tax" in the singular (Level 3, TriQuint) and "before benefit (provision) for income taxes" (Global Crossing, Conexant, IDT, Calpine) are now recognized.
- XO, ICG, Exodus and Winstar report losses with no income tax row, so their statements have no pretax line. When a statement has no tax row at all and the result before extraordinary items is a loss, or the year's tax is a dash, that result is pretax income (XO FY2001: -2,431m). With a tax row and a figure for the year, the rule does not apply.
- Tax rows are now matched by one pattern, so the first tax row in a statement wins. Before, a better-ranked label further down ("Income tax benefit from exercise of stock options" in the equity statement) replaced the real one.
- El Paso and Qwest show revenue as an unlabeled total under a "Revenues" heading. The parser now takes that total when it equals the sum of the rows above it, allowing half a unit of rounding per row, and follows nested subtotals (Qwest FY1997: 115.3m of services, then 696.7m with construction). This filled El Paso FY1996, 2000 and 2002, Qwest FY1995 and PSINet FY2000.
- El Paso's interest line "Interest and debt expense" is now read (FY2001: 1,155m).
- El Paso FY1997 revenue changed from 10,015m to 5,638m, and interest from 344m to 238m: El Paso Energy's first 10-K (FY1998) now gives both, and as filed it beats the Sonat-pooled FY1999 restatement used before. Its pretax income (340m) already came from that statement.

**Result.** Past-era panel firm-years missing pretax income fell from 37 to 16, revenue from 17 to 12, interest expense from 35 to 31. EBIT changed in 22 firm-years that now use pretax income plus interest instead of the operating-income fallback. 53 tests pass; an offline rebuild makes zero network requests; capex, D&A and the boom starts did not change.

## 2026-12-05: statement headings, property notes and split capex (round 9)

**Prompt.** "keep building", then "keep building overnight, if anything needs me put it in the decision docket".

**What Claude changed.**
- J&J's FY1997-2002 statements were skipped. Their headings carry the company name on the same line ("Consolidated Statements of Earnings      Johnson & Johnson and Subsidiaries"), or open with a parenthesis ("(Consolidated Statements of Cash Flows"), and their cash flow labels wrap onto a capitalized second line ("Net cash flows from operating / Activities"). All three are now handled, and a statement is now proven by its joined lines. J&J's FY2001-02 capex, D&A and operating cash flow are filled (FY2002 capex 2,099m), and FY1997-98 now come from their own 10-Ks instead of later restatements (FY1997 capex 1,391m against 1,415m).
- Note references such as "(Notes 1 and 3)" are now part of the label. Before, the last number read as a figure, and the row had one figure too many and was dropped.
- Net PP&E labels "Property, plant and equipment -- net" (Qwest) and "Land, buildings and equipment at cost, net" (General Mills) are recognized, and property notes are read with wrapped labels joined ("Less accumulated depreciation and / amortization", Williams). Gross PP&E is filled for General Mills FY2000-02, Qwest FY2000-01, Williams FY2000-01, Mirant FY2002 and others; each still ties to the balance sheet's net PP&E.
- Broadwing (Cincinnati Bell) reports capex on two rows, "Capital expenditures - telephone plant" and "- other". Only the first was read. A run of such rows in the investing section is now summed (FY1997: 232.8m against 143.9m). The same filing's consolidated statements now replace the telephone subsidiary's for FY1997 D&A, operating cash flow and operating income.

**For the user (decision docket).** ICG's FY2000-01 debt sits in "liabilities subject to compromise" during its bankruptcy, so its long-term debt reads 118m and then 0. Under the current definition (noncurrent debt only) that is correct, as for McLeodUSA's FY2001 debt in default, but it understates leverage for firms in distress.

**Result.** Past-era panel firm-years missing gross PP&E fell from 68 to 53, capex and D&A from 20 to 16, operating cash flow from 23 to 19. Broadwing's capex rose in every history year (1991-97), which moves the telecom group's capex / D&A series slightly; the boom starts did not change. 58 tests pass; an offline rebuild makes zero network requests.

## 2026-12-05: net income, D&A parts and remaining cash flow gaps (round 10)

**Prompt.** "keep building overnight, if anything needs me put it in the decision docket".

**What Claude changed.**
- Net income is the statement's bottom line. Rows such as "Net loss from continuing operations" or "Net earnings before cumulative effect" are no longer read as net income. Level 3 FY2001-02 (now -4,978m and -858m), PSINet FY2000 (-4,965.1m) and General Mills 1990 (473m, which had read 2.87 from a per-share row) changed. Level 3's FY2002 cash flow statement now anchors on the corrected net income, which fills its capex (218m) and operating cash flow (-427m).
- Split D&A rows ("Depreciation and amortization:" over indented parts) now end at the first row back at the heading's level. Grainger's FY2000 D&A had included a tax benefit row (110.1m, now 106.9m), and FY2001-02 are filled.
- A statement title in its own column after the company name ("NEXTLINK Communications, Inc.     Consolidated Statements of Cash Flows") is now a heading. XO's FY1999 cash flow statement is read (capex 611.5m, D&A 108.5m, operating cash flow -358.9m), and its FY2000 long-term debt now comes from the balance sheet (4,396.6m) instead of an EX-27 that reported zero.
- Genuine Parts' FY2002 capex row has a typo in the filing ("Purchases of properly, plant and equipment"); it is now matched (64.8m).

**Checked.** The remaining zero long-term debt firm-years are firms with no bonds (RF Micro Devices, Vitesse, Zilog, Metromedia Fiber before 1998) or firms in default or bankruptcy (Global Crossing FY2002, ICG FY2001, PSINet FY2000), whose debt sits in current liabilities or in liabilities subject to compromise. The second set is on the decision docket.

**Result.** 62 tests pass; an offline rebuild makes zero network requests; the boom starts did not change.

## 2026-12-05: HTML with preformatted tables, debt rows and inception periods (round 11)

**Prompt.** Same overnight instruction as round 10.

**What Claude changed.**
- PepsiCo's FY2000-01 10-Ks are HTML, but their statements sit in `<pre>` blocks laid out by line breaks. The HTML reader joined each such table into one line, so the filings gave nothing. Line breaks inside `<pre>` are now kept. PepsiCo FY2000 now comes from its own 10-K, before the Quaker Oats pooling restated it (capex 1,067m against 1,352m restated; total assets 18,339m), as the as-filed rule wants.
- A units header in the singular ("(Thousand except par value ...)", AMD FY2002) is recognized; AMD's FY2002 balance sheet is filled (total assets 5,619m).
- Long-term debt: "Long-term borrowings" (Qwest FY2000-02, 15.4bn to 20.2bn) and a "Notes payable" row below total current liabilities (Zilog's senior notes after its 1998 buyout, 280m) are read. A note reference after other text in the parenthesis ("(net of unamortized debt discount of $129, $209 and $196, respectively, See Note 11)") stays in the label.
- Orion Power's first column, "March 10, 1998 (inception) to December 31, 1998", is a partial period, not a fiscal year, so its flows are dropped, as stub columns are. Reading it had added a firm-year with capex / D&A of 175 and moved the merchant power boom start from 1997 to 1998.
- Orion Power's capex had been read from "Purchase of property, equipment and related assets in acquisitions" (plants bought). Its own capex is the next row, "Purchase of property and equipment in operations": FY1999-2001 now 22.8m, 137.9m and 475.9m (were 1,024m, 1,975m and 26m). Rows "in acquisitions" are no longer capex. Ordinary rows such as "Acquisition of property, plant and equipment" (Calpine, Cypress) are unchanged.

**Result.** Past-era firm-years missing total assets fell from 21 to 18, long-term debt from 39 to 28, equity from 31 to 28. 67 tests pass; an offline rebuild makes zero network requests; the boom starts did not change (merchant power's 90% set for the median firm is now 1997-1999).

## 2026-12-06: utility cash flow subtotals, statements in EX-99, split debt rows and retained earnings (round 12)

**Prompt.** "keep building".

**What Claude changed.**
- Allegheny Energy leaves operating cash flow as an unlabeled subtotal under "Cash Flows from Operations:" and calls its capex "(Utility) construction expenditures". The subtotal is read when it equals the sum of the rows above it in every column; a row with fewer figures than columns is tried under each run of columns, and when an "income before extraordinary charge" row reconciles net income, the sum starts there. "Consolidated net income" and "Net (Loss) Income" are net income. The registrant's statement is chosen by its net income tie, so the subsidiaries' statements in the same combined 10-K are passed over. Allegheny FY1993-99 capex, D&A and operating cash flow are filled (FY1995: 319.1m, 256.3m, 478.4m).
- Clorox files its FY2001-02 statements as EX-99 ("Financial Highlights", "Appendix A to proxy"). An EX-99 is now read when the 10-K and its EX-13 hold no cash flow statement and the exhibit holds an auditor's report on the registrant. A first version read EX-99s in every filing and replaced Peter Kiewit Sons' 1993 consolidated figures with its tracking-stock group statements; the narrower rule leaves Level 3 unchanged. Clorox FY1999-2002 capex and cash flows are filled (FY2001 capex 192m).
- Debt rows: recourse and non-recourse debt with longer labels (NRG) count only below total current liabilities; "Notes payable (Notes 7 and 9)" plus "Other long-term debt" (Mirant FY1999-2000); "Long-term financing obligations" (El Paso FY2002). NRG FY1999 from the text (1,941.4m) matches its EX-27 exactly. NRG FY2001 now comes from its own 10-K (7,843.8m); the earlier 4,309.5m came from the FY2002 10-K, written after its default moved most of the debt to current.
- Aquila: "Common shareholders' equity" is equity (FY2000-02), and retained earnings, which Aquila shows only in its equity statement, are read from the "Balance end of year" row there when that block's net income row matches the income statement (FY1995-2002; FY2002 -1,711.5m).

**Side effects checked.** LSI Logic FY2001-02 net income is now -992.0m and -292.4m (had read 67.2m and 236.6m), and Qwest FY2000-01 is -81m and -4,023m (had read -1,037m and -5,603m); both match the reported results. AES FY1995-96 operating cash flow now comes from the FY1996 10-K (197m, 182m) under the as-filed rule. AES FY1994 capex is 10m, as filed ("Property additions").

**For the user (decision docket).** The added Allegheny Energy years (FY1993-99, when it was mainly a regulated utility) and AES FY1994 move the merchant power boom start under the decided rule from 1997 to 1999 (median firm, p = 0.049 against p_max 0.05; 90% set 1998-1999). The other starts did not change.

**Result.** Past-era firm-years missing capex fell from 13 to 6, operating cash flow from 17 to 10, net income from 10 to 2, long-term debt from 28 to 24, equity from 28 to 24, retained earnings from 36 to 25. 74 tests pass; an offline rebuild makes zero network requests.

## 2026-12-06: gross PP&E in property notes and EX-27s that hold net PP&E (round 13)

**Prompt.** "keep building".

**What Claude changed.**
- Gross PP&E was missing for 51 past-era firm-years, most of them FY2000-02 for the builders, which have no EX-27. Four more property note layouts are now read, each only when its net figure ties to the balance sheet's net PP&E:
  - land and construction in progress added below the depreciated subtotal (Calpine, Global Crossing, Orion Power, XO): gross is the full net plus accumulated depreciation, so it includes construction in progress, as EX-27 PP&E does;
  - cost, accumulated depreciation and net in columns, one block per year (Level 3 FY1999-2002);
  - a note in millions under a balance sheet in thousands (Reliant Resources FY2000-02);
  - components around the accumulated depreciation row with no subtotal (AES FY1995, FY2000-02), used when the rows sum exactly to the net row; and accumulated depreciation stated inside row labels (Genuine Parts FY2000-02).
- Eleven EX-27s put net PP&E under the PP&E tag (Genuine Parts FY1994-99, Cypress FY1997-99, TriQuint FY1999, XO FY1999, Calpine FY1998). Where PP&E equals the balance sheet's net PP&E, gross comes from the balance sheet or property note, or failing them PP&E plus DEPRECIATION. Implied asset life for Genuine Parts FY1995-99 moves from 4.6-7.0 to 9.1-11.9 years, and for Cypress FY1997-99 from 3.1-4.0 to 7.1-8.0. A first version also caught Dynegy, whose balance sheet labels its gross row "Property, plant and equipment" with no "net"; the gross row is now recognized and Dynegy is unchanged.
- As-filed side effects: El Paso FY1997 gross PP&E now comes from its FY1998 10-K (8,511m) instead of the FY1999 EX-27 restated for the Sonat pooling (10,799m); XO FY2000 from its own 10-K (3,191m, checked by hand: 2,326.7m depreciable plus 864.4m construction) instead of the FY2001 10-K (3,591m).

**Checked and left.** Cypress's FY1998 note does not foot (740.9m less 388.7m is not its 347.7m net), so it is rejected and FY1998 gross is PP&E plus DEPRECIATION (797.6m). Global Crossing FY2001 splits cost into carrying value, accumulated depreciation and an 8.6bn impairment, so no single gross figure is taken. Conexant FY2002 gross (290.7m) is below its D&A (382.9m) and is dropped by the existing check.

**For the user (decision docket).** Gross PP&E includes construction in progress, so implied asset life runs high while plants are being built (Calpine FY2000: 55 years, with 4.4bn of 7.8bn unfinished).

**Result.** Past-era firm-years missing gross PP&E fell from 51 to 26; 16 of the 26 have no balance sheet in any filing. 79 tests pass; an offline rebuild makes zero network requests; the boom starts did not change.


## 2026-12-06: decisions from rounds 11-12, distressed debt, Aquila capex and non-cash capex rows (round 14)

**Decisions, rounds 11-12 (my answers on the decision-card page, 2026-12-06).**

| Item | Decision |
|---|---|
| Debt of firms in default or bankruptcy | Keep `lt_debt` noncurrent only; add a separate `distressed_debt` column |
| FY2002 balance sheets after bankruptcy (McLeodUSA, XO) | Leave missing |
| Merchant power boom start | Accept 1999, the decided rule on the fuller data |
| Aquila capex | I asked Claude to decide ("You tell me"); its finding and choice are below |

**Prompt.** "keep building".

**What Claude changed.**
- `distressed_debt`: liabilities subject to compromise plus debt labeled as in default or classified as current; failing those labels, a year with no long-term debt whose current debt is at least half the prior year's long-term debt. 0 where the balance sheet shows none; in the AI era, the LiabilitiesSubjectToCompromise tag, else 0. Nine past-era firm-years are nonzero: WorldCom FY2002 (37.2bn), Global Crossing FY2001-02, ICG FY2000-01, McLeodUSA FY2001, PSINet FY2000, XO FY2001, Zilog FY2001. A first version flagged Intel FY1998, whose debt sits in its EX-27 rather than the balance sheet text; the test now looks at the EX-27 too. Rows labeled "in default" no longer count as `lt_debt`, so Global Crossing FY2001 (6,589m) and XO FY2001 (5,110m) move from `lt_debt` to `distressed_debt`, and their `lt_debt` is 0.
- Aquila capex, decided by Claude from the filings: the FY1999 line "Investments in non-regulated generating assets" (65.1m) is close to the Energy Merchant figure in Aquila's own capital expenditures table (61.3m), but the FY1996 10-K relabels the same line for 1995 as "Investments in independent power projects", which its project table shows are partnership stakes. The label covers equity stakes in some years and plant in others, so it is not added. The FY2001-02 10-Ks report "Merchant capital expenditures" in their own words, and a segment's capital expenditures row is now added to the main capex row: Aquila FY2001 526.0m (was 252.4m), FY2002 435.4m (was 266.9m). FY1999-2000 stay at utility plant only, as filed.
- Capex rows under a supplemental or non-cash heading are no longer read. Qwest FY1995-97 capex had come from "Capital expenditures financed with equipment credit facility" (0, 0 and 22.6m); it is now "Expenditures for property and equipment" (46.3m, 57.1m, 345.8m). Cypress FY1991 drops from 79.5m to 64.8m, leaving out a 14.7m facility bought with debt. Two first attempts were too broad: "noncash items" in operating sections and a table of contents line ("Supplemental Unaudited Financial Schedules") switched capex off for El Paso, Sherwin-Williams, ICG and McLeodUSA; the rule now applies only after the investing heading, to "supplemental" and "non-cash investing/financing" headings.

**Boom start.** Under the decided rule (median firm), the corrected Qwest capex moves the telecom start from 1996 to 1995 (p = 0.006; 1995 was already in the 90% set, 1994-1996). Following my merchant power answer (apply the rule), Claude kept the rule's result. Merchant power stays 1999.

**Result.** 81 tests pass; an offline rebuild makes zero network requests.

## Round 15: operating income labels (2026-12-06)

**Prompt.** "keep building". The card on construction in progress is still unanswered, so nothing waits on it.

**What Claude changed.** Operating income was missing for every LSI Logic year from FY1998 and every Qwest year to FY1999, because the parser did not know their labels: "Income/(loss) from operations", "(Loss)/income from operations" (LSI) and "Earnings (loss) from operations" (Qwest). It now reads them. Ten firm-years gain operating income, each checked against the filing: LSI FY1998-2002 (-125.5m, 198.2m, 289.5m, -1,005.6m, -264.8m) and Qwest FY1995-99 (-36.1m, -12.0m, 23.5m, -753.7m, 323.6m). LSI FY1998 comes from its own 10-K; its FY2000 10-K restates the year to -128.4m, which the as-filed rule ignores.

**Still open.** The other past-era operating income gaps are consumer controls with single-step income statements (Clorox, General Mills, Genuine Parts, Hershey, J&J, and Colgate to FY1999), Aquila FY1999-2002, whose utility statements show no operating subtotal, and AES FY1998 and ON Semiconductor FY1998, whose 10-Ks hold no income statement for that year. EBIT for all of them comes from pretax income plus interest.

**Result.** No other value changed and the boom starts did not move. 82 tests pass; an offline rebuild makes zero network requests.

## Round 16: construction in progress column (2026-12-06)

**Decision (my answer on the decision-card page, 2026-12-06).**

| Item | Decision |
|---|---|
| Should gross PP&E include construction in progress? | Keep it in `ppe_gross`, and also store construction in progress as its own column where filings report it (the "both" option) |

**What Claude changed.** New column `cip`, empty where the filing doesn't report it.
- Past era: the balance sheet row, or else the property note's own row from a table whose net PP&E ties to the balance sheet. The note row is looked for above the gross row, or below the net row where land and construction sit below the subtotal (Calpine).
- AI era: the ConstructionInProgressGross tag, or the utility tag PublicUtilitiesPropertyPlantAndEquipmentConstructionWorkInProgress.
- A first version read Allegheny Energy FY1995-97 CIP as the whole of gross PP&E. Its balance sheet row "Property, plant, and equipment, including $X under construction" wraps, and the last line reads "under construction". A bare "under construction" label no longer counts; it needs "plant", "projects" or "facilities" in front.
- Checked by hand: Intel FY2000 4,843m and Qwest FY1998 1,332.9m ("Network construction in progress").

**Coverage.** Past era 180 of 378 firm-years. Median share of gross PP&E: telecom 21%, merchant power 12%, semis 6%, controls 5%. The largest shares are Calpine FY2001 (52%), Qwest FY1997 (63%) and Global Crossing FY1999 (42%), all firms that were building heavily. AI era 32 of 179 firm-years. Meta, Microsoft, Amazon, Equinix, Digital Realty, CoreWeave and the chip firms report CIP only as a dimensional XBRL fact, which companyfacts leaves out. Whether to fetch those is a card on the decision page.

**Result.** No other value changed and the boom starts did not move. 83 tests pass; an offline rebuild makes zero network requests.

## Round 17: bust labels from bankruptcy petitions (2026-12-06)

**Prompt (summary).** Take the project to a finished capstone, rubric item by item. Put my decisions on the docket and derive the bust label from the data, not by choice.

**Decisions, round 17 (my answers on the decision-card page, 2026-12-06; card ids r16-*).**

| Item | Decision |
|---|---|
| Primary metric | AUC on the pooled held-out predictions of leave-one-boom-out; per-fold AUC where a fold has 3 or more positives |
| Acceptance threshold | Pooled AUC at least 0.05 above the baseline and at least 0.70, and the negative control holds (median AI application firm scores below the median AI layer 1-3 firm) |
| What changes the approach | If no model clears the threshold, ship the baseline score with the H1/H2 comparison as the main finding and report the failure |
| Baseline | Capex / D&A at year t, ranked |
| Label source | The firms' SEC filings, cross-checked against the UCLA-LoPucki database |
| Bust event and horizon | Not chosen: "this shouldn't be arbitrary, derive it from the data". Claude's derivation is below |
| CIP code | Pushed as 6186335 on data-pipeline |
| data-pipeline | Claude opens a pull request to main; I merge it |
| Presentation | Thu 17 Dec |

**Evidence for the event.** The panel's `distressed_debt` sees only 7 of 41 past builders, because several firms that failed stopped filing first (Winstar's last panel year is FY1999, Exodus FY2000). The filing histories carry each 8-K's item numbers: item 3 ("Bankruptcy or receivership") before August 2004, item 1.03 after. The item alone is not enough: Calpine has an item-3 8-K in June 2000 and W.W. Grainger, a control, one in December 1996, neither about a petition by the registrant. Default (item 2.04) exists only after 2004 and Form 15 dates are noise (Intel deregistered a debt class in 1998), so neither works for the past era. The BRD records only bankruptcy cases, and six of its cases for these firms are prepackaged or prenegotiated, so restructurings agreed with creditors went through court too. A bankruptcy petition is therefore the one event both chosen sources record, and it is the label's event.

**Evidence for the horizon.** Past builders filed at boom stage 4 to 8, while the AI firms sit at stages -2 to 4 (chips 4 to 8). Of the 15 petitions of the bust wave, H = 1 gives 12 a positive firm-year and leaves Winstar, Metromedia Fiber and Calpine with none; H = 2 leaves Metromedia Fiber and Calpine; H = 3 gives all 15 one. The wave is the petitions up to the largest gap after the last panel 10-K: the sequence runs from ICG (November 2000) to Calpine (December 2005), then nothing until Conexant (February 2013), a gap of 7.2 years. `capex/labels.py` recomputes both from the data on every build.

**What Claude built.** `capex/labels.py` and its step in the build: candidate 8-Ks from the filing histories, the 8-K text read for a petition by the registrant with its date, the BRD cases table matched by CIK, the wave, the horizon and the labels. The prediction moment is each firm-year's own 10-K filing date (the earliest filing date among its values in provenance), so a label never uses news from before the figures were public. New outputs: `data/bust_events.csv` and `reports/bust_label.md`.

**What failed on the way.**
- The first text pattern ("voluntary petition", "petition for relief") missed Winstar's and Teligent's "voluntary bankruptcy petition", so both showed as BRD only. It also took NRG's date from the 8-K filing date, because the 8-K is HTML ("May&nbsp;14, 2003"), and ICG's press release writes "Nov. 14, 2000". The pattern now covers these, and HTML is stripped first.
- The first horizon rule counted only petitions within H years of the last panel 10-K. A unit test showed the hole: with a small H, a late petition falls out of reach and the rule passes without capturing it. In such a case Calpine could have been labeled 0. The real result was the same (3 years), but the wave is now fixed before H is searched.
- Claude republished the decision page from its own card list without reading the live version first. That dropped the card on fetching dimensional CIP facts from round 16 before it was answered. It goes back on the page.

**Verification.** 16 of 17 petitions have an 8-K whose text names the registrant's petition, and every one that BRD also lists agrees within 7 days (McLeodUSA: 31 January in its 8-K, 30 January in BRD). Zilog (February 2002) is SEC only: BRD covers firms with over $100m of assets in 1980 dollars. Conexant (2013) is BRD only and outside the wave. The 8-K sentence behind each petition is printed in `reports/bust_label.md`. Labels: telecom 37 positive of 83 labeled firm-years (11 firms), merchant power 9 of 64 (3), semis 4 of 124 (1), controls 0 of 96; 11 firm-years whose 10-K came after the petition are not labeled. Only `bust_label` and `bust_label_source` changed in `data/panel.csv`; `history.csv` is identical. 91 tests pass; an offline rebuild makes zero network requests.

**CIP column, checked.** Five firm-years per era against the source: Micron FY1995 259.2m, LSI Logic FY1999 135.9m, J&J FY2002 1,609m, Sherwin-Williams FY1997 68.6m and Calpine FY1998 43.2m match the filing rows; Vistra FY2021 486m, Oracle FY2021 512m and FY2022 3,846m, Kimberly-Clark FY2022 676m and General Mills FY2022 746.7m match their XBRL facts and the fiscal-year rule.

**Reproducibility.** A fresh SEC download in a clean environment reproduces `panel.csv`, `history.csv` and both provenance files exactly. It does not reproduce the boom-dating permutation p-values: all groups draw from one random generator, and the comparisons with tied fits depend on floating-point sums, so the p-values move in the third decimal between machines and library versions. No start moves. Merchant power's median-firm p is 0.048 to 0.050 over three seeds with 20,000 permutations, against the 0.05 cutoff, so its own start (1999) rests on a p-value within one standard error of the line. The fix is in its own pull request.

## Round 18: experiments, H1 and H2 (2026-12-06)

**Prompt (summary).** "When does the actual machine learning come into my machine learning capstone?", then "keep building, start the ML".

**Decisions, round 18 (my answers on the decision-card page, 2026-12-06).**

| Item | Decision |
|---|---|
| Stakeholder (r16-stakeholder) | A credit analyst at a fixed-income investor lending to AI infrastructure builders |
| Team name and roles (r17-team) | Later |
| Construction in progress, dimensional facts (r17-cip-dims) | Fetch them from each 10-K's XBRL instance |

**What Claude built.** `docs/experiment_plan.md`, committed and pushed before any model was fitted: the folds, the metric, the feature sets, the models, the regularization grid and how a model is selected. `capex/model.py` runs it: leave-one-boom-out over telecom/fiber, merchant power and semiconductor fabs, with the controls in every training fold and never held out. Clipping, imputation and scaling are fitted on the training fold only, and the regularization strength is chosen by an inner leave-one-boom-out inside the training booms, so the held-out boom never tunes anything. `capex/similarity.py` runs the H1 and H2 tests. Outputs: `data/experiments.csv`, `data/oof_predictions.csv`, `data/ai_scores.csv`, `data/h1_h2.csv`, `reports/experiments.md` and `reports/h1_h2.md`.

**Experiment table.** 271 held-out builder firm-years, 50 positive. Pooled held-out AUC with a 90% firm-bootstrap interval:

| Model | Features | Pooled AUC | Minus baseline | Telecom AUC | Merchant AUC |
|---|---|---|---|---|---|
| B0 | capex / D&A, no fitting | 0.682 (0.556-0.800) | | 0.563 | 0.739 |
| M1 | logistic, build | 0.700 (0.608-0.789) | +0.018 (-0.089 to +0.137) | 0.565 | 0.703 |
| M2 | logistic, build + credit | 0.473 | -0.210 | 0.471 | 0.715 |
| M3 | logistic, build + credit + stage | 0.474 | -0.209 | 0.470 | 0.713 |
| M4 | boosted trees, build + credit + stage | 0.654 | -0.028 | 0.598 | 0.653 |
| M5 | M3 without asset life | 0.495 | -0.187 | 0.488 | 0.661 |

No model clears the threshold (0.70 and 0.05 above the baseline), so the selected system is the baseline, as decided in round 17. M1 reaches 0.70 but beats the baseline by only 0.018, with an interval that crosses zero. M4 also fails the negative control.

**What the failures show.**
- Within a boom the ranking is weak: in telecom, the boom with 37 positives, every model sits between 0.47 and 0.60. Much of the pooled AUC comes from the level difference between booms (45% of labeled telecom firm-years are positive against 3% in semiconductors, and their median capex / D&A is 3.14 against 1.22).
- The credit features turn the sign between booms. Trained without telecom, M2 picks C = 10 and gives the telecom busts a median score of 0.19 against 0.40 for the survivors: leverage that went with failure in merchant power did not in telecom.
- The one semiconductor failure, Zilog, ranks between the 2nd and 16th percentile of its boom under the baseline. It failed with low capex / D&A, so the baseline misses it. This is the demo failure case.
- The negative control holds for the baseline: the median AI application firm has capex / D&A of 0.46, against 1.68 for layers 1 to 3.

**H1 and H2.** An era classifier (logistic, build features, leave-one-firm-out, 200 relabelings by firm) tries to tell each AI layer from its matched past boom at the stages both occupy:

| AI layer | Past boom | Stages | Era AUC | p | Largest difference |
|---|---|---|---|---|---|
| Energy | Merchant power | -1 to 3 | 0.832 | 0.010 | implied asset life (AI shorter) |
| Chips | Semiconductor fabs | 4 to 8 | 0.764 | 0.025 | ROIC (AI higher) |
| Data centers | Telecom/fiber | 0 to 2 | 0.750 | 0.010 | ROIC (AI higher) |
| Applications (control) | All three | -1 to 3 | 0.970 | 0.005 | implied asset life |

H1 (the AI layers look like their past booms) is rejected for all three layers at these sample sizes. H2 (asset life is the main difference) holds only for energy, where the AI firms' median implied asset life is 10 years against 27; for chips and data centers the AI firms earn higher returns on capital, and dropping ROIC moves the era AUC most. The applications control separates almost perfectly, as it should. The era and the data source change together (filed 10-Ks against XBRL), so part of each difference can be the source; `reports/h1_h2.md` lists this with the other limits.

**Verification.** 97 tests pass, including that no fold trains on its held-out boom, that preparation is fitted on the training rows only, and that the C choice never sees the held-out boom.

## Round 19: scorer, failure analysis and a capex fix (2026-12-06)

**Prompt (summary).** "keep building, start the ML": the rubric items after the experiments, the repeatable workflow (5) and the failure analysis (6).

**What Claude built.**
- `capex/score.py`: `python -m capex.score --ticker X` or `--cik N`, with `--layer` for the boom stage. It runs the firm's XBRL facts through the panel's own extraction, cleaning and feature code. The cleaning steps moved out of `build()` into `build.clean()` so the build and the scorer share one copy. Offline, the scorer reproduces all 1,790 feature values of the 36 AI-era panel firms; a live run on Broadcom, outside the panel, takes 2 requests.
- `capex/failure.py` and `docs/failure_analysis.md`: the error slice by bust firm and stage, features whose sign flips between booms, the era break, D&A definitions, and the boom start moved by a year. `xbrl.annual_series` gained an `as_filed` option for the era-break test; the panel still uses the latest filing.

**What failed: a capex parsing error.** The error slice listed Global Crossing as a missed bust with capex of exactly 0 in FY1997 and FY1998. Its FY1998 10-K reports "Cash paid for construction in progress and capacity available for sale" of $414.0m and $428.7m; with no label for that line, the parser took the "--" in the FY1999 10-K's comparative column. The label is now in the parser. Offline rebuild: 0 network requests; only Global Crossing's two capex values and the features built on them changed (3 panel rows, 2 history rows, 2 provenance rows); `bust_events.csv` is identical; telecom's boom start stays 1995 (median firm), its boom ratio moves from 3.07 to 3.17, and the permutation p-values move within their known noise. The data quality report now counts 20 capex / D&A values outside [0, 10] instead of 18.

**Results before and after the fix.** The experiments were rerun with the plan unchanged.

| | Before | After |
|---|---|---|
| B0 pooled AUC (90% CI) | 0.682 (0.556-0.800) | 0.722 (0.612-0.818) |
| B0 within telecom | 0.563 | 0.617 |
| M1 pooled AUC | 0.700 | 0.649 |
| M1 minus baseline | +0.018 | -0.074 |
| M4 pooled AUC | 0.654 | 0.671 |
| Data centers era AUC (p) | 0.750 (0.010) | 0.765 (0.005) |
| Applications era AUC | 0.970 | 0.975 |
| Selected system | B0 | B0 |

No model is accepted before or after. Two firm-years moving the AUC by 0.04 to 0.05 shows how little 50 positives can settle. In data centers, the funding gap (-1.26) now edges out ROIC (1.24) as the largest standardized difference. The applications control's difference in capex / D&A shrinks from -0.91 to -0.34 because Global Crossing's FY1997 ratio (10,993, a firm with almost no D&A before its cable opened) widens the past spread: standardized differences are not robust to one extreme value. The era AUCs, which clip at the 1st and 99th percentiles, barely move.

**Failure analysis, main findings.** Three of 15 bust firms are missed (Zilog, WorldCom, PSINet). Two of the three firms with the highest-ranked survivor years, Calpine and Metromedia Fiber, did file, but outside the 3-year horizon. Debt growth, working capital and the capex-revenue growth gap point in opposite directions in telecom and merchant power, which explains why the credit models fall below 0.5. Taking the first filing instead of the latest changes 4 of 178 AI-era D&A values and the H1 era AUCs by at most 0.002. Moving the boom start a year keeps the scorer's ranking for chips, data centers and applications (Spearman 0.87 to 0.97) but not for energy (0.44 to 0.56).

**Checked by Claude against the sources.** Global Crossing's cash flow statement in the FY1998 10-K (accession 0000950130-99-001869) shows the two capex values and D&A of $541k and $39k. Metromedia Fiber's FY1998 label of 0 is right: the 10-K was filed on 17 March 1999 and the petition on 20 May 2002. Two numbers in Claude's first draft of `docs/failure_analysis.md` were wrong and were corrected before commit: Global Crossing's rank (2nd percentile, not 6th) and the time from Zilog's FY1999 10-K to its petition (1.9 years, not 2.7).

**Verification.** 104 tests pass.

## Round 20: construction in progress from dimensional XBRL facts (2026-12-06)

**Prompt (summary).** "keep building, do the CIP fetch next", carrying out my docket answer on r17-cip-dims (fetch the dimensional facts).

**What Claude built.** `capex/xbrl_dims.py` reads each AI-era 10-K's XBRL instance and takes the PP&E fact whose only dimension is a construction-in-progress member of a PP&E axis. The build calls it only for FY2021-25 firm-years that companyfacts leaves without `cip`, and the latest 10-K wins, the same rule as the rest of the AI era. The scorer gets it through the same code. `DevelopmentInProcess` joined the plain `cip` tags in `config/tags.yaml`.

**What failed on the way.**
- The first pass filled 92 firm-years. Alphabet's FY2025 10-K moved to `AssetUnderConstructionMember` ("assets not yet in service") and was missed; the member pattern now covers it.
- Digital Realty has no PP&E member at all: its "Construction in progress and space held for development" line is the plain `DevelopmentInProcess` tag. It is now in the tag list. That also fills Digital Realty's history years (FY2009-20) in `history.csv`.
- Snowflake splits construction in progress into "capitalized software development costs" and "other", with no total. The first version took one of the two (FY2025: $5.0m of $22.2m). It now sums the parts when no total member exists.

**What moved.** The first, online build made 180 requests; every rebuild after that, 0. Only `cip` changed: 98 empty panel cells and 108 empty history cells were filled (the extra 10 are Digital Realty history years), and no value that existed before moved. `bust_events.csv`, the boom files and every other column are identical. AI-era coverage went from 32 to 130 of 179 firm-years. Still empty: Microsoft and Texas Instruments (no construction-in-progress tag in any form), Coca-Cola, Colgate-Palmolive, Datadog, NRG, Salesforce, W.W. Grainger and Workday (none found), CoreWeave FY2022-23 and Genuine Parts FY2021-22. `cip` is not a model feature, so the experiments and H1/H2 do not change.

**Checked by Claude against the rendered 10-K text.** Amazon FY2021 $24,895m and Intel FY2023 $43,442m ("Construction in progress"); Snowflake FY2025 $4,973k + $17,274k = $22,247k; Digital Realty FY2025 $4,976,785k ("Construction in progress and space held for development"); Alphabet FY2025 $78,592m ("Add: assets not yet in service"). Meta FY2021 $14,687m and FY2022 $25,052m were checked on the first pass.

**Verification.** 106 tests pass, including the parser on a synthetic instance: a member alone on a PP&E axis is read, a second dimension or another member is ignored, and parts without a total are summed.

## Round 21: the AI era as filed, and gross PP&E with construction in progress (2026-12-07)

**Prompt (summary).** "keep building, update DECISIONS and framing next", then "I answered the docket".

**Decisions, round 21 (my answers on the decision-card page, 2026-12-07).**

| Item | Decision |
|---|---|
| AI-era figures (r18-ai-asfiled) | Switch the AI era to as filed: one rule for both eras |
| Team name and roles (r17-team) | Still later (answer of 2026-12-06) |

Claude raised the AI-era rule while updating the framing: my round-1 rule ("Use figures as filed; only 10-Ks up to FY2002") was written for the past era, and the AI era had taken the latest filing for each year.

**What Claude changed.** The AI era now keeps, for each year, the value of the first 10-K that reports it, for the companyfacts fields and for construction in progress read from the 10-K instances. The scorer follows the same rule. The failure analysis's era-break test now runs the other way: it rebuilds the AI era from the latest filings and compares.

**What moved with the switch (offline rebuild, 0 network requests).** In `panel.csv`, 94 raw values in 30 firm-years of 14 AI-era firms, none newly empty or newly filled; 28 of them move by more than 1%. The largest are restatements being undone: J&J FY2021 revenue 78,740m (latest) to 93,775m (as filed) and FY2022 79,990m to 94,943m; Kimberly-Clark FY2023 revenue 17,146m to 20,431m and FY2024 16,805m to 20,058m; NRG FY2022 D&A 720m to 634m and FY2023 1,295m to 1,127m. In `history.csv`, 803 values in AI-era years from FY2009 on; one becomes empty (Oracle FY2009 interest expense, which only a later 10-K reports). The AI boom starts that the panel uses (median firm) do not move, so `years_since_boom_start` is unchanged; the aggregate start for data centers moves from 2018 to 2013 and is not used. Past-era values, labels and bust events are identical.

**What failed: gross PP&E without construction in progress.** Checking the moves showed Alphabet's gross PP&E falling from 201,803m (FY2023 as filed) to 199,829m (FY2024) while construction in progress rose to 50,597m. From its FY2024 10-K, Alphabet tags `PropertyPlantAndEquipmentGross` for "Property and equipment, in service" only and reports "assets not yet in service" on a line of its own, so the panel's gross PP&E left construction in progress out for that year (and for FY2023 too under the latest-filing rule). Gross PP&E now becomes net PP&E plus accumulated depreciation when that sum equals the gross tag plus construction in progress (within 0.5%). The rule also caught Digital Realty FY2021-25, whose gross tag covers operating properties only; its sum also includes land held for future development ($91m in FY2025, 0.25% of the total). Alphabet FY2024 gross PP&E goes from 199,829m to 250,426m and its implied asset life from 13.1 to 16.4 years, in line with FY2023 (16.9) and FY2025 (16.3); Digital Realty's implied asset life rises by 2.3 to 3.1 years. No firm with construction in progress from the 10-K instances shows the same gap.

**Results.** The experiments train and test on the past era only, so the experiment table is unchanged (B0 0.722, selected). The negative control still holds (AI applications' median capex / D&A 0.46, layers 1-3 1.68). H1/H2: data centers' era AUC 0.765 (p 0.005) before, 0.758 (p 0.015) now, with the asset-life difference rising from 0.20 to 0.31 standard deviations; energy, chips and applications unchanged. Read the other way, the era-break test shows the same small gap as before: 4 D&A values differ by more than 1%, no capex value, and the H1 era AUCs are equal under both rules.

**Verification.** 107 tests pass, one new for the gross PP&E rule.

## Round 22: reproducible boom-dating p-values (2026-12-07)

**Prompt (summary).** "keep building, do the boom-dating fix next", the fix promised in round 17.

**The problem.** The permutation p-values in `data/boom_starts.csv` moved in the third decimal between rebuilds and machines, while the boom starts did not. Three causes: every series drew its shuffles from one random generator in turn, so a data change in one group shifted the draws of every group after it (the Global Crossing fix in round 19 moved telecom's p this way); shuffles that fit exactly as well as the data were compared with `>=` on floating-point sums, which can fall either way on another machine; and 2,000 shuffles give a standard error of about 0.005 at the 0.05 line, where merchant power's median-firm p sits.

**What Claude changed.** Each series now draws from its own seed, fixed by its era, group and series name. A shuffle whose fit is within 1e-9 of the data's counts as a tie, and a tie counts as a hit. The test runs 20,000 shuffles. The fit is now computed for all shuffles at once from cumulative sums; it matches the original loop to 1.7e-15 on 3,000 random series, and the whole estimate takes 1.5 seconds instead of 29.

**What moved (offline rebuild, 0 network requests).** Only the p-value columns of `data/boom_starts.csv` and `reports/boom_dating.md`. Every start, end, 90% set and ratio is identical, so `panel.csv`, `history.csv`, the labels and all results are unchanged. Median-firm p-values, before and after: merchant power 0.0495 to 0.0471; AI applications 0.0555 to 0.0532 (still not significant, so it keeps its era's reference start); AI data centers 0.0150 to 0.0211; AI energy 0.0685 to 0.0662 (below its floor of 0.0676, so it keeps its own start); telecom 0.0055 to 0.0057; semiconductors 0.0090 to 0.0121.

**Checked.** The estimate is identical on a rerun and with the history rows in another order, and changing one group's data leaves every other group's p-values unchanged. Merchant power stays close to the line: over 10 other seeds its median-firm p runs from 0.0446 to 0.0499 (mean 0.0477), below 0.05 every time, but its own start (1999) rests on a p-value about 2 standard errors (0.0015 each) under the cutoff. 110 tests pass, three of them new.

## Round 23: system card and README framing (2026-12-08)

**Prompt (summary).** "keep building, do the system card next", rubric item 7.

**What Claude wrote.** `docs/system_card.md`: what the score is, the intended user and decision, the uses it does not support, how it was chosen, its performance with intervals, what H1 and H2 say about comparing AI builders with past ones, the known failures from the failure analysis, and the data permissions and use limits (SEC fair-access terms and the 8-requests-per-second client, the BRD acknowledgment, no personal data, provenance, no license file). A summary of the framing now opens the README.

**What was checked.** Every number in the card was read back from `data/experiments.csv`, `data/oof_predictions.csv`, `data/ai_scores.csv`, `reports/h1_h2.md` and `docs/failure_analysis.md`. The first draft said the semiconductor boom had "fewer than 3 bust firms" and that "the bankrupt fab builders" had low capex / D&A; `data/oof_predictions.csv` shows one, Zilog, with four positive firm-years at the 2nd to 16th percentile, and the card now says so. Two numbers left stale by round 22 were corrected: the README gave AI energy's p-value floor as 0.072 (now 0.068) and the failure analysis gave its p-value as 0.068 (now 0.066).

**Open.** The card names no maintainer and the repository has no license file; both wait on the team decision (L3).

## Round 24: contributions, license, branch cleanup (2026-12-08)

**Prompt (summary).** My answers in chat: contributions "Eleonora Björnberg, everything"; "Let's make a license file"; delete the merged branches.

**What Claude changed.** `CONTRIBUTIONS.md` records that I did all of the work. `LICENSE` is the MIT license, which Claude picked because I named none; it covers the code and documentation, and a note at its end keeps the SEC source and the BRD acknowledgment for the data. The system card now names me as maintainer and points to the license. I then confirmed that I submit solo, so the package file is `Bjornberg_Capstone_Final_Package.pdf`.

**What failed.** Deleting the eleven merged branches was refused by this environment's GitHub proxy (HTTP 403 through the API, and a dropped connection through `git push --delete`). Before trying, Claude checked that none holds work missing from main: five are ancestors of main, and the other six end in a pull-request merge commit whose tree equals the merged branch, which is in main.

## Round 25: fresh-clone reproducibility test (2026-12-08)

**Prompt (summary).** Rubric item 8, after I confirmed the solo submission.

**What Claude did.** A separate agent cloned main (9abfe23) into an empty folder and followed only the README: venv and requirements (11 s), `make data` (4 min 6 s; 764 network requests, 765 files cached), `python -m capex.build --offline` (0 requests), `capex.model` (31 s), `capex.similarity` (7 min 25 s), `capex.failure`, one offline scorer run (Meta) and `make test` (110 passed). Claude then checked its outputs again against the repository with `cmp`.

**Result.** Every file in `data/` and `reports/` is identical byte for byte, except the build date line of `reports/data_quality.md`. The principal results match: B0 pooled AUC 0.722 (0.612 to 0.818), selected; M4 0.671, failing the negative control; H1 era AUCs 0.832, 0.764 and 0.758 for energy, chips and data centers, and 0.976 for applications.

**What the README got wrong.** It said the first run downloads about 520 files; it downloads about 765 (the dimensional XBRL instances added in round 20 raised the count). It never said to activate the venv before the `python -m` commands. Both are fixed; neither blocked the run.

## Round 26: the package PDF (2026-12-08)

**Prompt (summary).** "Start on the package pdf".

**What Claude built.** `package/build.py` assembles `Bjornberg_Capstone_Final_Package.pdf` (45 pages) from the repository's own files: a two-page overview (`package/overview.md`) with a summary, two figures and a table mapping each requirement of the final-phase guide to a chapter; then the framing, README, experiment plan, experiment table, H1/H2 report, failure analysis, system card, contribution statement and this log as chapters; and the bust label, boom dating and failure analysis tables as appendices. It renders with pandoc and Chromium and also writes the Blackboard submission text (`package/submission_text.md`). The cover prints the commit and tag the PDF was built from, and warns if the working tree has uncommitted changes.

**What failed and was fixed.** The first render put the contents before the overview and clipped the 15-column experiment table, which made Chromium shrink every page to fit; the chapters are now wrapped so that table alone is set smaller. Figure 1 first printed M1's AUC as 0.648 where the report says 0.649 (0.6485 rounded half to even); the figure now rounds half up, as the reports do.

**A stale sentence found on the way.** The "Limits" section of `reports/h1_h2.md` still said AI-era values "can carry later restatements", which stopped being true in round 21. The sentence in `capex/similarity.py` now says the AI era is also as filed, and a rerun of `python -m capex.similarity` reproduced the corrected report and `data/h1_h2.csv` byte for byte.

**Open.** The tag name in the submission text is v1.0, Claude's suggestion; I create the tag. The PDF is rebuilt from the tagged commit so its cover names it.

## Round 27: Giovanni Pellegrino (2026-12-10)

This round is Giovanni Pellegrino's; the rounds above are Eleonora Björnberg's. He chose the evaluation role himself and used Claude (Claude Code) to check the code for mistakes.

**What Claude did.** It reran the pipeline from a clean clone, following only the README on Python 3.14, and found two portability bugs, now fixed: the paragraph `capex/boom_dating.py` takes from a docstring (Python 3.13+ strips its indentation) and an unstable sort on tied rows in `capex/failure.py`. It drafted `reports/evaluation_review.md` from those runs and from a comparison of `bust_label` with Giovanni's own bust panel (also built with Claude), and updated the package files for the team submission.

**What was checked.** After the fixes, a rebuild reproduces every output byte for byte apart from the build date and one value at the sixth significant digit, and the 110 tests pass.

## Round 28: pre-submission review (2026-12-10)

**Prompt (summary).** "What needs to change before submission? Grade it", then "Fix everything but the contribution statement".

**What Claude did.** It read the brief, the rubric audit and the package chapters, ran the 110 tests, reran `capex.model` against the committed outputs and built the PDF. It then made these changes: the "Era break" section of `docs/failure_analysis.md` still said the AI era used the latest filing (stale since round 21) and now says both eras are as filed; the busts the evaluation review found outside the panel (Enron, Genuity, Globix, Metromedia Fiber FY2000) are now listed in the system card's known failures and in a new section of Chapter 6; the README lists `capex.failure` and says what `capex.boom_dating` run alone leaves out of its report.

**What was checked.** A fresh clone of the branch on Python 3.12 passed the 110 tests, and `capex.model` and `capex.similarity` reproduced their reports and data files byte for byte. `capex.failure` stopped in that clone: its era-break section reads the XBRL facts cached by `make data`, which the clone did not have. The system card had said it runs from `data/panel.csv` alone; that sentence and the README are corrected.

**What Claude got wrong and fixed.** Its first draft of the new Chapter 6 section said Enron would be another bust the score misses, inferred from Enron's capex / revenue of 0.02. The score is capex / D&A, which nobody has computed for Enron, so that sentence was replaced with what is known. Its draft of the era-break fix said the H1 AUCs move by at most 0.002, copied from the old text; the current report shows no change at the third decimal, and the text now says that.

**Not done.** The missing busts were not added and the experiments were not rerun, so that every number in the package stays the one the reproducibility checks confirmed. The contribution statements are left to each member. The `v1.0` tag is made last, after those statements are in.

**Submission (same day).** Before the final build, main gained a commit adding Tedo Gulashvili and Jean De Leusse to the team, and Giovanni Pellegrino had tagged v1.0 on 8c275cc. Claude merged main into the working branch and asked me three questions. My answers: the team name is Forecasting_Capex, so the package is `Forecasting_Capex_Capstone_Final_Package.pdf`; the final tag is a new v1.1 on the merged commit, with v1.0 left in place; and no contribution sections are added for the new members. Claude changed the submission text to take the tag name from git, as it already took the commit, so the two cannot disagree.
