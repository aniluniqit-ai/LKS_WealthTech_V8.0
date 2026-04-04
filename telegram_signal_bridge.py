"""Telegram group listener -> paper trading execution bridge.

Reads messages from configured Telegram groups and triggers paper BUY/SELL.
Requires Telethon at runtime: `pip install telethon`.
"""

from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from paper_dashboard_bot import PaperConfig, PaperTradingEngine


@dataclass
class TelegramListenerConfig:
    enabled: bool
    api_id: str
    api_hash: str
    phone: str
    session_name: str
    listen_groups: List[str]


@dataclass
class TradingRules:
    mode: str
    auto_trading: bool
    base_capital: float
    target: float
    stoploss: float
    max_trades_per_day: int


@dataclass
class AppConfig:
    telegram_listener: TelegramListenerConfig
    trading_rules: TradingRules
    telegram_alerts: Dict[str, Any]


def load_config(path: str) -> AppConfig:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))

    tl = raw["telegram_listener"]
    tr = raw["trading_rules"]
    return AppConfig(
        telegram_listener=TelegramListenerConfig(
            enabled=bool(tl.get("enabled", False)),
            api_id=str(tl.get("api_id", "")),
            api_hash=str(tl.get("api_hash", "")),
            phone=str(tl.get("phone", "")),
            session_name=str(tl.get("session_name", "lks_session")),
            listen_groups=list(tl.get("listen_groups", [])),
        ),
        trading_rules=TradingRules(
            mode=str(tr.get("mode", "PAPER")),
            auto_trading=bool(tr.get("auto_trading", True)),
            base_capital=float(tr.get("base_capital", 1000.0)),
            target=float(tr.get("target", 20.0)),
            stoploss=float(tr.get("stoploss", 10.0)),
            max_trades_per_day=int(tr.get("max_trades_per_day", 5)),
        ),
        telegram_alerts=raw.get("telegram_alerts", {}),
    )


def parse_trade_signal(text: str) -> Optional[Dict[str, Any]]:
    """Parses simple signals from text.

    Accepted examples:
    - BUY NIFTY
    - SELL BANKNIFTY QTY 2
    - Buy gold qty=1
    """
    if not text:
        return None

    up = text.upper()
    side_match = re.search(r"\b(BUY|SELL)\b", up)
    if not side_match:
        return None

    side = side_match.group(1)
    qty_match = re.search(r"\bQTY\s*[=:]?\s*(\d+)\b", up)
    qty = int(qty_match.group(1)) if qty_match else 1

    sym_match = re.search(r"\b(BUY|SELL)\b\s+([A-Z0-9_\-]+)", up)
    symbol = sym_match.group(2) if sym_match else "NIFTY-PAPER"

    return {"side": side, "qty": qty, "symbol": symbol}


async def run_listener(config_path: str = "config.json") -> None:
    cfg = load_config(config_path)
    if not cfg.telegram_listener.enabled:
        raise RuntimeError("telegram_listener.enabled is false")
    if cfg.trading_rules.mode.upper() != "PAPER":
        raise RuntimeError("Only PAPER mode supported in this bridge")

    try:
        from telethon import TelegramClient, events
    except ModuleNotFoundError as exc:
        raise RuntimeError("Telethon missing. Install with: pip install telethon") from exc

    paper_cfg = PaperConfig(
        start_capital=cfg.trading_rules.base_capital,
        paper_mode=True,
        qty_per_trade=1,
        telegram_bot_token=str(cfg.telegram_alerts.get("bot_token", "")),
        telegram_chat_id=str(cfg.telegram_alerts.get("my_chat_id", "")),
    )
    engine = PaperTradingEngine(paper_cfg)

    daily_count = 0
    max_trades = cfg.trading_rules.max_trades_per_day

    client = TelegramClient(
        cfg.telegram_listener.session_name,
        int(cfg.telegram_listener.api_id),
        cfg.telegram_listener.api_hash,
    )

    @client.on(events.NewMessage(chats=cfg.telegram_listener.listen_groups))
    async def handler(event):  # type: ignore[no-redef]
        nonlocal daily_count
        if not cfg.trading_rules.auto_trading:
            return
        if daily_count >= max_trades:
            return

        text = event.raw_text or ""
        parsed = parse_trade_signal(text)
        if not parsed:
            return

        ok = engine.execute_external_signal(parsed["side"], parsed["qty"], source="telegram")
        if ok:
            daily_count += 1
            print(
                f"Executed {parsed['side']} from group message. "
                f"Daily trades: {daily_count}/{max_trades}"
            )

    await client.start(phone=cfg.telegram_listener.phone)
    print("Telegram listener started. Reading configured groups...")
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(run_listener("config.json"))
