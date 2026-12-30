# FADS 2026 / FAST-DS Computation Skill

An AI skill that helps Indian tax residents compute and prepare their **FADS 2026** (Foreign Assets of Small Taxpayers Disclosure Scheme) filing for unreported foreign assets and income. Works with Microsoft Scout, Claude Desktop, Cursor, VS Code, and any MCP-compatible AI assistant.

## Who Is This For?

Anyone in India who:
- Holds **US stocks** via employer plans (RSU/ESPP) from companies like Microsoft, Google, Amazon, Qualcomm, Apple, Meta, etc.
- Has a **foreign brokerage account** (Fidelity, E*Trade, Charles Schwab, etc.)
- Did **NOT report** these assets in **Schedule FA** of their Indian Income Tax Return (ITR)
- Wants to come clean before the **31 December 2026** deadline

## What Does It Do?

| Phase | Description |
|-------|-------------|
| 1. Document Collection | Guides you on what documents to gather and from where |
| 2. Document Analysis | Parses ITR JSONs, 1042-S forms, brokerage statements, and AIS reports |
| 3. Eligibility Check | Determines your FADS category and builds a year-by-year gap analysis |
| 4. Asset Valuation | Computes Annexure 4 values (stock FMV on 31-Mar-2026) |
| 5. Income Computation | Computes Annexure 2 values (undisclosed dividend income) |
| 6. Summary & Tax | Generates totals, tax payable, and a form-ready Excel file |
| 7. Browser-Assisted Filing | Optionally auto-fills the IT portal form via Playwright (saves as draft only) |

## Quick Start

1. Copy the `fads-2026` folder to your AI assistant's custom skills folder
2. Invoke the skill (e.g., `/fads-2026` or ask your assistant to run the FADS 2026 skill)
3. Follow the prompts to upload your documents
4. Review the computed values and form-ready Excel
5. Optionally, let the skill fill the form on the IT portal (browser-assisted mode)

## Compatibility

| Platform | How to Use | Browser Filing? |
|----------|-----------|----------------|
| **Microsoft Scout** | Copy to `~/.scout/m-skills/fads-2026/` | ✅ Built-in |
| **Claude Desktop** | Add `SKILL.md` as project knowledge | ✅ With Playwright MCP |
| **Cursor / VS Code** | Add as context file | ✅ With Playwright MCP |
| **Any MCP client** | Load as custom instructions | ✅ With Playwright MCP |

### Playwright Setup (for browser-assisted filing outside Scout)
```bash
# Install Playwright MCP server
npm install -g @playwright/mcp
```

Add to your MCP client config:
```json
{
  "mcpServers": {
    "playwright": {
      "command": "npx",
      "args": ["@playwright/mcp@latest"]
    }
  }
}
```
Reference: https://github.com/microsoft/playwright-mcp

If Playwright is not available, the skill works in **manual mode** — generates an Excel and provides step-by-step instructions.

## Documents You'll Need

Gather these **before** starting the skill:

### From Income Tax Portal (incometax.gov.in)
| Document | How to Get |
|----------|-----------|
| ITR JSON files (all available AYs) | e-File → View Filed Returns → Download JSON |
| AIS Reports (PDF or JSON) | Services → Annual Information Statement → Download |

### From Fidelity (netbenefits.fidelity.com)
| Document | How to Get |
|----------|-----------|
| Year-End Reports (all years) | Statements → Year-End Reports |
| Form 1042-S (all years) | Tax Forms / Statements → Tax Documents |
| Open Lots / Cost Basis CSV | Positions → MSFT → View Lots → Export CSV |

### From E*Trade / Morgan Stanley (us.etrade.com)
| Document | How to Get |
|----------|-----------|
| Client Statements (Dec of each year) | Documents → Statements → Account Statements |
| Form 1042-S (all years) | Documents → Tax Documents |
| Vesting / Lot Details | Stock Plan → Holdings → Lot Details / Cost Basis |

> **Stock prices on the valuation date (31-Mar-2026) are looked up automatically** — you don't need to provide them.

## Key Concepts

### Two Categories of Disclosure

| Category | What It Covers | Cost | Form Section |
|----------|---------------|------|-------------|
| **B** | Stocks acquired via RSU/ESPP where vesting income was **already taxed** as salary, but not reported in Schedule FA | **₹1,00,000 flat fee** (all assets, all years) | Annexure 4 |
| **A** | Foreign dividend income that was **never reported** in any ITR | **60%** of undisclosed income (30% tax + 30% additional) | Annexure 2 |

Most employer stock plan holders need **both** categories.

### Entry Strategy (FAQ Q93)

FAQ Q93 says assets held over multiple years need only one entry. However, the guidance is ambiguous about shares purchased at different times. The skill recommends:

- **One entry per stock per acquisition Financial Year** (safest approach)
- Consolidate all lots within the same FY into one entry
- The skill presents both options and lets you choose

### Key Rules

| Rule | Source |
|------|--------|
| Valuation date: 31 March 2026 | FADS Rules 2026 |
| RBI exchange rate: ₹94.6543/USD | FAQ Q55 (30-Mar-2026 rate) |
| ₹20L relief applies only to bank accounts, NOT shares | FAQ Q67 |
| No DTAA tax credit under FADS | FAQ Q87 |
| ₹1L flat fee covers ALL Category B assets across ALL years | FAQ Q82-83 |
| Only ONE Form 1 can be filed (can refile before Form 2) | FAQ Q84 |
| Deadline: 31 December 2026 | Finance Act, 2026 |

## Post-Filing Timeline

```
Form 1 (you file)
    ↓
Form 2 (IT dept issues payment order — within 1 month)
    ↓
Payment (within 2 months of Form 2, +2 months with 1% interest)
    ↓
Form 3 (payment confirmation)
    ↓
Form 4 (immunity certificate — you're done! ✅)
```

## Important Caveats

- ⚠️ This skill provides **computation assistance only** — it is NOT legal or tax advice
- Consult a qualified **Chartered Accountant (CA)** before filing
- FADS deadline is **31 December 2026** — cannot be filed after
- For recent AYs where **revised returns** are still possible, consider filing a revised ITR instead — it's **free** vs paying FADS tax
- Once Form 2 is issued by the IT department, the declaration is **final**

## References

- [FADS 2026 on Income Tax Portal](https://www.incometax.gov.in) — File Form 1 here
- [FAST-DS FAQs (Q1-Q50)](https://www.incometaxindia.gov.in/documents/81799/15520974/FAST-DS-FAQs.pdf) — CBDT official FAQ
- [Supplementary FAQs (Q51-Q93)](https://www.incometaxindia.gov.in/documents/d/guest/supplementary-faqs-fast-ds-pdf) — CBDT supplementary FAQ
- [RBI Reference Rates](https://www.rbi.org.in) — USD/INR exchange rates

## License

This skill is provided as-is for personal use. No warranty or guarantee of accuracy. Always verify computations with a tax professional.
