from pathlib import Path

from paper_dashboard_bot import PaperConfig, PaperTradingEngine
from telegram_signal_bridge import parse_trade_signal


def test_parse_trade_signal_basic():
    parsed = parse_trade_signal("BUY NIFTY QTY 2")
    assert parsed is not None
    assert parsed["side"] == "BUY"
    assert parsed["qty"] == 2
    assert parsed["symbol"] == "NIFTY"


def test_external_signal_executes_and_records(tmp_path: Path):
    cfg = PaperConfig(
        start_capital=1000,
        data_dir=str(tmp_path / "data"),
        csv_path=str(tmp_path / "data" / "trades.csv"),
        qty_per_trade=1,
    )
    engine = PaperTradingEngine(cfg)

    ok_buy = engine.execute_external_signal("BUY", qty=1, source="telegram")
    assert ok_buy is True

    ok_sell = engine.execute_external_signal("SELL", qty=1, source="telegram")
    assert ok_sell is True

    trades = (tmp_path / "data" / "trades.json").read_text(encoding="utf-8")
    assert "telegram" in trades
