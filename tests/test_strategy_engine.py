from strategy_engine import Candle, StrategyEngine, candles_from_prices


def test_candles_from_prices():
    candles = candles_from_prices([100, 102, 101])
    assert len(candles) == 2
    assert candles[0].o == 100
    assert candles[0].c == 102


def test_combined_signal_has_keys():
    engine = StrategyEngine()
    candles = [
        Candle(100, 101, 99, 100, 10),
        Candle(100, 102, 99, 101, 11),
        Candle(101, 103, 100, 102, 12),
        Candle(102, 104, 101, 103, 13),
        Candle(103, 105, 102, 104, 14),
        Candle(104, 106, 103, 105, 15),
        Candle(105, 107, 104, 106, 16),
        Candle(106, 108, 105, 107, 17),
        Candle(107, 109, 106, 108, 18),
        Candle(108, 110, 107, 109, 19),
        Candle(109, 111, 108, 110, 20),
        Candle(110, 112, 109, 111, 21),
        Candle(111, 113, 110, 112, 22),
        Candle(112, 114, 111, 113, 23),
        Candle(113, 115, 112, 114, 24),
    ]
    out = engine.combined_signal(candles)
    assert "final" in out
    assert out["final"] in {"BUY", "SELL", "HOLD"}
