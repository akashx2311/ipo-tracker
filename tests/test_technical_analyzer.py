from unittest.mock import patch
import pandas as pd
import numpy as np
from modules.technical_analyzer import compute_technicals, get_listing_verdict, fetch_intraday

def _make_ohlcv(n=20, close_vals=None):
    """Build a minimal OHLCV DataFrame."""
    if close_vals is None:
        close_vals = [100 + i for i in range(n)]
    dates = pd.date_range("2026-05-01", periods=n, freq="15min")
    df = pd.DataFrame({
        "Open":   [c - 0.5 for c in close_vals],
        "High":   [c + 1.0 for c in close_vals],
        "Low":    [c - 1.0 for c in close_vals],
        "Close":  close_vals,
        "Volume": [100000] * n,
    }, index=dates)
    return df

def test_compute_technicals_returns_rsi():
    df = _make_ohlcv()
    result = compute_technicals(df)
    assert "rsi" in result
    assert 0 <= result["rsi"] <= 100

def test_compute_technicals_returns_support_resistance():
    df = _make_ohlcv()
    result = compute_technicals(df)
    assert "support" in result
    assert "resistance" in result
    assert result["support"] <= result["resistance"]

def test_compute_technicals_returns_volume_ratio():
    df = _make_ohlcv()
    result = compute_technicals(df)
    assert "volume_ratio" in result
    assert result["volume_ratio"] > 0

def test_get_listing_verdict_hold():
    verdict = get_listing_verdict(
        listing_gain_pct=18.0, rsi=58.0, volume_ratio=3.5
    )
    assert verdict == "HOLD"

def test_get_listing_verdict_book():
    verdict = get_listing_verdict(
        listing_gain_pct=35.0, rsi=75.0, volume_ratio=5.0
    )
    assert verdict == "BOOK PARTIAL"

def test_get_listing_verdict_exit():
    verdict = get_listing_verdict(
        listing_gain_pct=-5.0, rsi=35.0, volume_ratio=0.8
    )
    assert verdict == "EXIT"

def test_fetch_intraday_returns_dataframe():
    with patch("modules.technical_analyzer.yf.download") as mock_dl:
        mock_dl.return_value = pd.DataFrame({
            "Open": [100.0], "High": [102.0], "Low": [99.0],
            "Close": [101.0], "Volume": [50000],
        })
        result = fetch_intraday("TESTCO.NS")
    assert isinstance(result, pd.DataFrame)
    mock_dl.assert_called_once_with("TESTCO.NS", period="1d", interval="15m", progress=False)
