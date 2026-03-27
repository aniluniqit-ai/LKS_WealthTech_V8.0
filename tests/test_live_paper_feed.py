import json
from pathlib import Path

from paper_dashboard_bot import PaperConfig, PaperTradingEngine


class DummyFeed:
    def get_price(self, query, fallback):
        return 222.25


class DummyClient:
    def get_ltp_map(self, queries):
        return {q: 111.11 for q in queries}


def test_live_price_updates_and_writes_quotes(tmp_path: Path):
    cfg = PaperConfig(
        data_dir=str(tmp_path / "data"),
        csv_path=str(tmp_path / "data" / "trades.csv"),
        live_ltp_enabled=True,
        live_primary_query="nse_cm|Nifty 50",
        live_watchlist="nse_cm|Nifty 50,nse_cm|Nifty Bank",
    )
    engine = PaperTradingEngine(cfg)
    engine.price_feed = DummyFeed()
    engine.live_client = DummyClient()

    price = engine._generate_price()
    assert price == 222.25

    live_file = tmp_path / "data" / "live_quotes.json"
    assert live_file.exists()
    data = json.loads(live_file.read_text())
    assert "quotes" in data
    assert "nse_cm|Nifty 50" in data["quotes"]
