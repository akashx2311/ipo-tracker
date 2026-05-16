from unittest.mock import MagicMock, patch
from modules.sap_client import SapClient

HANA_CONN = {
    "address": "test-hana.example.com",
    "port": 443,
    "user": "TEST",
    "password": "test",
}


def _make_ctx(fail=False):
    cursor = MagicMock()
    if fail:
        cursor.execute.side_effect = Exception("HANA error")
    ctx = MagicMock()
    ctx.connection.cursor.return_value = cursor
    return ctx, cursor


def test_write_master_success():
    ctx, cursor = _make_ctx()
    with patch("modules.sap_client.dataframe") as mock_df:
        mock_df.ConnectionContext.return_value = ctx
        result = SapClient(HANA_CONN).write_master(
            {"IPO_ID": "TEST001", "COMPANY_NAME": "Test Co", "STATUS": "OPEN"}
        )
    assert result is True
    assert cursor.execute.called


def test_write_master_failure():
    ctx, _ = _make_ctx(fail=True)
    with patch("modules.sap_client.dataframe") as mock_df:
        mock_df.ConnectionContext.return_value = ctx
        result = SapClient(HANA_CONN).write_master({"IPO_ID": "X"})
    assert result is False


def test_write_analysis_upserts_correct_table():
    ctx, cursor = _make_ctx()
    with patch("modules.sap_client.dataframe") as mock_df:
        mock_df.ConnectionContext.return_value = ctx
        SapClient(HANA_CONN).write_analysis({"IPO_ID": "TEST001", "FUNDAMENTAL_SCORE": 7.5})
    sql = cursor.execute.call_args[0][0]
    assert "ZIPO_ANALYSIS" in sql
    assert "UPSERT" in sql


def test_write_sentiment_upserts_correct_table():
    ctx, cursor = _make_ctx()
    with patch("modules.sap_client.dataframe") as mock_df:
        mock_df.ConnectionContext.return_value = ctx
        SapClient(HANA_CONN).write_sentiment({"IPO_ID": "TEST001", "SNAP_DATE": "20260512"})
    sql = cursor.execute.call_args[0][0]
    assert "ZIPO_SENTIMENT" in sql
    assert "UPSERT" in sql


def test_write_notification_inserts_correct_table():
    ctx, cursor = _make_ctx()
    with patch("modules.sap_client.dataframe") as mock_df:
        mock_df.ConnectionContext.return_value = ctx
        SapClient(HANA_CONN).write_notification({"NOTIF_ID": "abc", "IPO_ID": "TEST001"})
    sql = cursor.execute.call_args[0][0]
    assert "ZIPO_NOTIFY" in sql
    assert "INSERT" in sql
