"""Advanced technical indicator engine for analysis scoring."""

from __future__ import annotations

from statistics import mean, pstdev
from typing import Dict, List, Tuple

from strategy_engine import Candle


def _ema(values: List[float], period: int) -> float:
    if not values:
        return 0.0
    alpha = 2 / (period + 1)
    out = values[0]
    for v in values[1:]:
        out = alpha * v + (1 - alpha) * out
    return out


def rsi(closes: List[float], period: int = 14) -> float:
    if len(closes) < period + 1:
        return 50.0
    gains, losses = [], []
    for i in range(-period, 0):
        diff = closes[i] - closes[i - 1]
        gains.append(max(diff, 0))
        losses.append(abs(min(diff, 0)))
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def macd(closes: List[float]) -> Tuple[float, float, float]:
    if len(closes) < 35:
        return 0.0, 0.0, 0.0
    macd_line = _ema(closes[-60:], 12) - _ema(closes[-60:], 26)
    signal_line = _ema(closes[-35:], 9)
    hist = macd_line - signal_line
    return macd_line, signal_line, hist


def bollinger(closes: List[float], period: int = 20, k: float = 2.0) -> Tuple[float, float, float]:
    if len(closes) < period:
        base = closes[-1] if closes else 0.0
        return base, base, base
    window = closes[-period:]
    mid = mean(window)
    sd = pstdev(window)
    return mid + k * sd, mid, mid - k * sd


def atr(candles: List[Candle], period: int = 14) -> float:
    if len(candles) < period + 1:
        return 0.0
    trs = []
    for i in range(-period, 0):
        c = candles[i]
        prev_close = candles[i - 1].c
        tr = max(c.h - c.l, abs(c.h - prev_close), abs(c.l - prev_close))
        trs.append(tr)
    return sum(trs) / period


def stochastic(candles: List[Candle], period: int = 14) -> float:
    if len(candles) < period:
        return 50.0
    window = candles[-period:]
    hh = max(c.h for c in window)
    ll = min(c.l for c in window)
    close = candles[-1].c
    if hh == ll:
        return 50.0
    return ((close - ll) / (hh - ll)) * 100


def williams_r(candles: List[Candle], period: int = 14) -> float:
    if len(candles) < period:
        return -50.0
    window = candles[-period:]
    hh = max(c.h for c in window)
    ll = min(c.l for c in window)
    close = candles[-1].c
    if hh == ll:
        return -50.0
    return -100 * ((hh - close) / (hh - ll))


def cci(candles: List[Candle], period: int = 20) -> float:
    if len(candles) < period:
        return 0.0
    tp = [((c.h + c.l + c.c) / 3) for c in candles[-period:]]
    sma_tp = mean(tp)
    md = mean([abs(v - sma_tp) for v in tp]) or 1e-9
    return (tp[-1] - sma_tp) / (0.015 * md)


def obv(candles: List[Candle]) -> float:
    if len(candles) < 2:
        return 0.0
    value = 0.0
    for i in range(1, len(candles)):
        if candles[i].c > candles[i - 1].c:
            value += candles[i].v
        elif candles[i].c < candles[i - 1].c:
            value -= candles[i].v
    return value


def mfi(candles: List[Candle], period: int = 14) -> float:
    if len(candles) < period + 1:
        return 50.0
    pos_flow = 0.0
    neg_flow = 0.0
    for i in range(-period, 0):
        tp = (candles[i].h + candles[i].l + candles[i].c) / 3
        prev_tp = (candles[i - 1].h + candles[i - 1].l + candles[i - 1].c) / 3
        flow = tp * candles[i].v
        if tp > prev_tp:
            pos_flow += flow
        elif tp < prev_tp:
            neg_flow += flow
    if neg_flow == 0:
        return 100.0
    mr = pos_flow / neg_flow
    return 100 - (100 / (1 + mr))


def adx(candles: List[Candle], period: int = 14) -> float:
    # simplified directional trend strength proxy
    if len(candles) < period + 1:
        return 20.0
    up_moves = []
    down_moves = []
    for i in range(-period, 0):
        up = candles[i].h - candles[i - 1].h
        down = candles[i - 1].l - candles[i].l
        up_moves.append(max(up, 0.0))
        down_moves.append(max(down, 0.0))
    plus = sum(up_moves) / period
    minus = sum(down_moves) / period
    denom = plus + minus
    if denom == 0:
        return 10.0
    dx = abs(plus - minus) / denom * 100
    return dx


class AdvancedIndicatorEngine:
    def compute(self, candles: List[Candle]) -> Dict[str, float]:
        closes = [c.c for c in candles] if candles else []
        macd_line, macd_signal, macd_hist = macd(closes)
        bb_u, bb_m, bb_l = bollinger(closes)
        out = {
            "rsi": rsi(closes),
            "macd": macd_line,
            "macd_signal": macd_signal,
            "macd_hist": macd_hist,
            "bb_upper": bb_u,
            "bb_mid": bb_m,
            "bb_lower": bb_l,
            "atr": atr(candles),
            "stoch": stochastic(candles),
            "williams_r": williams_r(candles),
            "cci": cci(candles),
            "obv": obv(candles),
            "mfi": mfi(candles),
            "adx": adx(candles),
        }
        return {k: round(v, 4) for k, v in out.items()}
