from pathlib import Path

from learning_store import LearningConfig, LearningStore


def test_learning_store_writes_sqlite(tmp_path: Path):
    cfg = LearningConfig(enabled=True, db_path=str(tmp_path / "learning.db"), fallback_dir=str(tmp_path / "fallback"))
    store = LearningStore(cfg)
    store.log_event("DOJI", "BUY", "TRADE", 5.0, {"x": 1})
    summary = store.pattern_summary()
    assert "DOJI" in summary
    assert summary["DOJI"]["count"] >= 1


def test_learning_store_fallback_file(tmp_path: Path):
    cfg = LearningConfig(enabled=False, db_path=str(tmp_path / "learning.db"), fallback_dir=str(tmp_path / "fallback"))
    store = LearningStore(cfg)
    store.log_event("DOJI", "HOLD", "NO_TRADE", 0.0, {"x": 1})
    files = list((tmp_path / "fallback").glob("learning_*.jsonl"))
    assert len(files) == 1


def test_learning_store_summary_from_fallback(tmp_path: Path):
    cfg = LearningConfig(enabled=False, db_path=str(tmp_path / "learning.db"), fallback_dir=str(tmp_path / "fallback"))
    store = LearningStore(cfg)
    store.log_event("DOJI", "BUY", "TRADE", 10.0, {"x": 1})
    store.log_event("DOJI", "SELL", "TRADE", -2.0, {"x": 2})
    summary = store.pattern_summary()
    assert summary["DOJI"]["count"] == 2.0
    assert summary["DOJI"]["avg_pnl"] == 4.0
