from options_risk_rules import can_enter_trade, lot_size_for_capital, capital_risk_ok


def test_entry_rule_10_points():
    assert can_enter_trade(10.0) is True
    assert can_enter_trade(9.99) is False


def test_lot_size_dynamic_after_10000():
    assert lot_size_for_capital(1000) == 1
    assert lot_size_for_capital(9999) == 1
    assert lot_size_for_capital(10000) == 1
    assert lot_size_for_capital(20000) == 2


def test_capital_safety():
    assert capital_risk_ok(capital=1000, stoploss_points=5, lot_size=1, point_value=1.0) is True
    assert capital_risk_ok(capital=1000, stoploss_points=100, lot_size=1, point_value=1.0) is False
