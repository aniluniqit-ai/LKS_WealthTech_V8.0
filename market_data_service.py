"""Live market data adapter for Kotak Neo quotes API.

This module is intentionally read-only and can be used by paper/live engines.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Dict, List, Optional



SEGMENT_ALIASES = {
    "BSE EQUITY": "bse_cm",
    "NSE EQUITY": "nse_cm",
    "NSE F&O": "nse_fo",
    "BSE F&O": "bse_fo",
    "NSE CURRENCY": "cde_fo",
    "NSE COMMODITY": "nse_com",
    "COMMODITY MCX": "mcx_fo",
    "COMMODITY NSE": "nse_com",
    "F&ONSE/BSE": "nse_fo,bse_fo",
}


def segment_to_api_code(name: str) -> str:
    key = name.strip().upper()
    if key in SEGMENT_ALIASES:
        return SEGMENT_ALIASES[key]
    return name.strip().lower()


@dataclass
class KotakMarketDataConfig:
    base_url: str
    access_token: str


class KotakMarketDataClient:
    def __init__(self, cfg: KotakMarketDataConfig) -> None:
        self.cfg = cfg

    @staticmethod
    def build_quotes_url(base_url: str, queries: List[str], data_filter: str = "ltp") -> str:
        joined = ",".join(queries)
        return f"{base_url}/script-details/1.0/quotes/neosymbol/{joined}/{data_filter}"

    def get_quotes(self, queries: List[str], data_filter: str = "ltp") -> List[Dict]:
        url = self.build_quotes_url(self.cfg.base_url, queries, data_filter)
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": self.cfg.access_token,
                "Content-Type": "application/json",
            },
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))

    def get_ltp_map(self, queries: List[str]) -> Dict[str, float]:
        rows = self.get_quotes(queries, data_filter="ltp")
        out: Dict[str, float] = {}
        for row in rows:
            symbol = str(row.get("display_symbol") or row.get("exchange_token") or "")
            ltp_raw = row.get("ltp", "0")
            try:
                out[symbol] = float(ltp_raw)
            except (TypeError, ValueError):
                out[symbol] = 0.0
        return out


class HybridPriceFeed:
    """Returns live price when available, else fallback price."""

    def __init__(self, client: Optional[KotakMarketDataClient] = None) -> None:
        self.client = client

    def get_price(self, query: str, fallback_price: float) -> float:
        if not self.client:
            return fallback_price
        try:
            ltp_map = self.client.get_ltp_map([query])
            if not ltp_map:
                return fallback_price
            return list(ltp_map.values())[0]
        except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError):
            return fallback_price
