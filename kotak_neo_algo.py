"""Kotak Neo auto-login + auto-trading skeleton.

⚠️ Use at your own risk. Test in paper mode first.
"""

from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional



LOG = logging.getLogger("kotak_neo_algo")


@dataclass
class KotakConfig:
    access_token: str
    mobile_number: str
    ucc: str
    mpin: str
    totp_secret: str
    neo_fin_key: str = "neotradeapi"
    product_code: str = "MIS"
    exchange_segment: str = "nse_cm"
    trading_symbol: str = "ITBEES-EQ"
    quantity: int = 1
    dry_run: bool = True

    @staticmethod
    def from_env() -> "KotakConfig":
        required = [
            "KOTAK_ACCESS_TOKEN",
            "KOTAK_MOBILE_NUMBER",
            "KOTAK_UCC",
            "KOTAK_MPIN",
            "KOTAK_TOTP_SECRET",
        ]
        missing = [k for k in required if not os.getenv(k)]
        if missing:
            raise ValueError(f"Missing env vars: {', '.join(missing)}")

        return KotakConfig(
            access_token=os.environ["KOTAK_ACCESS_TOKEN"],
            mobile_number=os.environ["KOTAK_MOBILE_NUMBER"],
            ucc=os.environ["KOTAK_UCC"],
            mpin=os.environ["KOTAK_MPIN"],
            totp_secret=os.environ["KOTAK_TOTP_SECRET"],
            product_code=os.getenv("KOTAK_PRODUCT_CODE", "MIS"),
            exchange_segment=os.getenv("KOTAK_EXCHANGE_SEGMENT", "nse_cm"),
            trading_symbol=os.getenv("KOTAK_TRADING_SYMBOL", "ITBEES-EQ"),
            quantity=int(os.getenv("KOTAK_QTY", "1")),
            dry_run=os.getenv("KOTAK_DRY_RUN", "true").lower() == "true",
        )


class KotakNeoClient:
    def __init__(self, cfg: KotakConfig, session: Optional[Any] = None) -> None:
        self.cfg = cfg
        if session is None:
            try:
                import requests
            except ModuleNotFoundError as exc:
                raise RuntimeError("requests is required. Install dependencies via pip install -r requirements.txt") from exc
            self.http = requests.Session()
        else:
            self.http = session
        self.base_url: Optional[str] = None
        self.trade_token: Optional[str] = None
        self.session_sid: Optional[str] = None

    def _login_headers(self) -> Dict[str, str]:
        return {
            "Authorization": self.cfg.access_token,
            "neo-fin-key": self.cfg.neo_fin_key,
            "Content-Type": "application/json",
        }

    def _post_login_headers(self) -> Dict[str, str]:
        if not self.trade_token or not self.session_sid:
            raise RuntimeError("No active trade session")
        return {
            "Auth": self.trade_token,
            "Sid": self.session_sid,
            "neo-fin-key": self.cfg.neo_fin_key,
            "Content-Type": "application/x-www-form-urlencoded",
            "accept": "application/json",
        }

    def login(self) -> None:
        try:
            import pyotp
        except ModuleNotFoundError as exc:
            raise RuntimeError("pyotp is required. Install dependencies via pip install -r requirements.txt") from exc

        totp_code = pyotp.TOTP(self.cfg.totp_secret).now()
        LOG.info("Generated TOTP at %s", datetime.now(timezone.utc).isoformat())

        login_payload = {
            "mobileNumber": self.cfg.mobile_number,
            "ucc": self.cfg.ucc,
            "totp": totp_code,
        }
        login_url = "https://mis.kotaksecurities.com/login/1.0/tradeApiLogin"
        r1 = self.http.post(login_url, headers=self._login_headers(), json=login_payload, timeout=15)
        r1.raise_for_status()
        d1 = r1.json().get("data", {})

        view_token = d1.get("token")
        view_sid = d1.get("sid")
        if not view_token or not view_sid:
            raise RuntimeError(f"TOTP login failed: {r1.text}")

        validate_headers = self._login_headers() | {"Auth": view_token, "sid": view_sid}
        validate_payload = {"mpin": self.cfg.mpin}
        validate_url = "https://mis.kotaksecurities.com/login/1.0/tradeApiValidate"
        r2 = self.http.post(validate_url, headers=validate_headers, json=validate_payload, timeout=15)
        r2.raise_for_status()
        d2 = r2.json().get("data", {})

        self.trade_token = d2.get("token")
        self.session_sid = d2.get("sid")
        self.base_url = d2.get("baseUrl")
        if not all([self.trade_token, self.session_sid, self.base_url]):
            raise RuntimeError(f"MPIN validation failed: {r2.text}")

        LOG.info("Trade session ready. baseUrl=%s", self.base_url)

    def place_order(self, side: str, qty: Optional[int] = None) -> Dict[str, Any]:
        if self.cfg.dry_run:
            LOG.warning("DRY_RUN enabled. Skipping live order placement.")
            return {"stat": "DryRun", "side": side, "qty": qty or self.cfg.quantity}

        payload = {
            "am": "NO",
            "dq": "0",
            "es": self.cfg.exchange_segment,
            "mp": "0",
            "pc": self.cfg.product_code,
            "pf": "N",
            "pr": "0",
            "pt": "MKT",
            "qt": str(qty or self.cfg.quantity),
            "rt": "DAY",
            "tp": "0",
            "ts": self.cfg.trading_symbol,
            "tt": "B" if side.upper() == "BUY" else "S",
        }
        data = {"jData": json.dumps(payload)}
        assert self.base_url
        url = f"{self.base_url}/quick/order/rule/ms/place"
        res = self.http.post(url, headers=self._post_login_headers(), data=data, timeout=15)
        res.raise_for_status()
        return res.json()


def simple_signal() -> str:
    """Replace with your strategy logic.

    Return one of: BUY / SELL / HOLD.
    """
    minute = datetime.now().minute
    if minute % 15 == 0:
        return "BUY"
    return "HOLD"


def run_bot(signal_fn: Callable[[], str], poll_seconds: int = 30) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    cfg = KotakConfig.from_env()
    client = KotakNeoClient(cfg)
    client.login()

    while True:
        signal = signal_fn().upper()
        LOG.info("Signal=%s", signal)

        if signal in {"BUY", "SELL"}:
            try:
                response = client.place_order(signal)
                LOG.info("Order response: %s", response)
            except Exception as exc:  # keep process alive
                LOG.exception("Order placement failed: %s", exc)

        time.sleep(poll_seconds)


if __name__ == "__main__":
    run_bot(simple_signal)
