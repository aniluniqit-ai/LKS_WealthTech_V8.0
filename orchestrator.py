"""Single entrypoint to run/prepare the software."""

from __future__ import annotations

import argparse
import json
import subprocess

from morning_brief_generator import MorningBriefGenerator
from report_exporter import export_daily_report


def cmd_prepare() -> None:
    subprocess.run(["python3", "scripts/setup_dashboard_assets.py"], check=True)
    print("Prepare done: dashboard assets ready")


def cmd_brief() -> None:
    report = MorningBriefGenerator().generate()
    print(json.dumps(report, indent=2, ensure_ascii=False))


def cmd_report() -> None:
    report = export_daily_report()
    print(json.dumps(report, indent=2, ensure_ascii=False))


def cmd_paper() -> None:
    subprocess.run(["python3", "paper_dashboard_bot.py"], check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Full suite orchestrator")
    parser.add_argument("command", choices=["prepare", "brief", "report", "paper"])
    args = parser.parse_args()

    if args.command == "prepare":
        cmd_prepare()
    elif args.command == "brief":
        cmd_brief()
    elif args.command == "report":
        cmd_report()
    elif args.command == "paper":
        cmd_paper()


if __name__ == "__main__":
    main()
