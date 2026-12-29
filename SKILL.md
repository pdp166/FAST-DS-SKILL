---
name: "fads-2026"
description: "Compute FADS 2026 (Foreign Assets of Small Taxpayers Disclosure Scheme / FAST-DS) values for Indian taxpayers with unreported foreign assets. Guides through document collection, eligibility analysis, asset valuation, undisclosed income computation, and generates form-ready data for filing on the Income Tax portal. FAQs: https://www.incometaxindia.gov.in/documents/81799/15520974/FAST-DS-FAQs.pdf and https://www.incometaxindia.gov.in/documents/d/guest/supplementary-faqs-fast-ds-pdf"
---

# FADS 2026 / FAST-DS Computation Skill

## Overview
This skill helps Indian taxpayers (residents, RNOR, and NRIs who became residents) compute values for filing FADS 2026 (Foreign Assets of Small Taxpayers Disclosure Scheme) under Chapter IV of Finance Act, 2026 and Rule 5 of FADS Rules 2026. Deadline: **31 December 2026**.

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
- Need to check: Which form (ITR-1/2/3), Schedule FA presence, Schedule FSI, AssetOutIndiaFlag, ResidentialStatus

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
3. "What is your full name as it appears on your PAN card?" (for 'Held By' field)
4. "Were your foreign stocks acquired via employer stock plans (RSU/ESPP)? If yes, which company?"
5. "What are the stock tickers for your foreign holdings?" (e.g., MSFT, QCOM, GOOGL, AMZN)
6. "Were you an NRI at any point when you acquired these assets? If yes, in which years?"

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
- ResidentialStatus (Resident / Non-Resident / RNOR)
- ScheduleFA (present or absent, and entries if present)
- ScheduleFSI (present or absent, amounts if present)
- DividendGross / DividendInc amounts
- Any DTAA relief claimed (u/s 90/91)
- Assessee name (for 'Held By' field)
```

**Critical checks:**
- ITR-1 (SAHAJ) CANNOT contain Schedule FA — if user filed ITR-1 while holding foreign assets, that's a gap
- If AssetOutIndiaFlag = "NO" but user held foreign assets → Schedule FA was not filed
- Compare declared dividends vs actual foreign dividends (from 1042-S)
- If ResidentialStatus changed from Non-Resident to Resident → check Annexure 3 applicability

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
IMPORTANT: A single Tax Document PDF may contain MULTIPLE 1042-S forms
for DIFFERENT accounts. For example, E*Trade/Morgan Stanley may issue
separate 1042-S forms for:
- Stock plan account (RSU/ESPP shares)
- Brokerage account (direct holdings or transferred shares)
- Different withholding agent entities

Always parse ALL 1042-S forms within a PDF, not just the first one.
Check for:
- Multiple "Recipient Summary Statements" pages
- Different account numbers (Box 13k)
- Different withholding agent names (Box 12d)

Extract PER 1042-S form:
- Account Number (Box 13k) — to identify which account
- Withholding Agent Name (Box 12d) — to identify the entity
- Income Code (06 = Dividends, 01 = Interest, etc.)
- Gross Income (Box 2)
- Federal Tax Withheld (Box 7a)
- Tax Rate (Box 3b) — typically 25% for Indian residents
- Calendar year the form covers

Sum ALL 1042-S forms for the same stock to get the total dividend for that year.
Cross-check the total against AIS foreign assets section which also shows per-institution breakdowns.
```

For Open Lots / Cost Basis:
```
Extract per lot:
- Acquisition date
- Number of shares
- Cost basis per share (USD)
- Type (RSU/ESPP/Purchase) → maps to Security type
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

### Step 2.4 — Auto-Derive Form Fields
The following fields should be automatically derived — do NOT ask the user for these:

| Field | How to Derive |
|-------|--------------|
| **Issuer** | Company name from brokerage docs (e.g., "Microsoft Corporation") |
| **Security Type** | From lot type: RSU/ESPP → "Common Stock", Direct purchase → "Common Stock", Options → "Stock Options" |
| **Market** | From ticker: look up stock exchange. Common mappings: MSFT→NASDAQ, QCOM→NASDAQ, GOOGL→NASDAQ, AAPL→NASDAQ, AMZN→NASDAQ, META→NASDAQ, TSLA→NASDAQ, ORCL→NYSE, IBM→NYSE. If unknown, search online. |
| **Country** | From brokerage location, typically "United States" for US brokerages |
| **Held By** | User's full name from ITR JSON (AssesseeName) or PAN records |
| **Residential Status** | From ITR JSON ResidentialStatus field for the relevant AY |

**Only ask the user** if the field cannot be derived from any provided document.

---

## PHASE 3: Eligibility & Category Determination

### FADS Eligibility Criteria
The user is eligible if ALL of the following are true:
1. Indian tax resident (or was resident in the relevant years)
2. Holds/held foreign assets not reported in Schedule FA, OR has undisclosed foreign income
3. Total undisclosed asset value ≤ ₹5 Crore (for Category B) or ≤ ₹1 Crore (for Category A)
4. No pending prosecution under Black Money Act for the same assets

### ₹20 Lakh Threshold — Important Nuance
**FAQ Q67**: The ₹20 lakh relief applies ONLY to **foreign bank accounts**, NOT to shares, RSUs, or dividend income.

However, some CAs advise that if total foreign asset value never crossed ₹20 lakh in any missed year, the risk may be low. This is a **risk assessment**, not a legal exemption for shares. Present this to the user as:
- **Legally**: No ₹20L threshold exists for shares under FADS — all unreported foreign shares should be declared regardless of value
- **Practically**: A CA may advise that small-value holdings carry lower risk — but this is a CA's judgment call, not an official rule
- **Recommendation**: Always suggest the user consult their CA for a risk-based decision on small holdings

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

**Category — NRI-turned-Resident (Annexure 3)**
- Applies when: User was a Non-Resident Indian (NRI) or RNOR when they acquired foreign assets, later became Resident, and did NOT declare those pre-existing assets in Schedule FA after becoming Resident
- Evidence: ITR history showing ResidentialStatus change from NRI/RNOR → Resident
- Cost: Same as Category B — **₹1,00,000 flat fee**
- Use: **Annexure 3** of Form 1
- **Important**: Assets acquired while NRI are NOT undisclosed assets (Category A) — the income was earned abroad as NRI and may not have been taxable in India. Only the failure to report in Schedule FA after becoming Resident is the issue.

**How to identify Annexure 3 cases:**
1. Check ITR JSONs for ResidentialStatus across years
2. If status changed from "Non-Resident" or "RNOR" to "Resident"
3. And foreign assets held BEFORE the status change were not declared in Schedule FA AFTER becoming Resident
4. Those assets go in Annexure 3, not Annexure 4

**Most employer stock plan holders need Category B (Annexure 4):**
- Category B for the shares themselves (assets from taxed income)
- Category A (Annexure 2) for dividends earned on those shares (if not reported in ITR)
- Annexure 3 only if they were NRI when they first acquired the assets

### Year-by-Year Gap Analysis
Create a table showing for each FY:
| FY | ITR Form | Residential Status | Schedule FA? | Schedule FSI? | Foreign Assets Held? | Gap? | Annexure |
Build this from the ITR JSONs and brokerage documents.

---

## PHASE 4: Asset Valuation (Annexure 3 & 4)

### Entry Granularity — How Many Entries Per Stock?

**IMPORTANT: FAQ Q93 interpretation and entry strategy — confirmed by CA advice.**

Q93 states: "Where an asset has been held over multiple previous years, it needs to be entered only ONCE with the earliest year of acquisition and the fair market value as on the valuation date."

**What Q93 clearly means:**
- If you bought 10 shares in 2017 and held those SAME 10 shares through 2018, 2019, 2020...
- You enter those 10 shares ONCE with year 2017
- You do NOT repeat the same shares as separate entries for each year held

**What to do when shares are bought on DIFFERENT dates:**
Per CA advice: "Enter the 15 shares of 2019 and the 11 shares of 2020 as two entries, as Form 1 asks for the acquisition date, cost and financial year. But don't repeat them for every year you held them. Each lot is entered once, with its value as on 31 March 2026."

**Three possible approaches (from most granular to most consolidated):**

| Approach | Method | Example: 11 QCOM buys (Jan-Dec 2019) + 1 MSFT (Dec 2019) | Entries |
|----------|--------|-----------------------------------------------------------|---------|
| **A: Per purchase date** | One entry per individual buy/vest date | 11 QCOM entries + 1 MSFT entry | **12** |
| **B: Per FY** | Group by stock × Indian Financial Year | QCOM FY2018-19 + QCOM FY2019-20 + MSFT FY2019-20 | **3** |
| **C: Per stock** | One entry per stock ticker total | 1 QCOM + 1 MSFT | **2** |

**Default: Approach A (per purchase date) — recommended by CA**
- Each purchase/vest has an exact date and exact cost from brokerage records
- Matches one-to-one with brokerage transaction history
- Most defensible and verifiable
- Best for users with a manageable number of lots (< 20)

**Generate the Excel with Approach A (per purchase date) as the default output.**

**Then ask the user:** "Your report has [N] entries. Would you like to consolidate them by grouping purchases within the same Financial Year? This would reduce it to [M] entries."

**When to suggest consolidation (Approach B):**
- If a user has many lots (e.g., 30+ MSFT RSU vests), Approach A creates too many entries to manually type into the portal
- Approach B (per FY) groups within the same FY: sum shares, sum cost, use earliest date
- Still accurate and defensible — each FY's total matches the year's brokerage summary
- Explain to the user: "Within each FY, the individual lots are summed — the total cost is preserved, just the per-lot detail is merged"

**Approach C (per stock) is NOT recommended:**
- Mixes cost bases across years ($57 and $146 per share in one entry)
- Single acquisition date for multi-year purchases is misleading
- Harder to verify against brokerage records
- Only use if the user specifically requests it after understanding the trade-offs

**Example — QCOM with 9 lots across 3 FYs:**
```
Approach A (default): 9 entries — one per vest/ESPP purchase date
  05/20/2018: 17 shares @ $57.51
  11/20/2018: 10 shares @ $54.92
  05/20/2019: 11 shares @ $76.62
  07/31/2019:  7 shares @ $73.16 (ESPP)
  08/19/2019: 11 shares @ $74.87
  11/20/2019: 11 shares @ $85.62
  01/31/2020: 10 shares @ $85.31 (ESPP)
  05/20/2020: 12 shares @ $80.63
  11/20/2020: 27 shares @ $146.03

Approach B (consolidated by FY): 3 entries
  FY 2018-19: 27 shares, total cost $1,526.87, date=05/20/2018
  FY 2019-20: 50 shares, total cost $3,975.03, date=05/20/2019
  FY 2020-21: 39 shares, total cost $4,909.37, date=01/31/2020
```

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

### Stock Exchange Lookup (Automated)
Derive the market/exchange for each stock ticker. Common US stock exchanges:
- **NASDAQ**: MSFT, QCOM, GOOGL, GOOG, AAPL, AMZN, META, TSLA, NVDA, INTC, CSCO, ADBE, NFLX, PYPL, COST, PEP, AVGO, TXN, LRCX, KLAC, MRVL
- **NYSE**: IBM, ORCL, JPM, BAC, WMT, DIS, PFE, JNJ, V, MA, UNH, HD, CRM, GS, MS, GE
- If unknown, search online. Only ask user as last resort.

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
       Sum cost basis (USD) across all lots in that FY — this is TOTAL cost, not averaged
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

4. **Fill Annexure 4 (or 3) entry with ALL form fields (one per stock per acquisition FY):**
   ```
   - Issuer: [Company full name] (e.g., "Microsoft Corporation")
   - Number of Shares: [Shares acquired in this FY, can be fractional e.g., 7.8800]
   - Security Type: "Common Stock" (for RSU/ESPP/direct purchase)
   - Market: [Stock exchange] (e.g., "NASDAQ" or "NYSE")
   - Country: "United States" (or relevant country)
   - Held By: [User's full name from PAN/ITR]
   - Cost of Acquisition (₹): [Total cost INR for this FY's lots]
   - Acquisition Date: [Earliest lot date in this FY, format DD/MM/YYYY]
   - Relevant Previous Year: [AY, e.g., "2024-25"]
   - Residential Status: [From ITR JSON for that AY — "Resident", "Non-Resident", or "RNOR"]
   - Rule 3(1)(c)(I) Value: [Market Value INR = shares × avg price × RBI rate]
   - Valuation Date: 31-03-2026
   - FMV: [Same as Rule 3(1)(c)(I) value for quoted shares]
   - Asset Value: [MAX of Cost and FMV]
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
- Additional amount @ 30% of income: [Amount × 0.30]
- Total: [Tax + Additional = 60% of income]
```

---

## PHASE 6: Summary & Tax Computation

### Generate Summary Table

```
CATEGORY B — Annexure 4 (Assets from taxed income)
================================================
| Issuer | Shares | Security | Market | Acq Date | AY | Cost (₹) | FMV (₹) | Asset Value |
| ---    | ---    | ---      | ---    | ---      |--- | ---      | ---     | ---         |
| Total  |        |          |        |          |    |          |         |             |

CATEGORY — Annexure 3 (NRI-acquired assets, if applicable)
==========================================================
| Issuer | Shares | Security | Market | Acq Date | AY | Cost (₹) | FMV (₹) | Asset Value |
| ---    | ---    | ---      | ---    | ---      |--- | ---      | ---     | ---         |

Fee: ₹1,00,000 (flat, covers Annexure 3 + 4 combined)
Eligibility: Total Asset Value must be ≤ ₹5,00,00,000

CATEGORY A — Annexure 2 (Undisclosed foreign income)
====================================================
| FY      | Income (INR) | Tax @30% | Additional @30% | Total @60% |
| ---     | ---          | ---      | ---             | ---        |
| Total   |              |          |                 |            |

GRAND TOTAL PAYABLE
===================
Category B/Annexure 3 fee:  ₹1,00,000
Category A tax:             ₹[computed]
TOTAL:                      ₹[sum]
```

### Generate Form-Ready Excel
Create an Excel file with sheets:
1. **Annexure 4 Entries** — Full form fields: Issuer, Shares, Security, Market, Country, Held By, Cost (₹), Acquisition Date, Relevant AY, Residential Status, Rule 3(1)(c)(I) Value, Valuation Date, FMV, Asset Value
2. **Annexure 3 Entries** — Same fields as Annexure 4 (only if NRI-acquired assets exist)
3. **Annexure 2 Entries** — Dividend income entries (one per undisclosed FY)
4. **Summary** — Total amounts, eligibility check, tax computation
5. **Supporting Data** — Lot-level details, dividend breakdown by quarter

---

## PHASE 7: Filing Guidance

### Form 1 Structure on IT Portal
1. **Part A**: Auto-filled (PAN, name, address)
2. **Part B**: Select categories (tick applicable ones)
   - Category A: if undisclosed income exists
   - Category B: if assets from taxed income not in Schedule FA
   - Also check Annexure 3 if NRI-acquired assets apply
3. **Annexure 1**: Undisclosed Assets (Category A) — skip unless assets themselves are undisclosed
4. **Annexure 2**: Undisclosed Foreign Income (Category A) — for dividends
5. **Annexure 3**: Assets acquired as NRI, not declared after becoming Resident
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
