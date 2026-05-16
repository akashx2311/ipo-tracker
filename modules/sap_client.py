from hana_ml import dataframe


class SapClient:
    def __init__(self, conn_params: dict):
        self._ctx = dataframe.ConnectionContext(
            address=conn_params["address"],
            port=conn_params["port"],
            user=conn_params["user"],
            password=conn_params["password"],
            encrypt=conn_params.get("encrypt", True),
            sslValidateCertificate=conn_params.get("sslValidateCertificate", False),
        )

    def _execute(self, sql: str, values: list) -> bool:
        try:
            self._ctx.connection.cursor().execute(sql, values)
            return True
        except Exception as exc:
            print(f"[hana] execute failed: {exc}")
            return False

    def _upsert(self, table: str, data: dict) -> bool:
        cols = ", ".join(data.keys())
        placeholders = ", ".join(["?"] * len(data))
        sql = f"UPSERT {table} ({cols}) VALUES ({placeholders}) WITH PRIMARY KEY"
        return self._execute(sql, list(data.values()))

    def _insert(self, table: str, data: dict) -> bool:
        cols = ", ".join(data.keys())
        placeholders = ", ".join(["?"] * len(data))
        sql = f"INSERT INTO {table} ({cols}) VALUES ({placeholders})"
        return self._execute(sql, list(data.values()))

    def write_master(self, data: dict) -> bool:
        return self._upsert("ZIPO_MASTER", data)

    def write_analysis(self, data: dict) -> bool:
        return self._upsert("ZIPO_ANALYSIS", data)

    def write_sentiment(self, data: dict) -> bool:
        return self._upsert("ZIPO_SENTIMENT", data)

    def write_notification(self, data: dict) -> bool:
        return self._insert("ZIPO_NOTIFY", data)

    def query(self, table: str) -> list[dict]:
        """Return all rows from a table as a list of dicts."""
        try:
            cursor = self._ctx.connection.cursor()
            cursor.execute(f"SELECT * FROM {table} ORDER BY 1 DESC")
            cols = [desc[0] for desc in cursor.description]
            return [dict(zip(cols, row)) for row in cursor.fetchall()]
        except Exception as exc:
            print(f"[hana] query failed: {exc}")
            return []
