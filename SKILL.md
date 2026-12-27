---
name: "fads-2026"
description: "Compute FADS 2026 (Foreign Assets of Small Taxpayers Disclosure Scheme / FAST-DS) values for Indian taxpayers with unreported foreign assets. Guides through document collection, eligibility analysis, asset valuation, undisclosed income computation, and generates form-ready data for filing on the Income Tax portal. FAQs: https://www.incometaxindia.gov.in/documents/81799/15520974/FAST-DS-FAQs.pdf and https://www.incometaxindia.gov.in/documents/d/guest/supplementary-faqs-fast-ds-pdf"
---


# FADS 2026 / FAST-DS Computation Skill

## Overview
This skill helps Indian tax residents compute values for filing FADS 2026 (Foreign Assets of Small Taxpayers Disclosure Scheme) under Chapter IV of Finance Act, 2026 and Rule 5 of FADS Rules 2026. Deadline: **31 December 2026**.

## Key References
- Official portal: https://www.incometax.gov.in → e-File → Income Tax Forms → FADS Form 1
- FAST-DS FAQs (Q1-Q50): https://www.incometaxindia.gov.in/documents/81799/15520974/FAST-DS-FAQs.pdf
- Supplementary FAQs (Q51-Q93): https://www.incometaxindia.gov.in/documents/d/guest/supplementary-faqs-fast-ds-pdf
- RBI Reference Rate for 30-Mar-2026: ₹94.6543/USD (last published rate before valuation date)
- Valuation Date: **31 March 2026**

## IMPORTANT: When You Don't Know the Answer
If the user asks a question about FADS rules, eligibility, form filling, or any aspect of the scheme that is NOT covered in these instructions:
1. **First**, fetch and search the official FAQs using web_fetch:
   - https://www.incometaxindia.gov.in/documents/81799/15520974/FAST-DS-FAQs.pdf (Q1-Q50)
   - https://www.incometaxindia.gov.in/documents/d/guest/supplementary-faqs-fast-ds-pdf (Q51-Q93)
2. **Quote the relevant FAQ** (question number and answer) in your response
3. **Only if the FAQs don't cover it**, say so clearly and suggest the user consult a CA or check the Income Tax portal

Never guess or make up rules — always check the official FAQs first.

---

## PHASE 1: Document Collection

Ask the user for the following documents using m_ask_user. Collect in stages:

### Stage 1 — ITR History (Critical)
Ask: "Please share your ITR JSON files for all available assessment years. These are downloadable from incometax.gov.in → e-Filing → View Filed Returns → Download JSON."

Required for each AY:
- ITR JSON files (AY 2019-20 through AY 2026-27, whatever is available)
- Need to check: Which form (ITR-1/2/3), Schedule FA presence, Schedule FSI, AssetOutIndiaFlag

### Stage 2 — Foreign Brokerage Documents
Ask: "Please share your foreign brokerage documents:"

For **each foreign brokerage account** (e.g., Fidelity, E*Trade, Charles Schwab, etc.):
- **Year-End Reports / Client Statements** (all available years) — for holdings history
- **Tax Documents (Form 1042-S)** (all available years) — for dividend income and US tax withheld
- **Open Lots / Cost Basis report** (current) — for acquisition dates and cost basis

### Stage 3 — AIS Reports (Recommended)
Ask: "Please share your AIS (Annual Information Statement) PDFs or JSONs from the IT portal for recent years. These help verify what income was already reported."

- AIS PDFs are password-protected: password format is typically `pan_in_lowercase` + `dob_in_ddmmyyyy` format
- AIS confirms perquisite income (RSU/ESPP taxed as salary), dividend income, etc.

### Stage 4 — Additional Info
Ask the user:
1. "Do you hold any other foreign assets? (bank accounts, property, crypto, etc.)"
2. "What is your PAN number?" (needed for form filling)
3. "Were your foreign stocks acquired via employer stock plans (RSU/ESPP)? If yes, which company?"
4. "What are the stock tickers for your foreign holdings?" (e.g., MSFT, QCOM, GOOGL, AMZN)

---

## PHASE 2: Document Analysis

### Step 2.1 — Parse ITR JSONs
For each ITR JSON file:
```
Extract:
- Assessment Year
- ITR Form type (ITR-1, ITR-2, ITR-3, etc.)
- Total Income
- AssetOutIndiaFlag (YES/NO)
- ScheduleFA (present or absent, and entries if present)
- ScheduleFSI (present or absent, amounts if present)
- DividendGross / DividendInc amounts
- Any DTAA relief claimed (u/s 90/91)
```

**Critical checks:**
- ITR-1 (SAHAJ) CANNOT contain Schedule FA — if user filed ITR-1 while holding foreign assets, that's a gap
- If AssetOutIndiaFlag = "NO" but user held foreign assets → Schedule FA was not filed
- Compare declared dividends vs actual foreign dividends (from 1042-S)

### Step 2.2 — Parse Brokerage Documents
For Year-End Reports / Client Statements:
```
Extract per year:
- Number of shares held (each stock)
- Market value at year-end
- Dividends received (dates and amounts)
- Any sales/purchases during the year
```

For 1042-S Forms:
```
Extract:
- Income Code (06 = Dividends, 01 = Interest, etc.)
- Gross Income (Box 2)
- Federal Tax Withheld (Box 7a)
- Tax Rate (Box 3b) — typically 25% for Indian residents
- Calendar year the form covers
```

For Open Lots / Cost Basis:
```
Extract per lot:
- Acquisition date
- Number of shares
- Cost basis per share (USD)
- Type (RSU/ESPP/Purchase)
- Grant ID if available
```

### Step 2.3 — Parse AIS Reports
```
Extract:
- Salary income (confirms employer)
- Perquisites u/s 17(2) — this is RSU/ESPP income taxed as salary
- Dividend income reported by Indian companies
- Any foreign remittance data (TCS entries)
```

**Key insight:** If AIS shows perquisites u/s 17(2) from the employer, it proves the stock acquisition income was ALREADY TAXED as salary → qualifies for **Category B** (₹1L flat fee) instead of Category A (60% tax).

---

## PHASE 3: Eligibility & Category Determination

### FADS Eligibility Criteria
The user is eligible if ALL of the following are true:
1. Indian tax resident
2. Holds/held foreign assets not reported in Schedule FA, OR has undisclosed foreign income
3. Total undisclosed asset value ≤ ₹5 Crore (for Category B) or ≤ ₹1 Crore (for Category A)
4. No pending prosecution under Black Money Act for the same assets

### Category Classification

**Category B — Assets from taxed income, not in Schedule FA**
- Applies when: Stock was acquired via RSU/ESPP where the vesting/purchase income was TAXED as salary perquisite in India
- Evidence: AIS showing perquisites u/s 17(2), Form 16 from employer
- Cost: **₹1,00,000 flat fee** (covers ALL assets across ALL years)
- Limit: Asset value up to ₹5 Crore
- Use: **Annexure 4** of Form 1

**Category A — Undisclosed foreign income**
- Applies when: Foreign income (dividends, interest, capital gains) was NOT reported in any ITR
- Cost: **30% tax + 30% additional amount = 60% of income**
- Limit: Up to ₹1 Crore
- NO DTAA credit allowed (FAQ Q87)
- Use: **Annexure 2** of Form 1

**Most employer stock plan holders need BOTH categories:**
- Category B for the shares themselves (assets from taxed income)
- Category A for dividends earned on those shares (if not reported in ITR)

### Year-by-Year Gap Analysis
Create a table showing for each FY:
| FY | ITR Form | Schedule FA? | Schedule FSI? | Foreign Assets Held? | Gap? |
Build this from the ITR JSONs and brokerage documents.

---

## PHASE 4: Asset Valuation (Annexure 4 — Category B)

### Entry Granularity — How Many Entries Per Stock?

**IMPORTANT: FAQ Q93 interpretation and entry strategy.**

Q93 states: "Where an asset has been held over multiple previous years, it needs to be entered only ONCE with the earliest year of acquisition and the fair market value as on the valuation date."

**What Q93 clearly means:**
- If you bought 10 shares in 2017 and held those SAME 10 shares through 2018, 2019, 2020...
- You enter those 10 shares ONCE with year 2017
- You do NOT repeat the same shares as separate entries for each year held

**What Q93 is AMBIGUOUS about:**
- If you bought shares at DIFFERENT times (10 in 2017, 15 in 2018, 20 in 2019), should you consolidate into ONE entry or keep separate entries per purchase?

**Recommended approach: One entry per acquisition Financial Year (FY)**

This is the safer, more defensible approach because:
1. The form asks for "Date of acquisition" — putting one date for shares bought across multiple years is misleading
2. The form asks for "Cost of acquisition" — mixing different cost bases loses the audit trail
3. The IT department can verify each entry against 1042-S / brokerage data
4. Granular entries are more defensible if questioned

**How to consolidate:**
- Group all lots (vests/purchases) that occurred within the SAME Indian Financial Year (Apr-Mar)
- Each FY group = one entry in Annexure 4
- Within a group: sum shares, sum cost basis, use earliest date in that FY as acquisition date
- Do NOT create one entry per individual vest/purchase date (too granular)
- Do NOT create one single entry for all years of the same stock (too aggressive)

**Example — QCOM with 9 lots across 3 FYs:**
```
FY 2018-19: 2 vests (May 2018 + Nov 2018) = 27 shares → 1 entry, date=05/20/2018
FY 2019-20: 3 vests + 1 ESPP (May/Jul/Aug/Nov 2019) = 29 shares → 1 entry, date=05/20/2019
FY 2020-21: 1 ESPP + 2 vests (Jan/May/Nov 2020) = 49 shares → 1 entry, date=01/31/2020
Result: 3 entries instead of 9 lots or 1 mega-entry
```

**Present both options to the user** with the above reasoning and let them choose. If they prefer the aggressive single-entry approach, support that too — Q93 can be read to support it.

### Valuation Formula
For quoted shares (Rule 3(1)(c)(I)):
```
FMV = Higher of:
  (a) Cost of acquisition in INR
  (b) Average of Low and High price on valuation date × RBI rate

Asset Value = Highest of:
  (a) Cost of acquisition
  (b) Value under Rule 3(1)(c)(I)
  (c) Fair Market Value per Rule 3
```

### Stock Price Lookup (Automated)
**The skill automatically looks up stock prices for the valuation date (31-Mar-2026).** Do NOT ask the user for stock prices — fetch them yourself.

For each stock ticker the user holds:
1. Use web_fetch or web search to look up historical prices from NASDAQ, Yahoo Finance, or Google Finance
2. Try these URLs:
   - `https://finance.yahoo.com/quote/[TICKER]/history/` — look for March 31, 2026 row
   - `https://www.nasdaq.com/market-activity/stocks/[ticker]/historical` — look for 03/31/2026
   - `https://www.google.com/finance/quote/[TICKER]:NASDAQ` — for recent price data
3. Extract the **High** and **Low** prices for 31-Mar-2026
4. Compute Average = (Low + High) / 2
5. Convert to INR using RBI rate ₹94.6543/USD

**Known verified prices for 31-Mar-2026 (use these directly if the stock matches):**
- MSFT: Low=$363.07, High=$372.90, Avg=$367.985
- QCOM: Low=$125.78, High=$129.29, Avg=$127.535

**Only if web lookup fails for a stock**, ask the user: "I couldn't find the 31-Mar-2026 price for [TICKER]. Please provide the High and Low prices from NASDAQ historical data."

### Computation Steps

1. **Identify all shares NOT reported in any Schedule FA**
   - Exclude shares acquired AFTER March 31, 2026 (not relevant)
   - Exclude shares already reported in a valid Schedule FA entry
   - Include ALL other shares held at any point

2. **Group lots by acquisition Financial Year (Apr-Mar)**
   ```
   For each stock:
     For each FY where lots were acquired:
       Sum shares across all lots in that FY
       Sum cost basis (USD) across all lots in that FY
       Use earliest lot date in that FY as acquisition date
   ```

3. **For each FY group, compute:**
   ```
   Total Shares = sum of lots in this FY
   Total Cost (USD) = sum of (shares × cost_per_share) for each lot in this FY
   Total Cost (INR) = Total Cost (USD) × ₹94.6543
   
   FMV on 31-Mar-2026:
   Market Value (USD) = Total Shares × Avg(Low, High) on 31-Mar-2026
   Market Value (INR) = Market Value (USD) × ₹94.6543
   
   Asset Value = MAX(Total Cost INR, Market Value INR)
   ```

4. **Fill Annexure 4 entry (one per stock per acquisition FY):**
   ```
   - Name of Entity: [Company Name] (e.g., "Microsoft Corporation")
   - Country: UNITED STATES OF AMERICA
   - Nature of Asset: Shares / Listed Company
   - Number of shares: [Shares acquired in this FY]
   - Date of acquisition: [Earliest lot date in this FY]
   - Relevant previous year: [FY, e.g., "2018-19"]
   - Cost of Acquisition (INR): [Cost for this FY's lots in INR]
   - Date of Valuation: 31/03/2026
   - Value under Rule 3(1)(c)(I): [Market Value INR for these shares]
   - Fair Market Value: [Market Value INR]
   - Asset Value: [MAX of cost and market value]
   ```

---

## PHASE 5: Undisclosed Income Computation (Annexure 2 — Category A)

### Identify Undisclosed Foreign Income
For each FY where Schedule FSI was NOT filed:
1. Extract dividend income from 1042-S forms and brokerage statements
2. Map calendar year dividends to Indian financial years (Apr-Mar)
3. Convert to INR using RBI rate ₹94.6543/USD

### Important Rules
- **Q67**: The ₹20 lakh relief applies ONLY to foreign bank accounts, NOT shares/dividends
- **Q87**: NO DTAA tax credit under FADS — cannot offset US tax paid
- **Q82-83**: Category B ₹1L fee covers ALL assets, ALL years (not per asset)
- Dividends are INCOME, not assets — they go in Annexure 2 (Category A), not Annexure 4

### Dividend Mapping (Calendar Year → Financial Year)
US dividends are typically paid quarterly. Map them:
- Q1 (Jan-Mar) of CY 20XX → FY 20(XX-1)-XX (previous Indian FY)
- Q2 (Apr-Jun) of CY 20XX → FY 20XX-(XX+1) (current Indian FY)
- Q3 (Jul-Sep) of CY 20XX → FY 20XX-(XX+1) (current Indian FY)
- Q4 (Oct-Dec) of CY 20XX → FY 20XX-(XX+1) (current Indian FY)

### For each undisclosed FY, fill Annexure 2:
```
- Assessment Year: [e.g., "2019-20"]
- Nature of Income: Dividend Income from Foreign Shares
- Country: UNITED STATES OF AMERICA
- Amount of Income (INR): [Dividend amount × ₹94.6543]
- Tax payable @ 30%: [Amount × 0.30]
- Additional amount @ 30% of tax: [Tax × 0.30]
- Total: [Tax + Additional = 60% of income]
```

---

## PHASE 6: Summary & Tax Computation

### Generate Summary Table

```
CATEGORY B — Annexure 4 (Assets from taxed income)
================================================
| Stock | Acq FY | Shares | Cost (INR) | FMV (INR) | Asset Value |
| ---   | ---    | ---    | ---        | ---       | ---         |
| Total |        |        |            |           |             |

Fee: ₹1,00,000 (flat, regardless of number of assets/years)
Eligibility: Asset Value must be ≤ ₹5,00,00,000

CATEGORY A — Annexure 2 (Undisclosed foreign income)
====================================================
| FY      | Income (INR) | Tax @30% | Additional @30% | Total @60% |
| ---     | ---          | ---      | ---             | ---        |
| Total   |              |          |                 |            |

GRAND TOTAL PAYABLE
===================
Category B fee:        ₹1,00,000
Category A tax:        ₹[computed]
TOTAL:                 ₹[sum]
```

### Generate Form-Ready Excel
Create an Excel file with sheets:
1. **Annexure 4 Entries** — Asset entries grouped by acquisition FY (one per stock per FY)
2. **Annexure 2 Entries** — Dividend income entries (one per undisclosed FY)
3. **Summary** — Total amounts, eligibility check, tax computation
4. **Supporting Data** — Lot-level details, dividend breakdown by quarter

---

## PHASE 7: Filing Guidance

### Form 1 Structure on IT Portal
1. **Part A**: Auto-filled (PAN, name, address)
2. **Part B**: Select categories (tick both Category A and B if applicable)
3. **Annexure 1**: Undisclosed Assets (Category A) — skip unless assets themselves are undisclosed
4. **Annexure 2**: Undisclosed Foreign Income (Category A) — for dividends
5. **Annexure 3**: Non-resident assets — skip for most users
6. **Annexure 4**: Assets from taxed income not in Schedule FA (Category B) — for stocks
7. **Part C & D**: Auto-computed summary + amount payable
8. **Verification**: E-verify

### Post-Filing
- Form 1 → Form 2 (payment order issued within 1 month)
- Pay within 2 months of Form 2 (+ 2 months extension with 1% interest)
- Form 3 (payment confirmation)
- Form 4 (immunity certificate)

### Recommended Supporting Documents
Prepare a ZIP file containing:
- ITR acknowledgements (all years with gaps)
- 1042-S forms (showing dividend income and US tax)
- Brokerage statements (showing holdings)
- AIS reports (showing perquisite income was taxed)
- Cost basis / open lots reports

---

## IMPORTANT CAVEATS
1. This skill provides computation assistance only — NOT legal/tax advice
2. Users should consult a qualified CA/tax advisor before filing
3. FADS deadline is 31 December 2026 — cannot be filed after
4. Only ONE Form 1 can be filed (Q84) — but can be refiled before Form 2 is issued
5. Once Form 2 is issued, the declaration is final
6. For AYs where revised returns are still possible (within time limit), consider filing revised ITR instead of FADS — it's FREE vs paying FADS tax

