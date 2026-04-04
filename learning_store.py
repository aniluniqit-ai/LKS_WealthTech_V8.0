"""Learning store with SQLite primary + file fallback.

Stores candle/signal outcomes so the bot can learn daily behavior trends.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable


@dataclass
class LearningConfig:
    enabled: bool = True
    db_path: str = "data/learning.db"
    fallback_dir: str = "data/fallback"


class LearningStore:
    def __init__(self, cfg: LearningConfig) -> None:
        self.cfg = cfg
        self.db_file = Path(cfg.db_path)
        self.db_file.parent.mkdir(parents=True, exist_ok=True)
        self.fallback_dir = Path(cfg.fallback_dir)
        self.fallback_dir.mkdir(parents=True, exist_ok=True)
        if cfg.enabled:
            self._init_db()

    def _init_db(self) -> None:
        conn = sqlite3.connect(self.db_file)
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS pattern_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    pattern TEXT NOT NULL,
                    signal TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    pnl REAL NOT NULL,
                    meta_json TEXT NOT NULL
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    def log_event(self, pattern: str, signal: str, outcome: str, pnl: float, meta: Dict) -> None:
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "pattern": pattern,
            "signal": signal,
            "outcome": outcome,
            "pnl": pnl,
            "meta": meta,
        }
        if not self.cfg.enabled:
            self._append_fallback(payload)
            return

        try:
            conn = sqlite3.connect(self.db_file)
            conn.execute(
                "INSERT INTO pattern_events (ts, pattern, signal, outcome, pnl, meta_json) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    payload["ts"],
                    pattern,
                    signal,
                    outcome,
                    float(pnl),
                    json.dumps(meta, ensure_ascii=False),
                ),
            )
            conn.commit()
            conn.close()
        except sqlite3.Error:
            self._append_fallback(payload)

    def _append_fallback(self, payload: Dict) -> None:
        date_tag = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        path = self.fallback_dir / f"learning_{date_tag}.jsonl"
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")

    def pattern_summary(self) -> Dict[str, Dict[str, float]]:
        """Returns average pnl and count by pattern."""
        out: Dict[str, Dict[str, float]] = {}
        if not self.cfg.enabled:
            return self._summary_from_fallback()
        try:
            conn = sqlite3.connect(self.db_file)
            try:
                rows = conn.execute(
                    "SELECT pattern, COUNT(*), AVG(pnl) FROM pattern_events GROUP BY pattern"
                ).fetchall()
                for pattern, cnt, avg_pnl in rows:
                    out[str(pattern)] = {
                        "count": float(cnt),
                        "avg_pnl": float(avg_pnl or 0.0),
                    }
                if out:
                    return out
            finally:
                conn.close()
        except sqlite3.Error:
            pass
        return self._summary_from_fallback()

    def _iter_fallback_events(self) -> Iterable[Dict]:
        for path in sorted(self.fallback_dir.glob("learning_*.jsonl")):
            try:
                for line in path.read_text(encoding="utf-8").splitlines():
                    if not line.strip():
                        continue
                    yield json.loads(line)
            except (OSError, json.JSONDecodeError):
                continue

    def _summary_from_fallback(self) -> Dict[str, Dict[str, float]]:
        sums: Dict[str, float] = {}
        counts: Dict[str, int] = {}
        for event in self._iter_fallback_events():
            pattern = str(event.get("pattern", "UNKNOWN"))
            pnl = float(event.get("pnl", 0.0))
            sums[pattern] = sums.get(pattern, 0.0) + pnl
            counts[pattern] = counts.get(pattern, 0) + 1
        out: Dict[str, Dict[str, float]] = {}
        for pattern, cnt in counts.items():
            out[pattern] = {"count": float(cnt), "avg_pnl": round(sums.get(pattern, 0.0) / cnt, 6)}
        return out
