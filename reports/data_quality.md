# Data quality report

Built 2026-12-05 by `python -m capex.build`. Values in $ millions. Generated file: edit the code, not this report.

## Summary

554 firm-years from 89 firm-era series (90 in firms.yaml). Network requests this run: 0; cache hits: 521.

| era | group | firms | rows |
|---|---|---|---|
| ai | ai_applications | 9 | 45 |
| ai | ai_chips | 4 | 20 |
| ai | ai_datacenter | 8 | 39 |
| ai | ai_energy | 3 | 15 |
| ai | control_ai | 12 | 60 |
| past | control_past | 12 | 94 |
| past | merchant_power | 10 | 64 |
| past | semi_fab | 17 | 125 |
| past | telecom_fiber | 14 | 92 |

## WorldCom unit test (FY1999)

**PASS**. Also covered by `tests/test_edgar_text.py` against the cached filing.

| field | expected_$m | panel_$m | pass |
|---|---|---|---|
| revenue | 37120 | 37120 | True |
| ppe_gross | 33728 | 33728 | True |
| capex | 8716 | 8716 | True |
| dna | 4354 | 4354 | True |
| ocf | 11005 | 11005 | True |

## Firms dropped

| firm | era | cik | reason |
|---|---|---|---|
| 360networks | past | [1084587] | files 20-F/40-F (foreign issuer) |

## Coverage per firm and year

Cell = core fields present out of 14 (revenue, capex, dna, ocf, ppe_gross, total_assets, lt_debt, current_assets, current_liabilities, equity, total_liabilities, retained_earnings, operating_income, ebit). Blank = no row.


### Era: past

| group | firm | 1995 | 1996 | 1997 | 1998 | 1999 | 2000 | 2001 | 2002 |
|---|---|---|---|---|---|---|---|---|---|
| control_past | Clorox | 10 | 10 | 10 | 10 | 9 | 9 |  |  |
| control_past | Coca-Cola | 14 | 14 | 14 | 14 | 14 | 11 | 11 | 11 |
| control_past | Colgate-Palmolive | 13 | 13 | 13 | 13 | 13 | 12 | 12 | 12 |
| control_past | General Mills | 12 | 12 | 12 | 12 | 12 | 10 | 10 | 10 |
| control_past | Genuine Parts | 13 | 13 | 13 | 13 | 13 | 11 | 11 | 10 |
| control_past | Hershey | 13 | 13 | 13 | 13 | 13 | 12 | 12 | 11 |
| control_past | Johnson & Johnson | 13 | 13 | 5 | 13 | 13 | 12 | 9 | 9 |
| control_past | Kimberly-Clark | 10 | 10 | 10 | 10 | 10 | 8 | 8 | 8 |
| control_past | PepsiCo | 8 | 8 | 11 | 11 | 10 | 5 | 12 | 12 |
| control_past | Procter & Gamble | 13 | 13 | 13 | 13 | 13 | 13 | 13 | 13 |
| control_past | Sherwin-Williams | 13 | 13 | 14 | 14 | 14 | 14 | 14 | 12 |
| control_past | W.W. Grainger | 13 | 13 | 13 | 13 | 13 | 13 | 12 | 12 |
| merchant_power | AES | 10 | 14 | 14 | 13 | 14 | 11 | 11 | 6 |
| merchant_power | Allegheny Energy | 10 | 10 | 10 | 10 | 10 |  |  |  |
| merchant_power | Aquila | 11 | 12 | 12 | 12 | 11 | 8 | 7 | 7 |
| merchant_power | Calpine | 13 | 14 | 14 | 14 | 14 | 13 | 13 | 13 |
| merchant_power | Dynegy | 6 | 6 | 6 | 6 | 14 | 14 | 14 | 14 |
| merchant_power | El Paso |  | 3 | 14 | 14 | 14 | 14 | 14 | 12 |
| merchant_power | Mirant |  |  |  | 6 | 13 | 13 | 14 | 13 |
| merchant_power | NRG | 6 | 13 | 14 | 14 | 14 | 13 | 14 | 12 |
| merchant_power | Orion Power |  |  |  |  | 5 | 12 | 12 |  |
| merchant_power | Reliant Resources |  |  |  |  | 6 | 11 | 11 | 11 |
| semi_fab | AMD | 14 | 14 | 14 | 14 | 14 | 14 | 14 | 6 |
| semi_fab | Agere Systems |  |  |  |  | 4 | 11 | 11 | 11 |
| semi_fab | Amkor |  | 6 | 13 | 14 | 14 | 13 | 13 | 13 |
| semi_fab | Atmel | 13 | 13 | 14 | 14 | 14 | 13 | 13 | 13 |
| semi_fab | Conexant |  |  | 6 | 12 | 14 | 14 | 12 | 12 |
| semi_fab | Cypress Semiconductor | 12 | 12 | 14 | 14 | 14 | 12 | 12 | 12 |
| semi_fab | Fairchild Semiconductor | 9 | 11 | 14 | 14 | 13 | 13 | 13 | 13 |
| semi_fab | Integrated Device Technology | 14 | 13 | 14 | 14 | 14 | 13 | 13 | 13 |
| semi_fab | Intel | 14 | 14 | 14 | 14 | 14 | 14 | 14 | 14 |
| semi_fab | LSI Logic | 14 | 14 | 14 | 13 | 13 | 10 | 11 | 11 |
| semi_fab | Micron | 14 | 13 | 13 | 13 | 13 | 13 | 13 | 13 |
| semi_fab | National Semiconductor | 14 | 14 | 14 | 14 | 13 | 13 | 13 | 13 |
| semi_fab | ON Semiconductor |  |  |  |  | 13 | 13 | 13 | 13 |
| semi_fab | RF Micro Devices | 3 | 14 | 14 | 14 | 14 | 14 | 14 | 14 |
| semi_fab | TriQuint | 12 | 14 | 14 | 14 | 14 | 12 | 12 | 12 |
| semi_fab | Vitesse | 10 | 10 | 10 | 13 | 13 | 13 | 13 | 13 |
| semi_fab | Zilog | 11 | 14 | 12 | 12 | 10 | 11 | 13 | 11 |
| telecom_fiber | Broadwing | 14 | 14 | 14 | 14 | 14 | 13 | 13 | 12 |
| telecom_fiber | Exodus |  | 6 | 6 | 13 | 13 | 13 |  |  |
| telecom_fiber | Global Crossing |  |  | 6 | 12 | 14 | 6 | 12 | 12 |
| telecom_fiber | ICG Communications | 14 | 14 | 14 | 14 | 14 | 14 | 13 | 12 |
| telecom_fiber | Level 3 | 13 | 13 | 13 | 13 | 14 | 13 | 13 | 11 |
| telecom_fiber | McLeodUSA | 12 | 14 | 14 | 14 | 14 | 12 | 12 | 11 |
| telecom_fiber | Metromedia Fiber | 3 | 14 | 14 | 14 | 14 |  |  |  |
| telecom_fiber | PSINet | 13 | 14 | 14 | 14 | 14 | 12 |  |  |
| telecom_fiber | Qwest | 3 | 12 | 13 | 13 | 13 | 12 | 13 | 11 |
| telecom_fiber | Teligent |  | 6 | 12 | 13 | 14 | 10 |  |  |
| telecom_fiber | Williams Communications |  |  | 13 | 14 | 14 | 13 | 13 |  |
| telecom_fiber | Winstar | 13 | 14 | 14 | 14 | 14 |  |  |  |
| telecom_fiber | WorldCom | 14 | 14 | 14 | 14 | 14 | 14 | 14 | 12 |
| telecom_fiber | XO / Nextlink |  | 6 | 13 | 14 | 12 | 13 | 13 | 6 |


### Era: ai

| group | firm | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|
| ai_applications | Adobe | 14 | 14 | 14 | 14 | 14 |
| ai_applications | C3.ai | 14 | 14 | 14 | 14 | 14 |
| ai_applications | Datadog | 14 | 14 | 14 | 14 | 14 |
| ai_applications | Intuit | 14 | 14 | 14 | 14 | 14 |
| ai_applications | Palantir | 14 | 13 | 13 | 13 | 13 |
| ai_applications | Salesforce | 14 | 14 | 14 | 14 | 14 |
| ai_applications | ServiceNow | 14 | 14 | 14 | 14 | 14 |
| ai_applications | Snowflake | 13 | 13 | 14 | 14 | 14 |
| ai_applications | Workday | 14 | 14 | 14 | 14 | 14 |
| ai_chips | Intel | 14 | 14 | 14 | 14 | 14 |
| ai_chips | Micron | 14 | 14 | 14 | 14 | 14 |
| ai_chips | NVIDIA | 14 | 14 | 14 | 14 | 14 |
| ai_chips | Texas Instruments | 14 | 14 | 14 | 14 | 14 |
| ai_datacenter | Alphabet | 14 | 14 | 14 | 14 | 14 |
| ai_datacenter | Amazon | 14 | 14 | 14 | 14 | 14 |
| ai_datacenter | CoreWeave |  | 1 | 7 | 14 | 14 |
| ai_datacenter | Digital Realty | 12 | 12 | 12 | 12 | 12 |
| ai_datacenter | Equinix | 14 | 14 | 14 | 14 | 14 |
| ai_datacenter | Meta | 14 | 14 | 14 | 14 | 14 |
| ai_datacenter | Microsoft | 14 | 14 | 14 | 14 | 14 |
| ai_datacenter | Oracle | 14 | 14 | 14 | 14 | 14 |
| ai_energy | Constellation Energy | 14 | 14 | 14 | 14 | 14 |
| ai_energy | NRG | 13 | 13 | 13 | 13 | 13 |
| ai_energy | Vistra | 14 | 14 | 14 | 14 | 14 |
| control_ai | Clorox | 13 | 13 | 13 | 13 | 13 |
| control_ai | Coca-Cola | 14 | 14 | 14 | 14 | 14 |
| control_ai | Colgate-Palmolive | 14 | 14 | 14 | 14 | 14 |
| control_ai | General Mills | 14 | 14 | 14 | 14 | 14 |
| control_ai | Genuine Parts | 13 | 13 | 13 | 13 | 13 |
| control_ai | Hershey | 14 | 14 | 14 | 14 | 14 |
| control_ai | Johnson & Johnson | 13 | 13 | 13 | 13 | 13 |
| control_ai | Kimberly-Clark | 14 | 14 | 14 | 14 | 14 |
| control_ai | PepsiCo | 14 | 14 | 14 | 14 | 14 |
| control_ai | Procter & Gamble | 14 | 14 | 14 | 14 | 14 |
| control_ai | Sherwin-Williams | 14 | 14 | 14 | 13 | 13 |
| control_ai | W.W. Grainger | 14 | 14 | 14 | 14 | 14 |

## Share of firm-years missing each field

| field | ai | past |
|---|---|---|
| revenue | 0.006 | 0.053 |
| capex | 0.006 | 0.101 |
| dna | 0.006 | 0.08 |
| ocf | 0.006 | 0.123 |
| ppe_gross | 0.039 | 0.411 |
| total_assets | 0.011 | 0.083 |
| lt_debt | 0.045 | 0.16 |
| current_assets | 0.039 | 0.069 |
| current_liabilities | 0.039 | 0.069 |
| equity | 0 | 0.133 |
| total_liabilities | 0.011 | 0.125 |
| retained_earnings | 0.011 | 0.12 |
| operating_income | 0.101 | 0.261 |
| ebit | 0.006 | 0.069 |

Retained earnings coverage, past era (read from balance sheet text): control_past 96%, merchant_power 62%, semi_fab 96%, telecom_fiber 87%

## Sources, past era (EX-27 vs statement text)

| field | derived | ex27 | text | text-lease |
|---|---|---|---|---|
| accum_depr | 0 | 167 | 0 | 0 |
| capex | 0 | 0 | 337 | 0 |
| current_assets | 0 | 167 | 182 | 0 |
| current_liabilities | 0 | 167 | 182 | 0 |
| dna | 0 | 0 | 345 | 0 |
| equity | 0 | 168 | 157 | 0 |
| interest_expense | 0 | 168 | 168 | 0 |
| lt_debt | 0 | 168 | 147 | 0 |
| net_income | 0 | 168 | 198 | 0 |
| ocf | 0 | 0 | 329 | 0 |
| operating_income | 0 | 0 | 277 | 0 |
| operating_lease_liab | 0 | 0 | 0 | 138 |
| ppe_gross | 0 | 167 | 57 | 0 |
| pretax_income | 0 | 167 | 139 | 0 |
| retained_earnings | 0 | 0 | 330 | 0 |
| revenue | 0 | 168 | 187 | 0 |
| total_assets | 0 | 168 | 177 | 0 |
| total_liabilities | 69 | 167 | 92 | 0 |

## XBRL tags used (AI era and controls)

| field | tag | values | firms |
|---|---|---|---|
| accum_depr | AccumulatedDepreciationDepletionAndAmortizationPropertyPlantAndEquipment | 130 | 28 |
| accum_depr | PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetAccumulatedDepreciationAndAmortization | 32 | 8 |
| accum_depr | RealEstateInvestmentPropertyAccumulatedDepreciation | 5 | 1 |
| capex | PaymentsToAcquireAndDevelopRealEstate | 1 | 1 |
| capex | PaymentsToAcquireProductiveAssets | 33 | 7 |
| capex | PaymentsToAcquirePropertyPlantAndEquipment | 139 | 29 |
| capex | PaymentsToDevelopRealEstateAssets | 5 | 1 |
| current_assets | AssetsCurrent | 172 | 35 |
| current_liabilities | LiabilitiesCurrent | 172 | 35 |
| debt_ex_oplease | lt_debt + finance lease liabilities | 177 | 36 |
| debt_incl_oplease | debt_ex_oplease + operating lease liabilities | 160 | 33 |
| dna | Depreciation | 40 | 8 |
| dna | DepreciationAmortizationAndAccretionNet | 14 | 3 |
| dna | DepreciationAndAmortization | 16 | 4 |
| dna | DepreciationDepletionAndAmortization | 108 | 23 |
| equity | StockholdersEquity | 164 | 33 |
| equity | StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest | 15 | 3 |
| finance_lease_liab | FinanceLeaseLiabilityNoncurrent | 53 | 13 |
| interest_expense | InterestAndDebtExpense | 5 | 1 |
| interest_expense | InterestExpense | 99 | 28 |
| interest_expense | InterestExpenseDebt | 14 | 4 |
| interest_expense | InterestExpenseNonoperating | 46 | 21 |
| lt_debt | ConvertibleDebtNoncurrent | 3 | 1 |
| lt_debt | ConvertibleLongTermNotesPayable | 10 | 2 |
| lt_debt | LongTermDebt | 9 | 3 |
| lt_debt | LongTermDebtAndCapitalLeaseObligations | 33 | 9 |
| lt_debt | LongTermDebtNoncurrent | 101 | 23 |
| lt_debt | LongTermNotesPayable | 4 | 1 |
| lt_debt | SeniorLongTermNotes | 1 | 1 |
| lt_debt | SeniorNotes | 5 | 1 |
| lt_debt | no debt tag in any 10-K: taken as 0 | 5 | 1 |
| net_income | NetIncomeLoss | 178 | 36 |
| ocf | NetCashProvidedByUsedInOperatingActivities | 178 | 36 |
| operating_income | OperatingIncomeLoss | 161 | 33 |
| operating_lease_liab | OperatingLeaseLiabilityNoncurrent | 160 | 33 |
| ppe_gross | PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetBeforeAccumulatedDepreciationAndAmortization | 23 | 6 |
| ppe_gross | PropertyPlantAndEquipmentGross | 143 | 31 |
| ppe_gross | RealEstateInvestmentPropertyAtCost | 5 | 1 |
| ppe_gross | ppe_net + accum_depr | 1 | 1 |
| pretax_income | IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic | 5 | 1 |
| pretax_income | IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest | 146 | 31 |
| pretax_income | IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments | 22 | 5 |
| retained_earnings | RetainedEarningsAccumulatedDeficit | 177 | 36 |
| revenue | RevenueFromContractWithCustomerExcludingAssessedTax | 111 | 24 |
| revenue | Revenues | 67 | 14 |
| total_assets | Assets | 177 | 36 |
| total_liabilities | Liabilities | 137 | 28 |
| total_liabilities | LiabilitiesAndStockholdersEquity - equity | 40 | 8 |

Firms that switched tags across years: Adobe, Alphabet, Amazon, Coca-Cola, Colgate-Palmolive, Constellation Energy, Datadog, Equinix, General Mills, Genuine Parts, Intel, Johnson & Johnson, Kimberly-Clark, Meta, Micron, Microsoft, NRG, NVIDIA, Oracle, Procter & Gamble, Sherwin-Williams, Vistra, W.W. Grainger, Workday

## Operating leases

Past era: present value of the 10-K footnote schedule of future minimum payments. AI era: reported operating lease liabilities (noncurrent).

| era | firm-years | operating leases found | share | median op. leases / debt ex leases |
|---|---|---|---|---|
| ai | 179 | 160 | 0.894 | 0.0945 |
| past | 375 | 138 | 0.368 | 0.125 |

Past-era schedules validated against the table's own total: 40% of 138; read from prose: 7%.

## EBIT definitions compared

Coverage share of firm-years for each definition, and how often they differ by more than 10% where both exist.

| era | firm_years | pretax_plus_interest | operating_income | both | differ_over_10pct |
|---|---|---|---|---|---|
| ai | 179 | 0.888 | 0.899 | 142 | 60 |
| past | 375 | 0.749 | 0.739 | 209 | 126 |

## Sanity checks

- capex <= 0: 2 firm-years; capex missing: 39
- D&A <= 0: 0 firm-years; D&A missing: 31
- assets vs liabilities + equity off by more than 5%: 21 firm-years (minority interest and mezzanine preferred explain small gaps)


### Values outside plausible ranges (flagged, kept)

| feature | range | outside | examples |
|---|---|---|---|
| capex_to_revenue | [0, 3] | 13 | CoreWeave 2023: 12.9; CoreWeave 2024: 4.54; ICG Communications 2001: 3.32; Level 3 1999: 6.57 |
| capex_to_dna | [0, 10] | 20 | C3.ai 2022: 11.6; CoreWeave 2023: 28.6; CoreWeave 2024: 10.1; Calpine 2000: 13.4 |
| asset_turnover | [0.01, 5] | 2 | Teligent 1997: 0.00545; Teligent 1998: 0.00126 |
| implied_asset_life | [2, 60] | 9 | Salesforce 2021: 1.58; Salesforce 2022: 1.69; Salesforce 2023: 1.73; Salesforce 2024: 1.99 |
| funding_gap | [-20, 5] | 25 | Adobe 2024: -43; Adobe 2025: -55; C3.ai 2021: 23.8; C3.ai 2024: 14.6 |
| roic | [-1, 1] | 1 | Vitesse 2002: -1.32 |
| wc_to_ta | [-1, 1] | 4 | Zilog 2001: -2.65; Global Crossing 2001: -1.75; Metromedia Fiber 1996: -1.62; PSINet 2000: -1.38 |
| re_to_ta | [-5, 1] | 29 | Adobe 2022: 1.04; Adobe 2023: 1.12; Adobe 2024: 1.27; Adobe 2025: 1.54 |
| ebit_to_ta | [-1, 1] | 3 | Broadwing 2002: -1.47; Global Crossing 2001: -4.68; PSINet 2000: -1.31 |
| equity_to_liabilities | [-2, 20] | 0 |  |


### EX-27 vs statement text, same filing

325 comparisons; 9 differ by more than 2%.

| firm | accession | fiscal_year | issue | ratio |
|---|---|---|---|---|
| Allegheny Energy | 0000003673-00-000027 | 1999 | ex27_vs_text_total_assets | 0.0906 |
| Allegheny Energy | 0000003673-99-000017 | 1998 | ex27_vs_text_total_assets | 0.0948 |
| Allegheny Energy | 0000003673-99-000017 | 1998 | ex27_vs_text_revenue | 0.286 |
| Allegheny Energy | 0000003673-98-000028 | 1997 | ex27_vs_text_total_assets | 0.0998 |
| Allegheny Energy | 0000003673-97-000020 | 1996 | ex27_vs_text_total_assets | 0.105 |
| Allegheny Energy | 0000003673-96-000019 | 1995 | ex27_vs_text_total_assets | 0.11 |
| Allegheny Energy | 0000003673-95-000030 | 1994 | ex27_vs_text_total_assets | 0.000116 |
| Allegheny Energy | 0000003673-95-000030 | 1994 | ex27_vs_text_revenue | 0.000344 |
| Cypress Semiconductor | 0000891618-98-001366 | 1997 | ex27_vs_text_revenue | 0.971 |


### Parse, units and cross-field problems (74)

| firm | fiscal_year | accession | issue |
|---|---|---|---|
| Global Crossing |  | 0000950130-01-001603 | units: {'bs': 'unknown', 'is': 'units line', 'cf': 'units line'} |
| Global Crossing |  | 0000950130-99-001869 | units: {'bs': 'unknown', 'is': 'units line', 'cf': 'units line'} |
| Qwest |  | 0001035704-02-000198 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'units line'} |
| Qwest |  | 0001035704-01-000204 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'units line'} |
| Qwest |  | 0000927356-00-000463 | units: {'bs': 'unknown', 'is': 'unknown', 'cf': 'EX-27 multiplier'} |
| Qwest |  | 0000927356-98-000349 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'units line'} |
| XO / Nextlink |  | 0000950133-00-001269 | units: {'bs': 'matched to EX-27', 'is': 'unknown', 'cf': 'balance sheet units'} |
| XO / Nextlink |  | 0000950133-03-000857 | units: {'bs': 'unknown', 'is': 'units line', 'cf': 'units line'} |
| XO / Nextlink |  | 0000950133-01-500362 | units: {'bs': 'unknown', 'is': 'unknown', 'cf': 'unknown'} |
| Teligent |  | 0000950133-01-500354 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'units line'} |
| Teligent |  | 0001047021-98-000004 | units: {'bs': 'unknown', 'is': 'unknown', 'cf': 'EX-27 multiplier'} |
| Metromedia Fiber |  | 0000912057-01-505707 | units: {'bs': 'unknown', 'is': 'unknown', 'cf': 'unknown'} |
| Metromedia Fiber |  | 0001047469-98-013039 | units: {'bs': 'matched to EX-27', 'is': 'unknown', 'cf': 'balance sheet units'} |
| Exodus |  | 0001013740-00-000009 | units: {'bs': 'unknown', 'is': 'units line', 'cf': 'income statement units'} |
| Exodus |  | 0001012870-99-000598 | units: {'bs': 'unknown', 'is': 'units line', 'cf': 'units line'} |
| Broadwing |  | 0001047469-98-012403 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| Dynegy |  | 0000950129-00-000900 | units: {'bs': 'unknown', 'is': 'units line', 'cf': 'units line'} |
| Dynegy |  | 0000899243-99-000586 | units: {'bs': 'unknown', 'is': 'units line', 'cf': 'units line'} |
| Dynegy |  | 0000899243-98-000507 | units: {'bs': 'unknown', 'is': 'units line', 'cf': 'units line'} |
| Dynegy |  | 0000899243-97-000568 | units: {'bs': 'unknown', 'is': 'units line', 'cf': 'units line'} |
| Dynegy |  | 0000890566-96-000948 | units: {'bs': 'unknown', 'is': 'units line', 'cf': 'units line'} |
| AES |  | 0001047469-03-010240 | units: {'bs': 'unknown', 'is': 'units line', 'cf': 'units line'} |
| AES |  | 0001005150-99-000212 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| AES |  | 0001005150-97-000210 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| El Paso |  | 0000950129-99-000910 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'units line'} |
| Orion Power |  | 0000899681-01-000095 | units: {'bs': 'unknown', 'is': 'unknown', 'cf': 'unknown'} |
| AMD |  | 0001012870-03-001181 | units: {'bs': 'unknown', 'is': 'units line', 'cf': 'units line'} |
| Intel |  | 0000912057-01-503434 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'units line'} |
| Intel |  | 0000891618-94-000087 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| LSI Logic |  | 0000891618-97-001361 | units: {'bs': 'matched to EX-27', 'is': 'unknown', 'cf': 'units line'} |
| Fairchild Semiconductor |  | 0001036960-97-000004 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| Zilog |  | 0000319450-01-500008 | units: {'bs': 'unknown', 'is': 'units line', 'cf': 'income statement units'} |
| Procter & Gamble |  | 0000080424-94-000021 | units: {'bs': 'unknown', 'is': 'unknown', 'cf': 'EX-27 multiplier'} |
| PepsiCo |  | 0000077476-02-000024 | units: {'bs': 'unknown', 'is': 'unknown', 'cf': 'unknown'} |
| PepsiCo |  | 0000077476-01-500016 | units: {'bs': 'unknown', 'is': 'unknown', 'cf': 'unknown'} |
| Johnson & Johnson |  | 0000950123-02-002712 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| Johnson & Johnson |  | 0000950123-99-002942 | units: {'bs': 'unknown', 'is': 'unknown', 'cf': 'EX-27 multiplier'} |
| Johnson & Johnson |  | 0000950123-98-003008 | units: {'bs': 'unknown', 'is': 'unknown', 'cf': 'EX-27 multiplier'} |
| Kimberly-Clark |  | 0000055785-03-000001 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| Kimberly-Clark |  | 0000055785-02-000017 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| Kimberly-Clark |  | 0000055785-01-000003 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| Kimberly-Clark |  | 0000055785-00-000003 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| Kimberly-Clark |  | 0000055785-99-000011 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| Kimberly-Clark |  | 0000055785-98-000059 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| Kimberly-Clark |  | 0000055785-97-000014 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| Kimberly-Clark |  | 0000055785-96-000012 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| Kimberly-Clark |  | 0000055785-95-000007 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| Kimberly-Clark |  | 0000055785-94-000032 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| Clorox |  | 0000021076-02-000019 | units: {'bs': 'unknown', 'is': 'unknown', 'cf': 'unknown'} |
| Clorox |  | 0000950149-01-501457 | units: {'bs': 'unknown', 'is': 'unknown', 'cf': 'unknown'} |
| Clorox |  | 0000021076-00-000003 | units: {'bs': 'unknown', 'is': 'unknown', 'cf': 'EX-27 multiplier'} |
| Clorox |  | 0000021076-99-000008 | units: {'bs': 'unknown', 'is': 'unknown', 'cf': 'EX-27 multiplier'} |
| Clorox |  | 0000021076-96-000004 | units: {'bs': 'units line', 'is': 'unknown', 'cf': 'balance sheet units'} |
| Clorox |  | 0000021076-95-000005 | units: {'bs': 'unknown', 'is': 'unknown', 'cf': 'EX-27 multiplier'} |
| Allegheny Energy | 2002 |  | excluded: combined 10-K; without EX-27 the text parser reads a subsidiary (card r2-allegheny) |
| Allegheny Energy | 2001 |  | excluded: combined 10-K; without EX-27 the text parser reads a subsidiary (card r2-allegheny) |
| Allegheny Energy | 2000 |  | excluded: combined 10-K; without EX-27 the text parser reads a subsidiary (card r2-allegheny) |
| AES | 2001 |  | ppe_gross 9m < D&A 859m: ppe_gross dropped |
| AES | 2000 |  | ppe_gross 6m < D&A 697m: ppe_gross dropped |
| AES | 1995 |  | ppe_gross 4m < D&A 55m: ppe_gross dropped |
| Qwest | 2002 |  | total_assets negative (-1615m): dropped |
| Datadog | 2019 |  | total assets changed more than 5x from the year before (flagged, kept) |
| Snowflake | 2020 |  | total assets changed more than 5x from the year before (flagged, kept) |
| Allegheny Energy | 1994 |  | total assets changed more than 5x from the year before (flagged, kept) |
| Broadwing | 1999 |  | total assets changed more than 5x from the year before (flagged, kept) |
| Exodus | 1999 |  | total assets changed more than 5x from the year before (flagged, kept) |
| Global Crossing | 1999 |  | total assets changed more than 5x from the year before (flagged, kept) |
| McLeodUSA | 1996 |  | total assets changed more than 5x from the year before (flagged, kept) |
| Metromedia Fiber | 1997 |  | total assets changed more than 5x from the year before (flagged, kept) |
| Metromedia Fiber | 1998 |  | total assets changed more than 5x from the year before (flagged, kept) |
| PSINet | 1998 |  | total assets changed more than 5x from the year before (flagged, kept) |
| Qwest | 1997 |  | total assets changed more than 5x from the year before (flagged, kept) |
| Qwest | 1998 |  | total assets changed more than 5x from the year before (flagged, kept) |
| Qwest | 2000 |  | total assets changed more than 5x from the year before (flagged, kept) |


## Assumptions

- EBIT = pretax income + interest expense; operating income when either is missing (`ebit_source`). ROIC and the Altman Z'' input use the same EBIT.
- ROIC = EBIT x (1 - 21%) / (debt ex operating leases + book equity); `roic_incl_oplease` uses debt incl. operating leases. 21% is the post-2018 US statutory rate, applied to both eras for comparability; 1990s firms faced 35%.
- years_since_boom_start uses the boom starts estimated in reports/boom_dating.md.
- Missing total liabilities = total assets - equity (provenance source `derived`).
- Long-term debt excludes current maturities (EX-27 `<BONDS>`, XBRL noncurrent tags first). `debt_ex_oplease` adds finance (capital) leases, which 1990s balance sheets already carried; `debt_incl_oplease` adds operating leases too (capitalized from footnotes in the past era).
- Fiscal year = calendar year of the period end, minus one if it ends before June.
- Past era: EX-27 values beat statement text; within a source the latest filing wins. Filings are limited to fiscal years up to 2002, so later restatements are not used.
