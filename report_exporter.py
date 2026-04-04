"""Daily report exporter for paper trades."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List


def _load_trades(path: Path) -> List[Dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def export_daily_report(data_dir: str = "data", out_dir: str = "reports") -> Dict:
    data_path = Path(data_dir)
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    trades = _load_trades(data_path / "trades.json")
    total = len(trades)
    wins = sum(1 for t in trades if float(t.get("realized_pnl", 0)) > 0)
    losses = sum(1 for t in trades if float(t.get("realized_pnl", 0)) < 0)
    pnl = sum(float(t.get("realized_pnl", 0)) for t in trades)

    summary = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "total_trades": total,
        "wins": wins,
        "losses": losses,
        "net_realized_pnl": round(pnl, 2),
        "win_rate_pct": round((wins / total * 100) if total else 0.0, 2),
    }

    (out_path / "daily_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))

    csv_file = out_path / "daily_summary.csv"
    with csv_file.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary.keys()))
        w.writeheader()
        w.writerow(summary)

    return summary


if __name__ == "__main__":
    print(json.dumps(export_daily_report(), indent=2, ensure_ascii=False))
