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
