from paper_dashboard_bot import PaperConfig, PaperTradingEngine


def test_dynamic_lot_under_5000_is_one(tmp_path):
    cfg = PaperConfig(
        start_capital=1000,
        data_dir=str(tmp_path / "data"),
        csv_path=str(tmp_path / "data" / "trades.csv"),
        dynamic_lot=True,
        min_trend_for_scale=1,
    )
    engine = PaperTradingEngine(cfg)
    qty = engine._decide_qty("BUY", trend_strength=100)
    assert qty == 1


def test_dynamic_lot_over_10000_scales(tmp_path):
    cfg = PaperConfig(
        start_capital=20000,
        data_dir=str(tmp_path / "data"),
        csv_path=str(tmp_path / "data" / "trades.csv"),
        dynamic_lot=True,
        min_trend_for_scale=1,
    )
    engine = PaperTradingEngine(cfg)
    qty = engine._decide_qty("BUY", trend_strength=100)
    assert qty >= 2
