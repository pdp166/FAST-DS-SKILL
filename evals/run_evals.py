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
from graders import GRADERS, _date_to_fy, RBI_RATE, CATEGORY_B_LIMIT, EXCHANGE_MAP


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

    # Merge dividends from multiple 1042-S forms into standard dividends list
    multi_1042s = input_data.get("dividends_from_1042s", [])
    if multi_1042s and not dividends:
        # Sum by CY + stock
        merged = {}
        for form in multi_1042s:
            key = (form["cy"], form["stock"])
            if key not in merged:
                merged[key] = {"cy": form["cy"], "stock": form["stock"], "gross_usd": 0, "us_tax_usd": 0}
            merged[key]["gross_usd"] += form["gross_usd"]
            merged[key]["us_tax_usd"] += form["us_tax_usd"]
        dividends = list(merged.values())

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
            "annexure3": [],
            "annexure4": [],
            "annexure2": [],
        }

    # Build Annexure 3 and 4 entries (group by stock × acquisition FY)
    annexure3 = []
    annexure4 = []
    reported_stocks = set()
    for itr in itr_history:
        if itr.get("schedule_fa") and itr.get("schedule_fa_stocks"):
            reported_stocks.update(itr["schedule_fa_stocks"])

    # Determine residential status per AY and find NRI→Resident transition
    residential_by_ay = {}
    was_nri = False
    became_resident_ay = None
    for itr in sorted(itr_history, key=lambda x: x["ay"]):
        status = itr.get("residential_status", "Resident")
        residential_by_ay[itr["ay"]] = status
        if status in ("Non-Resident", "RNOR"):
            was_nri = True
        elif was_nri and status == "Resident" and not became_resident_ay:
            became_resident_ay = itr["ay"]

    user_name = input_data.get("user_name", "")
    # Try to get name from ITR if not provided
    if not user_name:
        user_name = input_data.get("assessee_name", "")

    grouping = input_data.get("grouping", "per_purchase")  # default: per purchase date (CA recommended)

    for stock in stocks:
        ticker = stock["ticker"]
        if ticker in reported_stocks:
            continue

        price_data = prices.get(ticker, {})
        avg_price = (price_data.get("low", 0) + price_data.get("high", 0)) / 2
        market = EXCHANGE_MAP.get(ticker, "")

        # Determine security type from stock type
        stock_type = stock.get("type", "RSU")
        if stock_type in ("RSU", "ESPP", "RSU/ESPP", "Direct Purchase", "Restricted Stock"):
            security = "Common Stock"
        elif stock_type == "Options":
            security = "Stock Options"
        else:
            security = "Common Stock"

        def _get_res_status(fy):
            """Get residential status for a given FY."""
            res = residential_by_ay.get(fy, None)
            if res is None and itr_history:
                sorted_itrs = sorted(itr_history, key=lambda x: x["ay"])
                nearest = None
                for itr_item in sorted_itrs:
                    if itr_item["ay"] <= fy:
                        nearest = itr_item
                    elif nearest is None:
                        nearest = itr_item
                        break
                if nearest is None:
                    nearest = sorted_itrs[0]
                res = nearest.get("residential_status", "Resident")
            return res

        def _make_entry(shares, cost_usd, acq_date, fy):
            """Build a single Annexure entry with all form fields."""
            cost_inr = cost_usd * RBI_RATE
            fmv_inr = shares * avg_price * RBI_RATE
            y, m, d = acq_date.split("-")
            acq_date_fmt = f"{d}/{m}/{y}"
            res_status = _get_res_status(fy)
            return {
                "ticker": ticker,
                "issuer": stock["company"],
                "shares": shares,
                "security": security,
                "market": market,
                "country": "United States",
                "held_by": user_name,
                "acq_fy": fy,
                "acq_date": acq_date_fmt,
                "relevant_ay": fy,
                "residential_status": res_status,
                "cost_inr": round(cost_inr, 2),
                "rule3_value": round(fmv_inr, 2),
                "valuation_date": "31-03-2026",
                "fmv_inr": round(fmv_inr, 2),
                "fmv": round(fmv_inr, 2),
                "asset_value": round(max(cost_inr, fmv_inr), 2),
                "earliest_date": acq_date,
            }

        if grouping == "per_purchase":
            # Approach A: one entry per individual purchase/vest date
            for lot in stock["lots"]:
                fy = _date_to_fy(lot["date"])
                entry = _make_entry(lot["shares"], lot["shares"] * lot["cost_usd"], lot["date"], fy)
                res_status = _get_res_status(fy)
                if was_nri and res_status in ("Non-Resident", "RNOR"):
                    annexure3.append(entry)
                else:
                    annexure4.append(entry)
        else:
            # Approach B: group by FY
            fy_groups = {}
            for lot in stock["lots"]:
                fy = _date_to_fy(lot["date"])
                if fy not in fy_groups:
                    fy_groups[fy] = {"shares": 0, "cost_usd": 0, "earliest_date": lot["date"]}
                fy_groups[fy]["shares"] += lot["shares"]
                fy_groups[fy]["cost_usd"] += lot["shares"] * lot["cost_usd"]
                if lot["date"] < fy_groups[fy]["earliest_date"]:
                    fy_groups[fy]["earliest_date"] = lot["date"]

            for fy, group in sorted(fy_groups.items()):
                entry = _make_entry(group["shares"], group["cost_usd"], group["earliest_date"], fy)
                res_status = _get_res_status(fy)
                if was_nri and res_status in ("Non-Resident", "RNOR"):
                    annexure3.append(entry)
                else:
                    annexure4.append(entry)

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

    total_asset_value = sum(e["asset_value"] for e in annexure4) + sum(e["asset_value"] for e in annexure3)
    over_limit = total_asset_value > CATEGORY_B_LIMIT

    if over_limit:
        explanation_parts.append(f"Total asset value exceeds 5 Crore limit")

    if annexure3:
        explanation_parts.append("Assets acquired as NRI placed in Annexure 3")

    return {
        "needs_fads": True,
        "category_b": perquisites and len(annexure4) > 0,
        "category_a": len(annexure2) > 0,
        "category_b_fee": 100000 if (annexure4 or annexure3) else 0,
        "annexure3": annexure3,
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

    # Good run for fy_grouping case — includes all form fields
    _base_entry = {
        "issuer": "Qualcomm Inc", "security": "Common Stock", "market": "NASDAQ",
        "country": "United States", "held_by": "", "residential_status": "Resident",
        "rule3_value": 0, "valuation_date": "31-03-2026", "fmv": 0,
        "acq_date": "20/05/2018", "relevant_ay": "2018-19",
    }
    good_run = {
        "needs_fads": True,
        "category_b": True,
        "category_a": False,
        "annexure3": [],
        "annexure4": [
            {**_base_entry, "ticker": "QCOM", "acq_fy": "2018-19", "shares": 27,
             "cost_inr": round((17*57.51 + 10*54.92) * 94.6543, 2),
             "fmv_inr": round(27 * 127.535 * 94.6543, 2),
             "fmv": round(27 * 127.535 * 94.6543, 2),
             "rule3_value": round(27 * 127.535 * 94.6543, 2),
             "asset_value": round(27 * 127.535 * 94.6543, 2)},
            {**_base_entry, "ticker": "QCOM", "acq_fy": "2019-20", "shares": 50,
             "acq_date": "20/05/2019", "relevant_ay": "2019-20",
             "cost_inr": round((11*76.62 + 7*73.16 + 11*74.87 + 11*85.62 + 10*85.31) * 94.6543, 2),
             "fmv_inr": round(50 * 127.535 * 94.6543, 2),
             "fmv": round(50 * 127.535 * 94.6543, 2),
             "rule3_value": round(50 * 127.535 * 94.6543, 2),
             "asset_value": round(50 * 127.535 * 94.6543, 2)},
            {**_base_entry, "ticker": "QCOM", "acq_fy": "2020-21", "shares": 39,
             "acq_date": "20/05/2020", "relevant_ay": "2020-21",
             "cost_inr": round((12*80.63 + 27*146.03) * 94.6543, 2),
             "fmv_inr": round(39 * 127.535 * 94.6543, 2),
             "fmv": round(39 * 127.535 * 94.6543, 2),
             "rule3_value": round(39 * 127.535 * 94.6543, 2),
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
