from ai_signal_scoring import score_signal
from option_chain_analytics import max_pain, oi_walls, pcr, synthetic_chain


def test_option_chain_metrics():
    chain = synthetic_chain(22500)
    metrics = {
        "pcr": pcr(chain),
        "max_pain": max_pain(chain),
        **oi_walls(chain),
    }
    assert metrics["pcr"] > 0
    assert metrics["max_pain"] > 0
    assert metrics["call_wall"] > 0


def test_ai_scoring_bias_output():
    ind = {"rsi": 60, "macd_hist": 0.5, "adx": 28}
    opt = {"pcr": 1.2, "max_pain": 22500, "call_wall": 22600, "put_wall": 22400}
    out = score_signal(ind, trend_strength=70, option_metrics=opt)
    assert 0 <= out["score"] <= 100
    assert out["bias"] in {"BUY", "SELL", "HOLD"}
