"""Small probe script to test Kotak live quotes endpoint wiring."""

import os

from market_data_service import KotakMarketDataClient, KotakMarketDataConfig


def main() -> None:
    base_url = os.getenv("KOTAK_BASE_URL", "")
    access_token = os.getenv("KOTAK_ACCESS_TOKEN", "")
    query = os.getenv("KOTAK_LIVE_QUERY", "nse_cm|Nifty 50")

    if not base_url or not access_token:
        raise RuntimeError("Set KOTAK_BASE_URL and KOTAK_ACCESS_TOKEN")

    client = KotakMarketDataClient(KotakMarketDataConfig(base_url=base_url, access_token=access_token))
    rows = client.get_quotes([query], data_filter="all")
    print(rows)


if __name__ == "__main__":
    main()
