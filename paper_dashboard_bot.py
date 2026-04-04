"""Paper trading dashboard bot with compounding capital and Telegram alerts.

- Starts in paper mode by default.
- Initial capital defaults to 1000.
- Trades are simulated (no real Kotak order execution).
- Exports logs to JSON + CSV (Excel compatible CSV).
"""

from __future__ import annotations

import csv
import json
import os
import random
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional
from zoneinfo import ZoneInfo

from strategy_engine import StrategyEngine, candles_from_prices
from options_risk_rules import capital_risk_ok, lot_size_for_capital
from learning_store import LearningConfig, LearningStore
from advanced_indicator_engine import AdvancedIndicatorEngine
from market_data_service import HybridPriceFeed, KotakMarketDataClient, KotakMarketDataConfig
from option_chain_analytics import max_pain, oi_walls, pcr, synthetic_chain
from ai_signal_scoring import score_signal
from report_exporter import export_daily_report

MANTRAS = [
    "॥ ॐ श्री गणेशाय नमः ॥",
    "॥ श्री शिवाय नमस्तुभ्यं ॥",
    "॥ जय श्री सांवरीया सेठ जी ॥",
    "॥ लक्ष्मी कुबेर की कृपा ॥",
    "॥ शुभं करोति कल्याणं ॥",
    "॥ शत्रुबुद्धि विनाशाय ॥",
]


@dataclass
class PaperConfig:
    symbol: str = "NIFTY-PAPER"
    start_capital: float = 1000.0
    paper_mode: bool = True
    qty_per_trade: int = 1
    poll_seconds: int = 5
    data_dir: str = "data"
    csv_path: str = "data/trades.csv"
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    strategy_mode: str = "sma"
    dynamic_lot: bool = True
    min_trend_for_scale: float = 25.0
    stoploss_points: float = 10.0
    learning_enabled: bool = True
    learning_db_path: str = "data/learning.db"
    learning_fallback_dir: str = "data/fallback"
    advanced_analysis_enabled: bool = True
    live_ltp_enabled: bool = True
    live_base_url: str = ""
    live_access_token: str = ""
    live_primary_query: str = "nse_cm|Nifty 50"
    live_watchlist: str = "nse_cm|Nifty 50,nse_cm|Nifty Bank,bse_cm|SENSEX"
    option_chain_enabled: bool = True
    timezone_name: str = "Asia/Kolkata"
    market_open: str = "09:15"
    market_close: str = "15:30"
    auto_stop_at_close: bool = True

    @staticmethod
    def from_env() -> "PaperConfig":
        return PaperConfig(
            symbol=os.getenv("PAPER_SYMBOL", "NIFTY-PAPER"),
            start_capital=float(os.getenv("PAPER_START_CAPITAL", "1000")),
            paper_mode=os.getenv("PAPER_MODE", "true").lower() == "true",
            qty_per_trade=int(os.getenv("PAPER_QTY_PER_TRADE", "1")),
            poll_seconds=int(os.getenv("PAPER_POLL_SECONDS", "5")),
            data_dir=os.getenv("PAPER_DATA_DIR", "data"),
            csv_path=os.getenv("PAPER_CSV_PATH", "data/trades.csv"),
            telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
            telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", ""),
            strategy_mode=os.getenv("PAPER_STRATEGY_MODE", "sma"),
            dynamic_lot=os.getenv("PAPER_DYNAMIC_LOT", "true").lower() == "true",
            min_trend_for_scale=float(os.getenv("PAPER_MIN_TREND_FOR_SCALE", "25")),
            stoploss_points=float(os.getenv("PAPER_STOPLOSS_POINTS", "10")),
            learning_enabled=os.getenv("PAPER_LEARNING_ENABLED", "true").lower() == "true",
            learning_db_path=os.getenv("PAPER_LEARNING_DB_PATH", "data/learning.db"),
            learning_fallback_dir=os.getenv("PAPER_LEARNING_FALLBACK_DIR", "data/fallback"),
            advanced_analysis_enabled=os.getenv("PAPER_ADV_ANALYSIS_ENABLED", "true").lower() == "true",
            live_ltp_enabled=os.getenv("PAPER_LIVE_LTP_ENABLED", "true").lower() == "true",
            live_base_url=os.getenv("KOTAK_BASE_URL", ""),
            live_access_token=os.getenv("KOTAK_ACCESS_TOKEN", ""),
            live_primary_query=os.getenv("PAPER_LIVE_PRIMARY_QUERY", "nse_cm|Nifty 50"),
            live_watchlist=os.getenv("PAPER_LIVE_WATCHLIST", "nse_cm|Nifty 50,nse_cm|Nifty Bank,bse_cm|SENSEX"),
            option_chain_enabled=os.getenv("PAPER_OPTION_CHAIN_ENABLED", "true").lower() == "true",
            timezone_name=os.getenv("PAPER_TIMEZONE", "Asia/Kolkata"),
            market_open=os.getenv("PAPER_MARKET_OPEN", "09:15"),
            market_close=os.getenv("PAPER_MARKET_CLOSE", "15:30"),
            auto_stop_at_close=os.getenv("PAPER_AUTO_STOP_AT_CLOSE", "true").lower() == "true",
        )


@dataclass
class PaperState:
    capital: float
    position_qty: int = 0
    avg_buy_price: float = 0.0
    realized_pnl: float = 0.0
    last_price: float = 100.0
    price_series: List[float] = field(default_factory=lambda: [100.0])


class TelegramNotifier:
    def __init__(self, token: str, chat_id: str) -> None:
        self.token = token
        self.chat_id = chat_id

    @property
    def enabled(self) -> bool:
        return bool(self.token and self.chat_id)

    def send(self, text: str) -> None:
        if not self.enabled:
            return
        payload = urllib.parse.urlencode({"chat_id": self.chat_id, "text": text}).encode("utf-8")
        url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        req = urllib.request.Request(url, data=payload, method="POST")
        with urllib.request.urlopen(req, timeout=10):
            pass


class PaperTradingEngine:
    def __init__(self, cfg: PaperConfig) -> None:
        self.cfg = cfg
        self.data_dir = Path(cfg.data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.state_file = self.data_dir / "state.json"
        self.trades_file = self.data_dir / "trades.json"
        self.signals_file = self.data_dir / "signals.json"
        self.positions_file = self.data_dir / "positions.json"
        self.analysis_file = self.data_dir / "analysis.json"
        self.csv_file = Path(cfg.csv_path)
        self.csv_file.parent.mkdir(parents=True, exist_ok=True)

        self.notifier = TelegramNotifier(cfg.telegram_bot_token, cfg.telegram_chat_id)
        self.strategy_engine = StrategyEngine()
        self.indicator_engine = AdvancedIndicatorEngine()
        client = None
        if cfg.live_ltp_enabled and cfg.live_base_url and cfg.live_access_token:
            client = KotakMarketDataClient(
                KotakMarketDataConfig(base_url=cfg.live_base_url, access_token=cfg.live_access_token)
            )
        self.live_client = client
        self.price_feed = HybridPriceFeed(client)
        self.learning = LearningStore(
            LearningConfig(
                enabled=cfg.learning_enabled,
                db_path=cfg.learning_db_path,
                fallback_dir=cfg.learning_fallback_dir,
            )
        )
        self.state = self._load_or_init_state()

    def _local_now(self) -> datetime:
        try:
            return datetime.now(ZoneInfo(self.cfg.timezone_name))
        except Exception:
            return datetime.now(timezone.utc)

    @staticmethod
    def _parse_hhmm(value: str) -> tuple[int, int]:
        hh, mm = value.strip().split(":")
        return int(hh), int(mm)

    def _is_market_open(self) -> bool:
        now = self._local_now()
        open_h, open_m = self._parse_hhmm(self.cfg.market_open)
        close_h, close_m = self._parse_hhmm(self.cfg.market_close)
        start = now.replace(hour=open_h, minute=open_m, second=0, microsecond=0)
        end = now.replace(hour=close_h, minute=close_m, second=0, microsecond=0)
        return start <= now <= end

    def _is_after_market_close(self) -> bool:
        now = self._local_now()
        close_h, close_m = self._parse_hhmm(self.cfg.market_close)
        end = now.replace(hour=close_h, minute=close_m, second=0, microsecond=0)
        return now > end

    def _load_or_init_state(self) -> PaperState:
        if self.state_file.exists():
            raw = json.loads(self.state_file.read_text())
            return PaperState(**raw)
        return PaperState(capital=self.cfg.start_capital)

    def _save_state(self) -> None:
        self.state_file.write_text(json.dumps(self.state.__dict__, indent=2, ensure_ascii=False))

    def _append_json_list(self, path: Path, item: Dict) -> None:
        arr = []
        if path.exists():
            arr = json.loads(path.read_text())
        arr.append(item)
        path.write_text(json.dumps(arr, indent=2, ensure_ascii=False))

    def _append_csv(self, row: Dict[str, object]) -> None:
        fields = [
            "ts",
            "symbol",
            "side",
            "qty",
            "price",
            "cash_flow",
            "realized_pnl",
            "capital_after",
            "position_qty_after",
            "source",
        ]
        write_header = not self.csv_file.exists()
        with self.csv_file.open("a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            if write_header:
                writer.writeheader()
            writer.writerow(row)

    def _generate_price(self) -> float:
        fallback = self.state.last_price
        if self.cfg.live_ltp_enabled:
            live_price = self.price_feed.get_price(self.cfg.live_primary_query, fallback)
            self.state.last_price = round(max(1.0, live_price), 2)
        else:
            drift = 0.08
            shock = random.uniform(-1.2, 1.2)
            next_price = max(1.0, self.state.last_price + drift + shock)
            self.state.last_price = round(next_price, 2)

        self.state.price_series.append(self.state.last_price)
        self.state.price_series = self.state.price_series[-120:]
        self._write_live_quotes()
        self._write_price_series()
        return self.state.last_price

    def _write_live_quotes(self) -> None:
        watch = [q.strip() for q in self.cfg.live_watchlist.split(",") if q.strip()]
        out = {"ts": datetime.now(timezone.utc).isoformat(), "quotes": {}}
        if self.live_client and watch:
            try:
                out["quotes"] = self.live_client.get_ltp_map(watch)
            except Exception:
                out["quotes"] = {self.cfg.live_primary_query: self.state.last_price}
        else:
            out["quotes"] = {self.cfg.live_primary_query: self.state.last_price}
        (self.data_dir / "live_quotes.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))

    def _write_price_series(self) -> None:
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "series": self.state.price_series[-200:],
            "symbol": self.cfg.symbol,
        }
        (self.data_dir / "price_series.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False))

    def _write_runtime_status(self, analysis: Dict[str, object]) -> None:
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "symbol": self.cfg.symbol,
            "signal": analysis.get("signal", "HOLD"),
            "trend_strength": analysis.get("trend_strength", 0),
            "ai_score": analysis.get("ai_score", {}),
            "position_qty": self.state.position_qty,
            "capital": round(self.state.capital, 2),
        }
        (self.data_dir / "runtime_status.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False))

    @staticmethod
    def _sma(values: List[float], n: int) -> float:
        if len(values) < n:
            return sum(values) / len(values)
        sliced = values[-n:]
        return sum(sliced) / n

    def _detect_pattern(self) -> str:
        prices = self.state.price_series
        if len(prices) < 3:
            return "UNKNOWN"
        a, b, c = prices[-3], prices[-2], prices[-1]
        body = abs(c - b)
        range_val = max(abs(c - a), 0.01)
        if body / range_val < 0.1:
            return "DOJI"
        if c > b > a:
            return "BULLISH_CONTINUATION"
        if c < b < a:
            return "BEARISH_CONTINUATION"
        return "MIXED"

    def _signal(self) -> Dict[str, object]:
        fast = self._sma(self.state.price_series, 5)
        slow = self._sma(self.state.price_series, 12)
        last = self.state.last_price
        signal = "HOLD"
        if fast > slow * 1.001:
            signal = "BUY"
        elif fast < slow * 0.999:
            signal = "SELL"
        strength = min(100.0, abs((fast - slow) / slow) * 10000)
        analysis = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "symbol": self.cfg.symbol,
            "last_price": last,
            "fast_sma": round(fast, 2),
            "slow_sma": round(slow, 2),
            "signal": signal,
            "trend_strength": round(strength, 2),
            "mantra": random.choice(MANTRAS),
            "pattern": self._detect_pattern(),
        }

        candles = candles_from_prices(self.state.price_series)

        if self.cfg.strategy_mode.lower() == "multi":
            combo = self.strategy_engine.combined_signal(candles)
            analysis["strategy_breakout"] = combo["momentum_breakout"]
            analysis["strategy_vwap"] = combo["vwap_reclaim"]
            analysis["strategy_ema"] = combo["ema_pullback"]
            analysis["signal"] = combo["final"]

        if self.cfg.advanced_analysis_enabled:
            analysis["indicators"] = self.indicator_engine.compute(candles)

        if self.cfg.option_chain_enabled:
            chain = synthetic_chain(last)
            metrics = {
                "pcr": round(pcr(chain), 4),
                "max_pain": round(max_pain(chain), 2),
                **oi_walls(chain),
            }
            analysis["option_chain"] = metrics
            ai = score_signal(analysis.get("indicators", {}), float(analysis.get("trend_strength", 0.0)), metrics)
            analysis["ai_score"] = ai
            if ai.get("bias") in {"BUY", "SELL"}:
                analysis["signal"] = str(ai["bias"])

        self.analysis_file.write_text(json.dumps(analysis, indent=2, ensure_ascii=False))
        self._append_json_list(self.signals_file, analysis)
        return analysis

    def _buy(self, qty: int, price: float) -> Optional[Dict]:
        cost = qty * price
        if self.state.capital < cost:
            return None

        total_cost_before = self.state.avg_buy_price * self.state.position_qty
        new_qty = self.state.position_qty + qty
        self.state.avg_buy_price = (total_cost_before + cost) / new_qty
        self.state.position_qty = new_qty
        self.state.capital -= cost

        return {
            "side": "BUY",
            "qty": qty,
            "price": price,
            "cash_flow": -round(cost, 2),
            "realized_pnl": 0.0,
        }

    def _sell(self, qty: int, price: float) -> Optional[Dict]:
        if self.state.position_qty <= 0:
            return None
        qty = min(qty, self.state.position_qty)
        proceeds = qty * price
        pnl = (price - self.state.avg_buy_price) * qty

        self.state.position_qty -= qty
        if self.state.position_qty == 0:
            self.state.avg_buy_price = 0.0

        self.state.realized_pnl += pnl
        self.state.capital += proceeds

        return {
            "side": "SELL",
            "qty": qty,
            "price": price,
            "cash_flow": round(proceeds, 2),
            "realized_pnl": round(pnl, 2),
        }

    def _mark_positions(self) -> None:
        unrealized = (self.state.last_price - self.state.avg_buy_price) * self.state.position_qty
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "symbol": self.cfg.symbol,
            "position_qty": self.state.position_qty,
            "avg_buy_price": round(self.state.avg_buy_price, 2),
            "last_price": self.state.last_price,
            "capital": round(self.state.capital, 2),
            "realized_pnl": round(self.state.realized_pnl, 2),
            "unrealized_pnl": round(unrealized, 2),
            "equity": round(self.state.capital + self.state.position_qty * self.state.last_price, 2),
        }
        self.positions_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False))

    def _record_trade(self, trade: Dict[str, object], source: str = "strategy") -> None:
        ts = datetime.now(timezone.utc).isoformat()
        event = {
            "ts": ts,
            "symbol": self.cfg.symbol,
            **trade,
            "capital_after": round(self.state.capital, 2),
            "position_qty_after": self.state.position_qty,
            "source": source,
        }
        self._append_json_list(self.trades_file, event)
        self._append_csv(event)

        msg = (
            f"Paper Trade: {event['side']} {event['qty']} {event['symbol']} @ {event['price']}\n"
            f"Source: {event['source']}\n"
            f"Realized P&L: {event['realized_pnl']}\n"
            f"Capital: {event['capital_after']}"
        )
        self.notifier.send(msg)

        self.learning.log_event(
            pattern=str(self._detect_pattern()),
            signal=str(event["side"]),
            outcome="TRADE",
            pnl=float(event["realized_pnl"]),
            meta={"symbol": self.cfg.symbol, "source": source, "capital": event["capital_after"]},
        )

    def execute_external_signal(self, side: str, qty: Optional[int] = None, source: str = "telegram") -> bool:
        qty = qty or self._decide_qty(side.upper(), 100.0)
        price = self._generate_price()
        side = side.upper()
        trade = None

        if side == "BUY":
            trade = self._buy(qty, price)
        elif side == "SELL":
            trade = self._sell(qty, price)

        if not trade:
            self._mark_positions()
            self._save_state()
            return False

        self._record_trade(trade, source=source)
        self._mark_positions()
        self._save_state()
        return True

    def _decide_qty(self, signal: str, trend_strength: float) -> int:
        qty = self.cfg.qty_per_trade
        if not self.cfg.dynamic_lot:
            return max(1, qty)

        if trend_strength >= self.cfg.min_trend_for_scale:
            qty = lot_size_for_capital(self.state.capital)

        qty = max(1, qty)
        if signal == "BUY":
            max_affordable = int(self.state.capital // max(self.state.last_price, 1.0))
            qty = max(1, min(qty, max_affordable if max_affordable > 0 else 1))

        if not capital_risk_ok(
            capital=max(self.state.capital, 1.0),
            stoploss_points=self.cfg.stoploss_points,
            lot_size=qty,
            point_value=1.0,
        ):
            return 1
        return qty

    def step(self) -> Dict[str, object]:
        self._generate_price()
        analysis = self._signal()

        trade = None
        qty = self._decide_qty(str(analysis["signal"]), float(analysis.get("trend_strength", 0.0)))
        if analysis["signal"] == "BUY":
            trade = self._buy(qty, self.state.last_price)
        elif analysis["signal"] == "SELL":
            trade = self._sell(qty, self.state.last_price)

        if trade:
            self._record_trade(trade, source="strategy")

        self._mark_positions()
        self._save_state()
        self._write_runtime_status(analysis)

        if not trade:
            self.learning.log_event(
                pattern=str(analysis.get("pattern", "UNKNOWN")),
                signal=str(analysis.get("signal", "HOLD")),
                outcome="NO_TRADE",
                pnl=0.0,
                meta={"symbol": self.cfg.symbol, "trend_strength": analysis.get("trend_strength", 0)},
            )
        return analysis

    def run(self) -> None:
        print("=" * 72)
        print("Paper Auto-Trading Dashboard Started")
        print(f"Paper Mode: {self.cfg.paper_mode} | Start Capital: {self.cfg.start_capital}")
        print("=" * 72)

        self.notifier.send(f"Algo Started | Mode=PAPER | Capital={self.cfg.start_capital} | Symbol={self.cfg.symbol}")

        while True:
            if not self._is_market_open():
                if self.cfg.auto_stop_at_close and self._is_after_market_close():
                    summary = export_daily_report(data_dir=self.cfg.data_dir)
                    self.notifier.send(
                        "Market Closed | Auto Stop | "
                        f"Trades={summary['total_trades']} | PnL={summary['net_realized_pnl']}"
                    )
                    print("Market closed. Auto-stopping engine.")
                    break
                print("Market closed window. Waiting for market open...")
                time.sleep(self.cfg.poll_seconds)
                continue
            analysis = self.step()
            print(
                f"[{analysis['ts']}] {analysis['symbol']} Price={analysis['last_price']} "
                f"Signal={analysis['signal']} Trend={analysis['trend_strength']} "
                f"Capital={round(self.state.capital, 2)} Pos={self.state.position_qty}"
            )
            print(analysis["mantra"])
            time.sleep(self.cfg.poll_seconds)


def main() -> None:
    cfg = PaperConfig.from_env()
    if not cfg.paper_mode:
        raise RuntimeError("This module is paper-mode only. Set PAPER_MODE=true.")
    engine = PaperTradingEngine(cfg)
    engine.run()


if __name__ == "__main__":
    main()
