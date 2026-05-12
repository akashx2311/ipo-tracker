from unittest.mock import patch, MagicMock
from main import run_daily_scan, run_close_reminder, run_allotment_check, run_listing_day


def test_run_daily_scan_calls_scraper():
    with patch("main.fetch_active_ipos", return_value=[]) as mock_scraper:
        run_daily_scan()
    mock_scraper.assert_called_once()


def test_run_daily_scan_writes_to_sap_for_new_ipo():
    fake_ipo = {
        "company_name": "Demo Corp",
        "price_band_low": 72,
        "price_band_high": 76,
        "lot_size": 195,
        "open_date": "12 May 2026",
        "close_date": "14 May 2026",
        "exchange": "NSE",
    }
    with patch("main.fetch_active_ipos", return_value=[fake_ipo]), \
         patch("main.sap_client") as mock_sap, \
         patch("main.fetch_financials", return_value={}), \
         patch("main.compute_fundamental_score", return_value=7.0), \
         patch("main.fetch_gmp", return_value={"gmp_pct": 30.0, "gmp_premium": 22.0}), \
         patch("main.fetch_news_sentiment", return_value=70.0), \
         patch("main.fetch_twitter_sentiment", return_value=None), \
         patch("main.fetch_reddit_sentiment", return_value=60.0), \
         patch("main.compute_sentiment_score", return_value=8.0), \
         patch("main.notifier") as mock_notif:
        mock_sap.write_master.return_value = True
        mock_notif.send.return_value = "wamid.abc"
        run_daily_scan()
    mock_sap.write_master.assert_called_once()
