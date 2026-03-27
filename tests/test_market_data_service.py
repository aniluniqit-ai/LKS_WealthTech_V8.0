from market_data_service import HybridPriceFeed, KotakMarketDataClient, segment_to_api_code


def test_build_quotes_url():
    url = KotakMarketDataClient.build_quotes_url(
        "https://neo-gw.kotaksecurities.com/xyz",
        ["nse_cm|Nifty 50", "nse_cm|Nifty Bank"],
        "ltp",
    )
    assert "/script-details/1.0/quotes/neosymbol/" in url
    assert "nse_cm|Nifty 50,nse_cm|Nifty Bank" in url
    assert url.endswith("/ltp")


def test_hybrid_feed_fallback_without_client():
    feed = HybridPriceFeed(None)
    assert feed.get_price("nse_cm|Nifty 50", 123.45) == 123.45


def test_segment_alias_mapping():
    assert segment_to_api_code("BSE EQUITY") == "bse_cm"
    assert segment_to_api_code("NSE F&O") == "nse_fo"
    assert segment_to_api_code("COMMODITY MCX") == "mcx_fo"
