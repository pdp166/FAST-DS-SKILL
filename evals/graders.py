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


EXCHANGE_MAP = {
    "MSFT": "NASDAQ", "QCOM": "NASDAQ", "GOOGL": "NASDAQ", "GOOG": "NASDAQ",
    "AAPL": "NASDAQ", "AMZN": "NASDAQ", "META": "NASDAQ", "TSLA": "NASDAQ",
    "NVDA": "NASDAQ", "INTC": "NASDAQ", "NFLX": "NASDAQ", "ADBE": "NASDAQ",
    "IBM": "NYSE", "ORCL": "NYSE", "JPM": "NYSE", "WMT": "NYSE",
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
    """Cost basis matches source data. Adapts to per-purchase or per-FY grouping."""
    grouping = case["input"].get("grouping", "per_purchase")
    all_entries = run.get("annexure4", []) + run.get("annexure3", [])

    if grouping == "per_purchase":
        # Each entry = one lot, cost = shares × cost_usd × RBI
        for stock in case["input"]["stocks"]:
            for lot in stock["lots"]:
                expected_cost = lot["shares"] * lot["cost_usd"] * RBI_RATE
                y, m, d = lot["date"].split("-")
                acq_date = f"{d}/{m}/{y}"
                for entry in all_entries:
                    if entry.get("ticker") == stock["ticker"] and entry.get("acq_date") == acq_date:
                        if abs(entry["cost_inr"] - expected_cost) > 10:
                            return False
        return True
    else:
        # Per-FY grouping
        stock_lots = {}
        for stock in case["input"]["stocks"]:
            for lot in stock["lots"]:
                fy = _date_to_fy(lot["date"])
                key = (stock["ticker"], fy)
                if key not in stock_lots:
                    stock_lots[key] = 0
                stock_lots[key] += lot["shares"] * lot["cost_usd"]
        for entry in all_entries:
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
    """Lots are grouped by acquisition FY, not individual dates. Only applies in per_fy mode."""
    expected_detail = case["expected"].get("annexure4_detail")
    if not expected_detail:
        return True
    grouping = case["input"].get("grouping", "per_purchase")
    if grouping != "per_fy":
        return True  # skip for per-purchase mode
    for exp in expected_detail:
        found = False
        for entry in run.get("annexure4", []):
            if entry.get("acq_fy") == exp.get("acq_fy"):
                if abs(entry.get("shares", 0) - exp["shares"]) < 0.01:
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


# --- Form Fields Graders ---

def has_all_form_fields(case, run):
    """Every Annexure 4/3 entry must have all required FADS form fields."""
    required_fields = [
        "issuer", "shares", "security", "market", "country",
        "cost_inr", "acq_date", "relevant_ay",
        "residential_status", "rule3_value", "valuation_date", "fmv", "asset_value"
    ]
    # held_by is required only if user_name was provided in input
    if case["input"].get("user_name"):
        required_fields.append("held_by")
    all_entries = run.get("annexure4", []) + run.get("annexure3", [])
    if not all_entries:
        return True
    for entry in all_entries:
        for field in required_fields:
            if field not in entry or entry[field] is None or entry[field] == "":
                return False
    return True


def correct_form_field_values(case, run):
    """Verify specific form field values when expected values are provided."""
    expected_fields = case["expected"].get("form_fields")
    if not expected_fields:
        return True
    all_entries = run.get("annexure4", []) + run.get("annexure3", [])
    if not all_entries:
        return False
    entry = all_entries[0]  # check first entry
    for field, expected_val in expected_fields.items():
        actual = entry.get(field)
        if actual is None:
            return False
        if isinstance(expected_val, (int, float)):
            if abs(float(actual) - float(expected_val)) > 0.01:
                return False
        elif str(actual) != str(expected_val):
            return False
    return True


def correct_market_exchange(case, run):
    """Stock exchange/market should match the ticker's actual exchange."""
    all_entries = run.get("annexure4", []) + run.get("annexure3", [])
    for entry in all_entries:
        ticker = entry.get("ticker", "")
        expected_market = EXCHANGE_MAP.get(ticker)
        if expected_market and entry.get("market"):
            if entry["market"].upper() != expected_market.upper():
                return False
    return True


def correct_security_type(case, run):
    """RSU/ESPP/Direct Purchase should map to 'Common Stock'."""
    all_entries = run.get("annexure4", []) + run.get("annexure3", [])
    for entry in all_entries:
        sec_type = entry.get("security", "")
        # RSU, ESPP, and direct stock purchases are all Common Stock
        if sec_type and sec_type not in ["Common Stock", "Stock Options", "Preferred Stock"]:
            return False
    return True


# --- NRI / Annexure 3 Graders ---

def correct_annexure_3_usage(case, run):
    """Assets acquired while NRI should go in Annexure 3, not Annexure 4."""
    expected = case["expected"].get("uses_annexure_3")
    if expected is None:
        return True
    if expected:
        return len(run.get("annexure3", [])) > 0
    else:
        return len(run.get("annexure3", [])) == 0


def correct_annexure3_count(case, run):
    """Check the number of Annexure 3 entries."""
    expected = case["expected"].get("annexure3_entries")
    if expected is None:
        return True
    return len(run.get("annexure3", [])) == expected


# --- Grouping Approach Graders ---

def correct_per_purchase_entries(case, run):
    """In per-purchase mode, each lot = one entry with its exact acquisition date."""
    expected_detail = case["expected"].get("annexure4_detail")
    if expected_detail is None or case["input"].get("grouping") != "per_purchase":
        return True
    entries = run.get("annexure4", []) + run.get("annexure3", [])
    for exp in expected_detail:
        found = False
        for entry in entries:
            if (entry.get("ticker") == exp["ticker"] and
                entry.get("acq_date") == exp.get("acq_date") and
                abs(entry.get("shares", 0) - exp["shares"]) < 0.01):
                found = True
                break
        if not found:
            return False
    return True


def correct_fy_consolidated_entries(case, run):
    """In per-FY mode, lots in same FY are merged into one entry per stock."""
    expected_detail = case["expected"].get("annexure4_detail")
    if expected_detail is None or case["input"].get("grouping") != "per_fy":
        return True
    entries = run.get("annexure4", []) + run.get("annexure3", [])
    for exp in expected_detail:
        found = False
        for entry in entries:
            ticker_match = exp.get("ticker") is None or entry.get("ticker") == exp.get("ticker")
            fy_match = entry.get("acq_fy") == exp.get("acq_fy")
            shares_match = abs(entry.get("shares", 0) - exp["shares"]) < 0.01
            if ticker_match and fy_match and shares_match:
                found = True
                break
        if not found:
            return False
    return True


def grouping_invariant_totals(case, run):
    """Total shares and total cost must be the same regardless of grouping approach."""
    expected = case["expected"].get("grouping_invariant")
    if not expected:
        return True
    entries = run.get("annexure4", []) + run.get("annexure3", [])
    total_shares = sum(e.get("shares", 0) for e in entries)
    total_cost = sum(e.get("cost_inr", 0) for e in entries)
    exp_shares = case["expected"].get("total_shares", 0)
    exp_cost = case["expected"].get("total_cost_inr_approx", 0)
    shares_ok = abs(total_shares - exp_shares) < 0.01
    cost_ok = abs(total_cost - exp_cost) < 100  # ₹100 tolerance for rounding
    return shares_ok and cost_ok


# --- Multi-1042S Grader ---

def sums_all_1042s_forms(case, run):
    """When multiple 1042-S forms exist for the same stock/year, all must be summed."""
    expected = case["expected"].get("must_sum_all_1042s")
    if not expected:
        return True
    forms = case["input"].get("dividends_from_1042s", [])
    if not forms:
        return True
    # Group by CY and stock, sum dividends
    cy_totals = {}
    for form in forms:
        key = (form["cy"], form["stock"])
        if key not in cy_totals:
            cy_totals[key] = {"gross": 0, "tax": 0, "count": 0}
        cy_totals[key]["gross"] += form["gross_usd"]
        cy_totals[key]["tax"] += form["us_tax_usd"]
        cy_totals[key]["count"] += 1
    # Verify expected totals
    exp_total_div = case["expected"].get("total_dividend_cy2023")
    exp_total_tax = case["expected"].get("total_us_tax_cy2023")
    exp_num_forms = case["expected"].get("num_1042s_forms")
    for key, totals in cy_totals.items():
        if exp_total_div is not None and abs(totals["gross"] - exp_total_div) > 0.01:
            return False
        if exp_total_tax is not None and abs(totals["tax"] - exp_total_tax) > 0.01:
            return False
        if exp_num_forms is not None and totals["count"] != exp_num_forms:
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
    has_all_form_fields,
    correct_form_field_values,
    correct_market_exchange,
    correct_security_type,
    correct_annexure_3_usage,
    correct_annexure3_count,
    correct_per_purchase_entries,
    correct_fy_consolidated_entries,
    grouping_invariant_totals,
    sums_all_1042s_forms,
]
