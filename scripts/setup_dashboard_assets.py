"""Create dashboard/assets folder and placeholder image files.

Usage:
    python3 scripts/setup_dashboard_assets.py
"""

from pathlib import Path

ASSETS = [
    "ganesh.png",
    "bell.png",
    "om.png",
    "swastik.png",
    "laxmi_kuber.png",
    "shyam_baba.png",
    "golden_fish.png",
    "hanging_deepak.png",
    "kalash.png",
    "mor_pankh.png",
    "yantra.png",
    "market_bull.png",
    "market_bear.png",
]


def main() -> None:
    assets_dir = Path("dashboard/assets")
    assets_dir.mkdir(parents=True, exist_ok=True)

    created = []
    for name in ASSETS:
        path = assets_dir / name
        if not path.exists():
            path.write_bytes(b"")
            created.append(name)

    (assets_dir / "ASSET_LIST.txt").write_text("\n".join(ASSETS) + "\n", encoding="utf-8")

    print(f"Assets folder ready: {assets_dir}")
    if created:
        print("Created placeholders:")
        for item in created:
            print(f"- {item}")
    else:
        print("All asset files already exist.")


if __name__ == "__main__":
    main()
