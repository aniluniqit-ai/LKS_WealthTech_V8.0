from advanced_indicator_engine import AdvancedIndicatorEngine
from strategy_engine import Candle


def test_indicator_engine_returns_expected_keys():
    candles = [
        Candle(100 + i, 101 + i, 99 + i, 100.5 + i, 1000 + i * 10)
        for i in range(40)
    ]
    out = AdvancedIndicatorEngine().compute(candles)
    required = {
        "rsi",
        "macd",
        "macd_signal",
        "macd_hist",
        "bb_upper",
        "bb_mid",
        "bb_lower",
        "atr",
        "stoch",
        "williams_r",
        "cci",
        "obv",
        "mfi",
        "adx",
    }
    assert required.issubset(set(out.keys()))
