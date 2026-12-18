from typing import List, Dict, Any

import re

def parse_down_tiers(tiers_str: str) -> List[int]:
    tokens = re.findall(r"\$?[\d,]+", str(tiers_str))
    tiers = []
    for tok in tokens:
        digits = tok.replace("$", "").replace(",", "")
        if digits.isdigit():
            tiers.append(int(digits))
    return tiers if tiers else [5000, 10000, 15000]

def compute_monthly_payment(amount_financed: float, apr: float, term_months: int) -> float:
    if term_months <= 0 or amount_financed <= 0:
        return 0.0
    mr = (apr / 100.0) / 12.0
    if mr == 0:
        return amount_financed / term_months
    return amount_financed * (mr * (1 + mr) ** term_months) / ((1 + mr) ** term_months - 1)

def calculate_four_square(
    sell_v: float,
    trade_a: float,
    trade_p: float,
    gov_v: float,
    doc_v: float,
    rate_v: float,
    wv_cred: bool,
    tiers_str: str,
    terms: List[int],
) -> Dict[str, Any]:
    tiers = parse_down_tiers(tiers_str)
    base_down = tiers[0]
    taxable_amount = max(sell_v - (trade_a if wv_cred else 0.0), 0.0)
    total_tax = round(taxable_amount * 0.06, 2)
    net_trade = round(trade_a - trade_p, 2)
    amt_fin_base = round(max(sell_v + total_tax + gov_v + doc_v - net_trade - base_down, 0.0), 2)

    matrix = []
    for d_amt in tiers:
        af = max(sell_v + total_tax + gov_v + doc_v - net_trade - d_amt, 0.0)
        row_cells = []
        for term in terms:
            pmt = compute_monthly_payment(af, rate_v, term)
            row_cells.append({
                "term": term,
                "exact_payment": round(pmt, 2),
                "low": max(int(pmt - 10), 0),
                "high": int(pmt + 10),
            })
        matrix.append({"down_payment": d_amt, "amount_financed": round(af, 2), "payments": row_cells})

    return {
        "tiers": tiers,
        "base_down": base_down,
        "total_tax": total_tax,
        "net_trade": net_trade,
        "amt_fin_base": amt_fin_base,
        "matrix": matrix,
    }
