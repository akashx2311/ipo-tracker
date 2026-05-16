from unittest.mock import patch, MagicMock
import pytest
from modules.notifier import TelegramNotifier, build_open_message, build_listing_message, build_allotment_message

def test_build_open_message_contains_company_name():
    msg = build_open_message(
        company_name="Demo Corp Ltd",
        price_band_low=72, price_band_high=76,
        lot_size=195, open_date="12 May", close_date="14 May",
        fundamental_score=7.2, sentiment_score=8.1,
        gmp_pct=36.0, verdict="SUBSCRIBE",
    )
    assert "Demo Corp Ltd" in msg
    assert "72" in msg
    assert "SUBSCRIBE" in msg

def test_build_listing_message_contains_prices():
    msg = build_listing_message(
        company_name="Demo Corp Ltd",
        issue_price=76, listing_open=91,
        listing_gain_pct=19.7, cmp=88.0,
        rsi=62.0, support=84.0, resistance=98.0,
        volume_ratio=4.2, verdict="HOLD",
    )
    assert "76" in msg
    assert "91" in msg
    assert "HOLD" in msg

def test_send_telegram_calls_api():
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"result": {"message_id": 42}}

    with patch("httpx.post", return_value=mock_response) as mock_post:
        notifier = TelegramNotifier(bot_token="test_token", chat_id="123456")
        msg_id = notifier.send("Hello IPO world")

    assert msg_id == "42"
    mock_post.assert_called_once()

def test_send_telegram_returns_none_on_failure():
    mock_response = MagicMock()
    mock_response.status_code = 400
    mock_response.json.return_value = {"error": "bad request"}

    with patch("httpx.post", return_value=mock_response):
        notifier = TelegramNotifier(bot_token="tok", chat_id="123")
        msg_id = notifier.send("test")

    assert msg_id is None

def test_send_telegram_skips_when_no_credentials():
    notifier = TelegramNotifier(bot_token="", chat_id="")
    msg_id = notifier.send("test")
    assert msg_id is None

def test_build_allotment_message_contains_required_fields():
    msg = build_allotment_message(
        company_name="Demo Corp Ltd",
        total_subscription=45.3,
        allotment_odds="1 in 14",
        refund_timeline="T+2 days",
        allotment_date="16 May",
        listing_date="19 May",
    )
    assert "Demo Corp Ltd" in msg
    assert "1 in 14" in msg
    assert "T+2 days" in msg
    assert "19 May" in msg
