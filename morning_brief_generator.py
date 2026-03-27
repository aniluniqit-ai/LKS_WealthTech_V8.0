"""Generate next-session brief from learned candle outcomes."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict

from learning_store import LearningConfig, LearningStore


class MorningBriefGenerator:
    def __init__(self, db_path: str = "data/learning.db", fallback_dir: str = "data/fallback") -> None:
        self.store = LearningStore(LearningConfig(enabled=True, db_path=db_path, fallback_dir=fallback_dir))
        self.out_dir = Path("data")
        self.out_dir.mkdir(parents=True, exist_ok=True)

    def generate(self) -> Dict:
        summary = self.store.pattern_summary()
        sorted_patterns = sorted(summary.items(), key=lambda kv: kv[1].get("avg_pnl", 0.0), reverse=True)

        top = sorted_patterns[:5]
        weak = sorted_patterns[-5:]
        report = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "top_patterns": top,
            "weak_patterns": weak,
            "advice": "Focus on top positive avg_pnl patterns and reduce weak-pattern trades.",
        }
        (self.out_dir / "morning_brief.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
        return report


if __name__ == "__main__":
    print(json.dumps(MorningBriefGenerator().generate(), indent=2, ensure_ascii=False))
