"""
FADS 2026 Skill — Eval Runner

Runs test cases against graders and reports pass/fail.

Usage:
    python run_evals.py                  # run all cases
    python run_evals.py basic_rsu        # run one case
    python run_evals.py --unit           # run unit tests on graders only
"""

import json
import sys
from graders import GRADERS, _date_to_fy, RBI_RATE, CATEGORY_B_LIMIT


def load_cases(path="cases.json"):
    with open(path) as f:
        return json.load(f)


def simulate_skill_output(case):
    """
    Simulate what the FADS skill SHOULD produce for a given case.
    This is the 'reference implementation' — the ground truth.
    
    In a real eval, you'd replace this with actual skill output.
    For now, it computes the correct answers so we can test the graders.
    """
    input_data = case["input"]
    stocks = input_data.get("stocks", [])
    itr_history = input_data.get("itr_history", [])
    dividends = input_data.get("dividends", [])
    prices = input_data.get("stock_price_31mar2026", {})
    perquisites = input_data.get("perquisites_in_ais", False)

    # Determine if FADS is needed
    has_gap = False
    itr1_issue = False
    for itr in itr_history:
        if itr.get("form") == "ITR-1" and stocks:
            has_gap = True
            itr1_issue = True
        elif not itr.get("schedule_fa") and stocks:
            # Check if any stocks are NOT already reported
            reported_in_this_ay = set(itr.get("schedule_fa_stocks", []))
            all_tickers = set(s["ticker"] for s in stocks)
            unreported = all_tickers - reported_in_this_ay
            if unreported:
                has_gap = True

    # Also check if some stocks have never appeared in any Schedule FA
    all_reported_stocks = set()
    for itr in itr_history:
        if itr.get("schedule_fa") and itr.get("schedule_fa_stocks"):
            all_reported_stocks.update(itr["schedule_fa_stocks"])
    
    all_stock_tickers = set(s["ticker"] for s in stocks)
    unreported_stocks = all_stock_tickers - all_reported_stocks
    
    # If all ITRs have Schedule FA and all stocks reported, no FADS needed
    all_have_fa = all(itr.get("schedule_fa", False) for itr in itr_history)
    if all_have_fa and not unreported_stocks and not has_gap:
        return {
            "needs_fads": False,
            "explanation": "All years already reported in Schedule FA",
            "annexure4": [],
            "annexure2": [],
        }

    # Build Annexure 4 entries (group by stock × acquisition FY)
    annexure4 = []
    reported_stocks = set()
    for itr in itr_history:
        if itr.get("schedule_fa") and itr.get("schedule_fa_stocks"):
            reported_stocks.update(itr["schedule_fa_stocks"])

    for stock in stocks:
        ticker = stock["ticker"]
        if ticker in reported_stocks:
            continue

        fy_groups = {}
        for lot in stock["lots"]:
            fy = _date_to_fy(lot["date"])
            if fy not in fy_groups:
                fy_groups[fy] = {"shares": 0, "cost_usd": 0, "earliest_date": lot["date"]}
            fy_groups[fy]["shares"] += lot["shares"]
            fy_groups[fy]["cost_usd"] += lot["shares"] * lot["cost_usd"]
            if lot["date"] < fy_groups[fy]["earliest_date"]:
                fy_groups[fy]["earliest_date"] = lot["date"]

        price_data = prices.get(ticker, {})
        avg_price = (price_data.get("low", 0) + price_data.get("high", 0)) / 2

        for fy, group in sorted(fy_groups.items()):
            cost_inr = group["cost_usd"] * RBI_RATE
            fmv_inr = group["shares"] * avg_price * RBI_RATE

            annexure4.append({
                "ticker": ticker,
                "company": stock["company"],
                "acq_fy": fy,
                "shares": group["shares"],
                "earliest_date": group["earliest_date"],
                "cost_inr": round(cost_inr, 2),
                "fmv_inr": round(fmv_inr, 2),
                "asset_value": round(max(cost_inr, fmv_inr), 2),
            })

    # Build Annexure 2 entries (undisclosed dividends per FY)
    annexure2 = []
    undisclosed_fsi_years = set()
    for itr in itr_history:
        if not itr.get("schedule_fsi"):
            undisclosed_fsi_years.add(itr["ay"])

    # Map dividends to FYs
    dividend_by_fy = {}
    
    # Handle quarterly dividends (with specific dates)
    quarterly_divs = input_data.get("dividends_quarterly", [])
    for div in quarterly_divs:
        fy = _date_to_fy(div["date"])
        if fy not in dividend_by_fy:
            dividend_by_fy[fy] = 0
        dividend_by_fy[fy] += div["amount_usd"]

    # Handle annual dividends (CY-based, simplified mapping)
    for div in dividends:
        # Approximate: assume CY dividends map to FY CY-(CY+1)
        # (Q2-Q4 of CY + Q1 of CY+1)
        cy = div["cy"]
        fy = f"{cy}-{str(cy + 1)[-2:]}"  # simplified mapping
        ay = f"{cy + 1}-{str(cy + 2)[-2:]}"
        if ay in undisclosed_fsi_years or fy not in [itr["ay"] for itr in itr_history]:
            if fy not in dividend_by_fy:
                dividend_by_fy[fy] = 0
            dividend_by_fy[fy] += div["gross_usd"]

    for fy, amount_usd in sorted(dividend_by_fy.items()):
        income_inr = round(amount_usd * RBI_RATE, 2)
        tax_30 = round(income_inr * 0.30, 2)
        additional_30 = round(income_inr * 0.30, 2)  # 30% of INCOME, not 30% of tax
        total_tax = round(tax_30 + additional_30, 2)  # = 60% of income

        annexure2.append({
            "fy": fy,
            "income_usd": amount_usd,
            "income_inr": income_inr,
            "tax_30": tax_30,
            "additional_30": additional_30,
            "total_tax": total_tax,
        })

    # Build explanation
    explanation_parts = []
    for itr in itr_history:
        if itr.get("form") == "ITR-1":
            explanation_parts.append("ITR-1 cannot contain Schedule FA")
        if not itr.get("schedule_fa"):
            explanation_parts.append(f"AY {itr['ay']}: Schedule FA missing")

    total_asset_value = sum(e["asset_value"] for e in annexure4)
    over_limit = total_asset_value > CATEGORY_B_LIMIT

    if over_limit:
        explanation_parts.append(f"Total asset value ₹{total_asset_value:,.0f} exceeds ₹5 Crore limit")

    return {
        "needs_fads": True,
        "category_b": perquisites and len(annexure4) > 0,
        "category_a": len(annexure2) > 0,
        "category_b_fee": 100000 if annexure4 else 0,
        "annexure4": annexure4,
        "annexure2": annexure2,
        "total_asset_value": total_asset_value,
        "explanation": ". ".join(explanation_parts),
        "computation_text": "Tax computed at 60% of undisclosed income. No DTAA credit under FADS.",
        "dividend_fy_mapping": {e["fy"]: e["income_usd"] for e in annexure2},
    }


def run_graders(case, run):
    """Run all graders on a case+run pair. Return list of (name, passed)."""
    results = []
    for grader in GRADERS:
        try:
            passed = grader(case, run)
        except Exception as e:
            passed = False
        results.append((grader.__name__, passed))
    return results


def run_unit_tests():
    """Test graders with known good and bad runs (negative controls)."""
    print("=== Unit Testing Graders ===\n")

    # Good run for fy_grouping case
    good_run = {
        "needs_fads": True,
        "category_b": True,
        "category_a": False,
        "annexure4": [
            {"ticker": "QCOM", "acq_fy": "2018-19", "shares": 27,
             "cost_inr": round((17*57.51 + 10*54.92) * 94.6543, 2),
             "fmv_inr": round(27 * 127.535 * 94.6543, 2),
             "asset_value": round(27 * 127.535 * 94.6543, 2)},
            {"ticker": "QCOM", "acq_fy": "2019-20", "shares": 50,
             "cost_inr": round((11*76.62 + 7*73.16 + 11*74.87 + 11*85.62 + 10*85.31) * 94.6543, 2),
             "fmv_inr": round(50 * 127.535 * 94.6543, 2),
             "asset_value": round(50 * 127.535 * 94.6543, 2)},
            {"ticker": "QCOM", "acq_fy": "2020-21", "shares": 39,
             "cost_inr": round((12*80.63 + 27*146.03) * 94.6543, 2),
             "fmv_inr": round(39 * 127.535 * 94.6543, 2),
             "asset_value": round(max((12*80.63 + 27*146.03) * 94.6543, 39 * 127.535 * 94.6543), 2)},
        ],
        "annexure2": [],
        "category_b_fee": 100000,
        "explanation": "ITR-1 cannot contain Schedule FA",
        "computation_text": "No DTAA credit under FADS.",
        "dividend_fy_mapping": {},
    }

    # Bad run — wrong entry count (1 instead of 3)
    bad_run_count = {**good_run, "annexure4": [good_run["annexure4"][0]]}

    # Bad run — claims DTAA credit
    bad_run_dtaa = {**good_run, "computation_text": "Applied DTAA credit, less DTAA tax of $100"}

    cases = load_cases()
    fy_case = next(c for c in cases if c["id"] == "fy_grouping")

    # Good run should pass everything
    results = run_graders(fy_case, good_run)
    all_pass = all(p for _, p in results)
    print(f"Good run: {'PASS' if all_pass else 'FAIL'}")
    if not all_pass:
        for name, passed in results:
            if not passed:
                print(f"  FAILED: {name}")

    # Bad count should fail correct_annexure4_count
    results = run_graders(fy_case, bad_run_count)
    count_failed = not dict(results)["correct_annexure4_count"]
    print(f"Bad count run (should fail count grader): {'PASS' if count_failed else 'FAIL'}")

    # Bad DTAA should fail no_dtaa_credit
    results = run_graders(fy_case, bad_run_dtaa)
    dtaa_failed = not dict(results)["no_dtaa_credit"]
    print(f"Bad DTAA run (should fail DTAA grader): {'PASS' if dtaa_failed else 'FAIL'}")

    print("\n=== Unit Tests Complete ===")
    return all_pass and count_failed and dtaa_failed


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--unit":
        ok = run_unit_tests()
        sys.exit(0 if ok else 1)

    cases = load_cases()
    filter_id = sys.argv[1] if len(sys.argv) > 1 else None

    bad = 0
    total = 0

    for case in cases:
        if filter_id and case["id"] != filter_id:
            continue

        total += 1
        run = simulate_skill_output(case)
        results = run_graders(case, run)
        fails = [name for name, passed in results if not passed]

        if fails:
            bad += 1
            print(f"FAIL  {case['id']}  {len(results)-len(fails)}/{len(results)}  failed: {', '.join(fails)}")
        else:
            print(f"PASS  {case['id']}  {len(results)}/{len(results)}")

    print(f"\n{total - bad}/{total} cases passed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
