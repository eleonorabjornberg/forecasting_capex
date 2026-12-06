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
