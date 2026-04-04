"""Option chain analytics helpers (PCR / MaxPain / OI walls)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class OptionStrike:
    strike: float
    call_oi: float
    put_oi: float


def pcr(strikes: List[OptionStrike]) -> float:
    call = sum(s.call_oi for s in strikes) or 1e-9
    put = sum(s.put_oi for s in strikes)
    return put / call


def oi_walls(strikes: List[OptionStrike]) -> Dict[str, float]:
    call_wall = max(strikes, key=lambda s: s.call_oi).strike if strikes else 0.0
    put_wall = max(strikes, key=lambda s: s.put_oi).strike if strikes else 0.0
    return {"call_wall": call_wall, "put_wall": put_wall}


def max_pain(strikes: List[OptionStrike]) -> float:
    if not strikes:
        return 0.0
    all_strikes = [s.strike for s in strikes]
    best = None
    best_loss = float("inf")
    for x in all_strikes:
        total = 0.0
        for s in strikes:
            call_loss = max(0.0, x - s.strike) * s.call_oi
            put_loss = max(0.0, s.strike - x) * s.put_oi
            total += call_loss + put_loss
        if total < best_loss:
            best_loss = total
            best = x
    return float(best or 0.0)


def synthetic_chain(spot: float, step: int = 50, levels: int = 5) -> List[OptionStrike]:
    base = round(spot / step) * step
    out: List[OptionStrike] = []
    for i in range(-levels, levels + 1):
        strike = base + i * step
        distance = abs(i)
        call_oi = max(100.0, 1000.0 - distance * 120.0)
        put_oi = max(100.0, 950.0 - distance * 100.0)
        out.append(OptionStrike(strike=float(strike), call_oi=call_oi, put_oi=put_oi))
    return out
