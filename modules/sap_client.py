import pyrfc


class SapClient:
    def __init__(self, conn_params: dict):
        self._params = conn_params

    def _conn(self):
        return pyrfc.Connection(**self._params)

    def write_master(self, data: dict) -> bool:
        with self._conn() as conn:
            result = conn.call("ZIPO_MASTER_WRITE", IS_IPO_DATA=data)
        return result["EV_SUCCESS"] == "X"

    def write_analysis(self, data: dict) -> bool:
        with self._conn() as conn:
            result = conn.call("ZIPO_ANALYSIS_WRITE", IS_DATA=data)
        return result["EV_SUCCESS"] == "X"

    def write_sentiment(self, data: dict) -> bool:
        with self._conn() as conn:
            result = conn.call("ZIPO_SENTIMENT_WRITE", IS_DATA=data)
        return result["EV_SUCCESS"] == "X"

    def write_notification(self, data: dict) -> bool:
        with self._conn() as conn:
            result = conn.call("ZIPO_NOTIF_WRITE", IS_DATA=data)
        return result["EV_SUCCESS"] == "X"
