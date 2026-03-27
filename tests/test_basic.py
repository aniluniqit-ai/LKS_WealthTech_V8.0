from kotak_neo_algo import KotakConfig


def test_default_flags(monkeypatch):
    monkeypatch.setenv("KOTAK_ACCESS_TOKEN", "x")
    monkeypatch.setenv("KOTAK_MOBILE_NUMBER", "+911234567890")
    monkeypatch.setenv("KOTAK_UCC", "UCC1")
    monkeypatch.setenv("KOTAK_MPIN", "123456")
    monkeypatch.setenv("KOTAK_TOTP_SECRET", "JBSWY3DPEHPK3PXP")
    cfg = KotakConfig.from_env()
    assert cfg.dry_run is True
    assert cfg.exchange_segment == "nse_cm"
