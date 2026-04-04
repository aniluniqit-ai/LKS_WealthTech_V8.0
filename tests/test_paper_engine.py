from pathlib import Path

from paper_dashboard_bot import PaperConfig, PaperTradingEngine


def test_paper_capital_compounds(tmp_path: Path):
    cfg = PaperConfig(
        start_capital=1000,
        data_dir=str(tmp_path / "data"),
        csv_path=str(tmp_path / "data" / "trades.csv"),
        qty_per_trade=1,
    )
    engine = PaperTradingEngine(cfg)

    buy = engine._buy(qty=1, price=100)
    assert buy is not None
    engine._record_trade(buy)

    sell = engine._sell(qty=1, price=110)
    assert sell is not None
    engine._record_trade(sell)

    assert round(engine.state.capital, 2) == 1010.00
    assert round(engine.state.realized_pnl, 2) == 10.00


def test_step_creates_backup_files(tmp_path: Path):
    cfg = PaperConfig(
        data_dir=str(tmp_path / "data"),
        csv_path=str(tmp_path / "data" / "trades.csv"),
    )
    engine = PaperTradingEngine(cfg)
    engine.step()

    assert (tmp_path / "data" / "analysis.json").exists()
    assert (tmp_path / "data" / "signals.json").exists()
    assert (tmp_path / "data" / "positions.json").exists()
    assert (tmp_path / "data" / "state.json").exists()
