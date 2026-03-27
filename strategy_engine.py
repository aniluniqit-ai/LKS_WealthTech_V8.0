"""Multi-strategy signal engine for intraday options paper trading."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class Candle:
    o: float
    h: float
    l: float
    c: float
    v: float = 0.0


def _ema(values: List[float], period: int) -> float:
    if not values:
        return 0.0
    k = 2 / (period + 1)
    ema_val = values[0]
    for val in values[1:]:
        ema_val = (val * k) + (ema_val * (1 - k))
    return ema_val


def _vwap(candles: List[Candle]) -> float:
    num = sum(((c.h + c.l + c.c) / 3) * max(c.v, 1.0) for c in candles)
    den = sum(max(c.v, 1.0) for c in candles)
    return num / den if den else 0.0


class StrategyEngine:
    """Top-3 intraday strategy combiner.

    1) Momentum breakout
    2) VWAP reclaim/reject
    3) EMA pullback continuation
    """

    def momentum_breakout(self, candles: List[Candle]) -> str:
        if len(candles) < 6:
            return "HOLD"
        recent = candles[-6:-1]
        last = candles[-1]
        prev_high = max(c.h for c in recent)
        prev_low = min(c.l for c in recent)
        if last.c > prev_high:
            return "BUY"
        if last.c < prev_low:
            return "SELL"
        return "HOLD"

    def vwap_reclaim(self, candles: List[Candle]) -> str:
        if len(candles) < 4:
            return "HOLD"
        vwap_val = _vwap(candles[-20:])
        prev = candles[-2]
        last = candles[-1]
        if prev.c < vwap_val and last.c > vwap_val:
            return "BUY"
        if prev.c > vwap_val and last.c < vwap_val:
            return "SELL"
        return "HOLD"

    def ema_pullback(self, candles: List[Candle]) -> str:
        closes = [c.c for c in candles]
        if len(closes) < 15:
            return "HOLD"
        fast = _ema(closes[-20:], 9)
        slow = _ema(closes[-30:], 21)
        last = closes[-1]
        if fast > slow and last >= fast:
            return "BUY"
        if fast < slow and last <= fast:
            return "SELL"
        return "HOLD"

    def combined_signal(self, candles: List[Candle]) -> Dict[str, str]:
        s1 = self.momentum_breakout(candles)
        s2 = self.vwap_reclaim(candles)
        s3 = self.ema_pullback(candles)
        votes = [s for s in [s1, s2, s3] if s != "HOLD"]
        final = "HOLD"
        if votes.count("BUY") >= 2:
            final = "BUY"
        elif votes.count("SELL") >= 2:
            final = "SELL"
        elif votes:
            final = votes[-1]
        return {
            "momentum_breakout": s1,
            "vwap_reclaim": s2,
            "ema_pullback": s3,
            "final": final,
        }


def candles_from_prices(prices: List[float]) -> List[Candle]:
    if len(prices) < 2:
        return [Candle(o=prices[0], h=prices[0], l=prices[0], c=prices[0], v=1.0)] if prices else []
    out: List[Candle] = []
    prev = prices[0]
    for idx, p in enumerate(prices[1:], start=1):
        h = max(prev, p)
        l = min(prev, p)
        out.append(Candle(o=prev, h=h, l=l, c=p, v=idx + 1))
        prev = p
    return out
