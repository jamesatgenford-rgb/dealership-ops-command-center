from core.desking import parse_down_tiers, compute_monthly_payment, calculate_four_square

def test_parse_down_tiers_valid_and_fallback():
    assert parse_down_tiers("$2,500, 5000, $10,000") == [2500, 5000, 10000]
    assert parse_down_tiers("invalid") == [5000, 10000, 15000]

def test_compute_monthly_payment_zero_apr_and_standard():
    assert compute_monthly_payment(36000.0, 0.0, 72) == 500.0
    pmt = compute_monthly_payment(50000.0, 6.0, 60)
    assert 966.0 < pmt < 967.0

def test_wv_trade_in_tax_credit_calculation():
    res_with_credit = calculate_four_square(
        sell_v=60000, trade_a=20000, trade_p=15000,
        gov_v=124, doc_v=575, rate_v=6.99,
        wv_cred=True, tiers_str="5000, 10000", terms=[60, 72],
    )
    assert res_with_credit["total_tax"] == 2400.0
    assert res_with_credit["net_trade"] == 5000.0

    res_no_credit = calculate_four_square(
        sell_v=60000, trade_a=20000, trade_p=15000,
        gov_v=124, doc_v=575, rate_v=6.99,
        wv_cred=False, tiers_str="5000, 10000", terms=[60, 72],
    )
    assert res_no_credit["total_tax"] == 3600.0
