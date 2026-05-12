import sys
from unittest.mock import MagicMock

# Mock pyrfc module before importing SapClient
sys.modules['pyrfc'] = MagicMock()

from modules.sap_client import SapClient

SAP_CONN = {"ashost": "test", "sysnr": "00", "client": "001",
            "user": "test", "passwd": "test", "lang": "EN"}


def _setup_conn_mock(ev_success="X", ev_message="OK"):
    """Configure sys.modules['pyrfc'].Connection to return a mock connection."""
    conn = MagicMock()
    conn.call.return_value = {"EV_SUCCESS": ev_success, "EV_MESSAGE": ev_message}
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    sys.modules['pyrfc'].Connection.return_value = conn
    return conn


def test_write_master_success():
    conn = _setup_conn_mock("X", "OK")
    client = SapClient(SAP_CONN)
    result = client.write_master({
        "IPO_ID": "TEST001",
        "COMPANY_NAME": "Test Co",
        "STATUS": "OPEN",
        "MANDT": "001",
    })
    assert result is True


def test_write_master_failure():
    conn = _setup_conn_mock("", "MODIFY failed")
    client = SapClient(SAP_CONN)
    result = client.write_master({"IPO_ID": "X", "MANDT": "001"})
    assert result is False


def test_write_analysis_calls_correct_fm():
    conn = _setup_conn_mock()
    client = SapClient(SAP_CONN)
    client.write_analysis({"IPO_ID": "TEST001", "FUNDAMENTAL_SCORE": 7.5})
    conn.call.assert_called_once_with(
        "ZIPO_ANALYSIS_WRITE",
        IS_DATA={"IPO_ID": "TEST001", "FUNDAMENTAL_SCORE": 7.5}
    )


def test_write_sentiment_calls_correct_fm():
    conn = _setup_conn_mock()
    client = SapClient(SAP_CONN)
    client.write_sentiment({"IPO_ID": "TEST001", "SNAP_DATE": "20260512"})
    conn.call.assert_called_once_with(
        "ZIPO_SENTIMENT_WRITE",
        IS_DATA={"IPO_ID": "TEST001", "SNAP_DATE": "20260512"}
    )


def test_write_notification_calls_correct_fm():
    conn = _setup_conn_mock()
    client = SapClient(SAP_CONN)
    client.write_notification({"NOTIF_ID": "abc", "IPO_ID": "TEST001"})
    conn.call.assert_called_once_with(
        "ZIPO_NOTIF_WRITE",
        IS_DATA={"NOTIF_ID": "abc", "IPO_ID": "TEST001"}
    )
