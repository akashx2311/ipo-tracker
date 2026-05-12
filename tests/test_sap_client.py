import sys
from unittest.mock import patch, MagicMock
from unittest.mock import MagicMock as MockModule

# Mock pyrfc module before importing SapClient
sys.modules['pyrfc'] = MagicMock()

from modules.sap_client import SapClient

SAP_CONN = {"ashost": "test", "sysnr": "00", "client": "001",
            "user": "test", "passwd": "test", "lang": "EN"}

def make_mock_conn():
    conn = MagicMock()
    conn.call.return_value = {"EV_SUCCESS": "X", "EV_MESSAGE": "OK"}
    # Make the conn object work as a context manager
    conn.__enter__.return_value = conn
    conn.__exit__.return_value = None
    return conn

def test_write_master_success():
    with patch("pyrfc.Connection", return_value=make_mock_conn()):
        client = SapClient(SAP_CONN)
        result = client.write_master({
            "IPO_ID": "TEST001",
            "COMPANY_NAME": "Test Co",
            "STATUS": "OPEN",
            "MANDT": "001",
        })
    assert result is True

def test_write_master_failure():
    conn = MagicMock()
    conn.call.return_value = {"EV_SUCCESS": "", "EV_MESSAGE": "MODIFY failed"}
    with patch("pyrfc.Connection", return_value=conn):
        client = SapClient(SAP_CONN)
        result = client.write_master({"IPO_ID": "X", "MANDT": "001"})
    assert result is False

def test_write_analysis_calls_correct_fm():
    conn = make_mock_conn()
    with patch("pyrfc.Connection", return_value=conn):
        client = SapClient(SAP_CONN)
        client.write_analysis({"IPO_ID": "TEST001", "FUNDAMENTAL_SCORE": 7.5})
    conn.call.assert_called_once_with("ZIPO_ANALYSIS_WRITE", IS_DATA={"IPO_ID": "TEST001", "FUNDAMENTAL_SCORE": 7.5})

def test_write_sentiment_calls_correct_fm():
    conn = make_mock_conn()
    with patch("pyrfc.Connection", return_value=conn):
        client = SapClient(SAP_CONN)
        client.write_sentiment({"IPO_ID": "TEST001", "SNAP_DATE": "20260512"})
    conn.call.assert_called_once_with("ZIPO_SENTIMENT_WRITE", IS_DATA={"IPO_ID": "TEST001", "SNAP_DATE": "20260512"})

def test_write_notification_calls_correct_fm():
    conn = make_mock_conn()
    with patch("pyrfc.Connection", return_value=conn):
        client = SapClient(SAP_CONN)
        client.write_notification({"NOTIF_ID": "abc", "IPO_ID": "TEST001"})
    conn.call.assert_called_once_with("ZIPO_NOTIF_WRITE", IS_DATA={"NOTIF_ID": "abc", "IPO_ID": "TEST001"})
