"""AI-style signal scoring layer (deterministic weighted scoring)."""

from __future__ import annotations

from typing import Dict


def score_signal(indicators: Dict[str, float], trend_strength: float, option_metrics: Dict[str, float]) -> Dict[str, float | str]:
    score = 50.0

    rsi = indicators.get("rsi", 50.0)
    macd_hist = indicators.get("macd_hist", 0.0)
    adx = indicators.get("adx", 20.0)
    pcr = option_metrics.get("pcr", 1.0)

    if rsi > 55:
        score += 8
    elif rsi < 45:
        score -= 8

    if macd_hist > 0:
        score += 7
    elif macd_hist < 0:
        score -= 7

    score += min(15.0, max(-15.0, (trend_strength - 50) * 0.3))
    score += min(10.0, max(-10.0, (adx - 20) * 0.5))

    if pcr > 1.1:
        score += 5
    elif pcr < 0.9:
        score -= 5

    score = max(0.0, min(100.0, score))
    bias = "HOLD"
    if score >= 60:
        bias = "BUY"
    elif score <= 40:
        bias = "SELL"

    return {"score": round(score, 2), "bias": bias}
