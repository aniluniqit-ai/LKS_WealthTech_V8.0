import json
from pathlib import Path

from morning_brief_generator import MorningBriefGenerator
from report_exporter import export_daily_report


def test_report_export(tmp_path: Path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "trades.json").write_text(
        json.dumps(
            [
                {"realized_pnl": 10},
                {"realized_pnl": -5},
                {"realized_pnl": 2},
            ]
        )
    )
    out = export_daily_report(str(data_dir), str(tmp_path / "reports"))
    assert out["total_trades"] == 3
    assert out["wins"] == 2
    assert (tmp_path / "reports" / "daily_summary.csv").exists()


def test_morning_brief_generation(tmp_path: Path):
    db = tmp_path / "learning.db"
    brief = MorningBriefGenerator(db_path=str(db), fallback_dir=str(tmp_path / "fallback"))
    brief.store.log_event("DOJI", "BUY", "TRADE", 3.0, {})
    out = brief.generate()
    assert "top_patterns" in out
    assert (Path("data") / "morning_brief.json").exists()
