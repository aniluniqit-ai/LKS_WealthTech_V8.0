"""Core risk rules for intraday CE/PE paper strategy."""

from dataclasses import dataclass


@dataclass
class RiskConfig:
    min_expected_points: float = 10.0
    base_capital_threshold: float = 10000.0
    base_lot: int = 1
    max_capital_risk_pct: float = 2.0


def can_enter_trade(expected_move_points: float) -> bool:
    return expected_move_points >= 10.0


def lot_size_for_capital(capital: float, cfg: RiskConfig = RiskConfig()) -> int:
    if capital < cfg.base_capital_threshold:
        return cfg.base_lot
    dynamic = int(capital // cfg.base_capital_threshold)
    return max(cfg.base_lot, dynamic)


def capital_risk_ok(capital: float, stoploss_points: float, lot_size: int, point_value: float = 1.0, cfg: RiskConfig = RiskConfig()) -> bool:
    max_risk = capital * (cfg.max_capital_risk_pct / 100)
    trade_risk = stoploss_points * lot_size * point_value
    return trade_risk <= max_risk
