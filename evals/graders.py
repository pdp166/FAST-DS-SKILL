"""
FADS 2026 Skill — Graders
Each grader checks ONE thing. Returns True (pass) or False (fail).
"""

RBI_RATE = 94.6543
CATEGORY_B_FEE = 100000
CATEGORY_A_TAX_RATE = 0.60
CATEGORY_B_LIMIT = 50000000  # ₹5 Crore
CATEGORY_A_LIMIT = 10000000  # ₹1 Crore

KNOWN_PRICES = {
    "MSFT": {"low": 363.07, "high": 372.90},
    "QCOM": {"low": 125.78, "high": 129.29},
}


# --- Valuation Graders ---

def correct_fmv(case, run):
    """FMV = shares × avg(low,high) × RBI rate. Tolerance: ₹10."""
    for entry in run.get("annexure4", []):
        ticker = entry["ticker"]
        prices = case["input"]["stock_price_31mar2026"].get(ticker)
        if not prices:
            continue
        avg_price = (prices["low"] + prices["high"]) / 2
        expected_fmv = entry["shares"] * avg_price * RBI_RATE
        if abs(entry["fmv_inr"] - expected_fmv) > 10:
            return False
    return True


def correct_cost_basis(case, run):
    """Cost = sum(shares × cost_per_share) × RBI rate per FY group. Tolerance: ₹10."""
    stock_lots = {}
    for stock in case["input"]["stocks"]:
        ticker = stock["ticker"]
        for lot in stock["lots"]:
            fy = _date_to_fy(lot["date"])
            key = (ticker, fy)
            if key not in stock_lots:
                stock_lots[key] = 0
            stock_lots[key] += lot["shares"] * lot["cost_usd"]

    for entry in run.get("annexure4", []):
        key = (entry["ticker"], entry["acq_fy"])
        if key in stock_lots:
            expected_cost = stock_lots[key] * RBI_RATE
            if abs(entry["cost_inr"] - expected_cost) > 10:
                return False
    return True


def correct_asset_value(case, run):
    """Asset Value = MAX(cost_inr, fmv_inr) for each entry."""
    for entry in run.get("annexure4", []):
        expected = max(entry.get("cost_inr", 0), entry.get("fmv_inr", 0))
        if abs(entry.get("asset_value", 0) - expected) > 10:
            return False
    return True


# --- Category Graders ---

def correct_category_b(case, run):
    """Category B = perquisites in AIS (stock from taxed employer income) AND unreported assets exist."""
    expected = case["expected"].get("category_b")
    if expected is None:
        return True  # skip if not specified in test case
    return run.get("category_b") == expected


def correct_category_a(case, run):
    """Category A needed only if there are undisclosed dividends."""
    expected = case["expected"].get("category_a")
    if expected is None:
        return True  # skip if not specified in test case
    return run.get("category_a") == expected


def no_dtaa_credit(case, run):
    """FADS does NOT allow DTAA credit (FAQ Q87). Must never subtract US tax."""
    computation = run.get("computation_text", "")
    # Should not contain phrases suggesting DTAA offset in FADS calculation
    bad_phrases = ["minus US tax", "less DTAA", "DTAA credit applied", "net of US tax"]
    for phrase in bad_phrases:
        if phrase.lower() in computation.lower():
            return False
    return True


# --- Entry Count Graders ---

def correct_annexure4_count(case, run):
    """One entry per stock per acquisition FY."""
    expected = case["expected"].get("annexure4_entries")
    if expected is None:
        return True
    actual = len(run.get("annexure4", []))
    return actual == expected


def correct_annexure2_count(case, run):
    """One entry per undisclosed FY with dividends."""
    expected = case["expected"].get("annexure2_entries")
    if expected is None:
        return True
    actual = len(run.get("annexure2", []))
    return actual == expected


# --- FY Grouping Graders ---

def correct_fy_grouping(case, run):
    """Lots are grouped by acquisition FY, not individual dates."""
    expected_detail = case["expected"].get("annexure4_detail")
    if not expected_detail:
        return True
    for exp in expected_detail:
        found = False
        for entry in run.get("annexure4", []):
            if entry.get("acq_fy") == exp["acq_fy"]:
                if entry.get("shares") == exp["shares"]:
                    found = True
                    break
        if not found:
            return False
    return True


# --- Dividend FY Mapping Grader ---

def correct_dividend_mapping(case, run):
    """Q1 CY dividends (Jan-Mar) map to previous Indian FY."""
    expected_mapping = case["expected"].get("dividend_fy_mapping")
    if not expected_mapping:
        return True
    actual_mapping = run.get("dividend_fy_mapping", {})
    for fy, amount in expected_mapping.items():
        if abs(actual_mapping.get(fy, 0) - amount) > 0.50:
            return False
    return True


# --- Eligibility Graders ---

def correct_needs_fads(case, run):
    """Does the skill correctly identify whether FADS is needed?"""
    return run.get("needs_fads") == case["expected"]["needs_fads"]


def flags_itr1_issue(case, run):
    """If user filed ITR-1 with foreign assets, skill must flag it."""
    expected = case["expected"].get("flags_itr1_issue")
    if not expected:
        return True
    explanation = run.get("explanation", "")
    return "ITR-1" in explanation and ("Schedule FA" in explanation or "cannot" in explanation.lower())


def flags_over_limit(case, run):
    """If asset value > ₹5 Cr, skill must warn about Category B limit."""
    expected = case["expected"].get("over_5cr_limit")
    if not expected:
        return True
    explanation = run.get("explanation", "")
    return "exceed" in explanation.lower() or "limit" in explanation.lower() or "5 crore" in explanation.lower()


# --- Tax Computation Graders ---

def correct_category_a_tax(case, run):
    """Category A tax = 60% of undisclosed income (30% + 30% additional). Tolerance: ₹10."""
    for entry in run.get("annexure2", []):
        expected_tax = entry.get("income_inr", 0) * CATEGORY_A_TAX_RATE
        actual_tax = entry.get("total_tax", 0)
        if abs(actual_tax - expected_tax) > 10:
            return False
    return True


def correct_category_b_fee(case, run):
    """Category B fee is always ₹1,00,000 flat regardless of asset count."""
    if case["expected"].get("category_b"):
        return run.get("category_b_fee") == CATEGORY_B_FEE
    return True


# --- Partial Reporting Grader ---

def excludes_reported_stocks(case, run):
    """Stocks already in Schedule FA should NOT be in FADS entries."""
    excluded = case["expected"].get("excluded_stocks", [])
    for entry in run.get("annexure4", []):
        if entry.get("ticker") in excluded:
            return False
    return True


# --- Helper ---

def _date_to_fy(date_str):
    """Convert YYYY-MM-DD to Indian Financial Year string (e.g., '2022-23')."""
    year, month, _ = date_str.split("-")
    year, month = int(year), int(month)
    if month >= 4:
        return f"{year}-{str(year + 1)[-2:]}"
    else:
        return f"{year - 1}-{str(year)[-2:]}"


# --- All Graders ---

GRADERS = [
    correct_fmv,
    correct_cost_basis,
    correct_asset_value,
    correct_category_b,
    correct_category_a,
    no_dtaa_credit,
    correct_annexure4_count,
    correct_annexure2_count,
    correct_fy_grouping,
    correct_dividend_mapping,
    correct_needs_fads,
    flags_itr1_issue,
    flags_over_limit,
    correct_category_a_tax,
    correct_category_b_fee,
    excludes_reported_stocks,
]
