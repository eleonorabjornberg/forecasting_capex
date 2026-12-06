# Bust labels

Built by `python -m capex.build` (`capex/labels.py`). Rule in the module docstring.

Horizon chosen from the data: **3 years**.

## Horizon search

|   H |   petitions_in_wave |   with_a_positive_year | missed                             |
|----:|--------------------:|-----------------------:|:-----------------------------------|
|   1 |                  15 |                     12 | Winstar, Metromedia Fiber, Calpine |
|   2 |                  15 |                     13 | Metromedia Fiber, Calpine          |
|   3 |                  15 |                     15 |                                    |

## Petitions

| firm                    | group          | petition_date   |   chapter | sec_accession        | sec_8k_filed   | sec_date_source   | brd_date_filed   |   brd_chapter | agreement           |
|:------------------------|:---------------|:----------------|----------:|:---------------------|:---------------|:------------------|:-----------------|--------------:|:--------------------|
| WorldCom                | telecom_fiber  | 2002-07-21      |        11 | 0000909518-02-000544 | 2002-07-22     | 8-K text          | 2002-07-21       |            11 | both, within 7 days |
| Global Crossing         | telecom_fiber  | 2002-01-28      |        11 | 0000893750-02-000072 | 2002-02-07     | 8-K text          | 2002-01-28       |            11 | both, within 7 days |
| Williams Communications | telecom_fiber  | 2002-04-22      |        11 | 0000950134-02-004436 | 2002-05-02     | 8-K text          | 2002-04-22       |            11 | both, within 7 days |
| XO / Nextlink           | telecom_fiber  | 2002-06-17      |        11 | 0000950123-02-006255 | 2002-06-17     | 8-K text          | 2002-06-17       |            11 | both, within 7 days |
| McLeodUSA               | telecom_fiber  | 2002-01-31      |        11 | 0000950172-02-000291 | 2002-02-14     | 8-K text          | 2002-01-30       |            11 | both, within 7 days |
| Winstar                 | telecom_fiber  | 2001-04-18      |        11 | 0001094891-01-500027 | 2001-04-18     | 8-K text          | 2001-04-18       |            11 | both, within 7 days |
| Teligent                | telecom_fiber  | 2001-05-21      |        11 | 0000950133-01-501283 | 2001-05-21     | 8-K text          | 2001-05-21       |            11 | both, within 7 days |
| ICG Communications      | telecom_fiber  | 2000-11-14      |        11 | 0000927356-00-002140 | 2000-11-14     | 8-K text          | 2000-11-14       |            11 | both, within 7 days |
| Metromedia Fiber        | telecom_fiber  | 2002-05-20      |        11 | 0000950142-02-000496 | 2002-05-22     | 8-K text          | 2002-05-20       |            11 | both, within 7 days |
| PSINet                  | telecom_fiber  | 2001-05-31      |        11 | 0000901309-01-500044 | 2001-06-01     | 8-K text          | 2001-05-31       |            11 | both, within 7 days |
| Exodus                  | telecom_fiber  | 2001-09-26      |        11 | 0000891618-01-501801 | 2001-09-27     | 8-K text          | 2001-09-26       |            11 | both, within 7 days |
| Calpine                 | merchant_power | 2005-12-20      |        11 | 0000916457-05-000107 | 2005-12-23     | 8-K text          | 2005-12-20       |            11 | both, within 7 days |
| Mirant                  | merchant_power | 2003-07-14      |        11 | 0001010775-03-000057 | 2003-07-16     | 8-K text          | 2003-07-14       |            11 | both, within 7 days |
| NRG                     | merchant_power | 2003-05-14      |        11 | 0000950134-03-008318 | 2003-05-16     | 8-K text          | 2003-05-14       |            11 | both, within 7 days |
| Reliant Resources       | merchant_power | 2017-06-14      |        11 | 0001104659-17-039160 | 2017-06-14     | 8-K text          | 2017-06-14       |            11 | both, within 7 days |
| Conexant                | semi_fab       | 2013-02-28      |        11 |                      |                |                   | 2013-02-28       |            11 | BRD only            |
| Zilog                   | semi_fab       | 2002-02-28      |        11 | 0000950172-02-000431 | 2002-03-04     | 8-K text          |                  |               | SEC only            |

## Labels by group (past era)

| group          |   firm_years |   labeled |   positive |   firms_positive |
|:---------------|-------------:|----------:|-----------:|-----------------:|
| control_past   |           96 |        96 |          0 |                0 |
| merchant_power |           64 |        64 |          9 |                3 |
| semi_fab       |          126 |       124 |          4 |                1 |
| telecom_fiber  |           92 |        83 |         37 |               11 |

## 8-K text read for each SEC petition

- WorldCom (0000909518-02-000544): "OR RECEIVERSHIP. On July 21, 2002, WorldCom, Inc. (the "Company") and certain of its direct and indirect U.S. subsidiaries (collectively, the "Debtors") filed voluntary petitions for relief under chapter 11 of title 11 of the United State"
- Global Crossing (0000893750-02-000072): "or Receivership On January 28, 2002, Global Crossing Ltd., a Bermuda company (the "Company"), and certain of its affiliates (collectively, the "Debtors") filed voluntary petitions for relief under Chapter 11 of the United States Bankruptcy"
- Williams Communications (0000950134-02-004436): "ce last report) Item 3. Bankruptcy or Receivership. On April 22, 2002, Williams Communications Group, Inc. (the "Registrant") and one of its subsidiaries filed voluntary petitions for relief under Chapter 11 of the U.S. Bankruptcy Code in"
- XO / Nextlink (0000950123-02-006255): "703-547-2000 (Former name or former address, if changed from last report) Item 3. Bankruptcy or Receivership. On June 17, 2002, XO Communications, Inc. filed a voluntary petition to reorganize under Chapter 11 of the U.S. Bankruptcy Code"
- McLeodUSA (0000950172-02-000291): "mer Name or Former Address, if Changed Since Last Report) Item 3. Bankruptcy or Receivership. On January 31, 2002, McLeodUSA Incorporated ("McLeodUSA") filed a voluntary petition for relief under Chapter 11 of the United States Bankruptcy"
- Winstar (0001094891-01-500027): "VORSHIP A. On April 18, 2001, Winstar Communications, Inc. ("Company") issued a press release stating that the Company and most of its subsidiaries had filed a voluntary bankruptcy petition under Chapter 11 of the U.S Bankruptcy Code in the United S"
- Teligent (0000950133-01-501283): "kruptcy or Receivership On May 21, 2001, Teligent, Inc. (the "Company") issued a press release stating that the Company and its domestic subsidiaries had filed voluntary bankruptcy petitions under Chapter 11 of the U.S. Bankruptcy Code in the United"
- ICG Communications (0000927356-00-002140): "t: Media Contact: Investor Contact: Susan Koehler (303) 414-5347 (303) 414-5634 investor_relations@icgcom.com susan_koehler@icgcom.com ICG COMMUNICATIONS FILES VOLUNTARY PETITIONS FOR CHAPTER 11 BANKRUPTCY PROTECTION ENGLEWOOD, Colo. (Nov."
- Metromedia Fiber (0000950142-02-000496): "Metromedia Fiber Network, Inc. (the "Company") and most of its domestic subsidiaries (each, a "Debtor" and collectively with the Company, the "Debtors") filed voluntary petitions for reorganization under Chapter 11 of the United States Ba"
- PSINet (0000901309-01-500044): "-------------- (Former name or former address, if changed since last report) Item 3. BANKRUPTCY OR RECEIVERSHIP On May 31, 2001, PSINet Inc. ("PSINet") filed a voluntary petition for bankruptcy protection, on behalf of itself and 24 of it"
- Exodus (0000891618-01-501801): "--------------------------- (Registrant's telephone number, including area code) 2 ITEM 3. BANKRUPTCY OR RECEIVERSHIP. On September 26, 2001 Registrant filed a voluntary petition for bankruptcy protection under Chapter 11 of the U.S. Bank"
- Calpine (0000916457-05-000107): "ecember 20, 2005, Calpine Corporation (the "Company") and certain of its subsidiaries, including Calpine Energy Services LP (collectively, the "Debtors") filed voluntary petitions for reorganization (the "Reorganization Cases") under Chapt"
- Mirant (0001010775-03-000057): "of its direct and indirect U.S. subsidiaries, including Mirant Americas Generation, LLC and Mirant Mid-Atlantic, LLC (collectively, the "Debtors"), each filed voluntary petitions for relief under Chapter 11 of title 11 of the United State"
- NRG (0000950134-03-008318): "ontents Item 3. Bankruptcy or Receivership. On May 14, 2003 NRG Energy, Inc. (“NRG”) and certain of its U.S. affiliates -, (collectively, the “Debtors”), filed voluntary petitions for reorganization under Chapter 11 of the United States Ba"
- Reliant Resources (0001104659-17-039160): "10.3 and incorporated by reference herein. Item 1.03. Bankruptcy or Receivership. On June 14, 2017, the GenOn Entities commenced the Chapter 11 Cases by filing voluntary petitions for relief (the “Bankruptcy Petitions”) under the Bankruptc"
- Zilog (0000950172-02-000431): "-------------------------- (Registrant's telephone number, including area code) ITEM 3. BANKRUPTCY OR RECEIVERSHIP. On February 28, 2002 the Registrant filed a voluntary petition for bankruptcy protection under Chapter 11 of the U.S. Bank"

Source of the BRD dates: Florida-UCLA-LoPucki Bankruptcy Research Database, cases table of 12 January 2023 (https://lopucki.law.ufl.edu). Used to cross-check the SEC dates.
