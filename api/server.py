# api/server.py
from typing import Literal
from fastapi import FastAPI, Query
import main as scheduler_module
from modules.notifier import (
    TelegramNotifier,
    build_open_message, build_close_reminder_message,
    build_allotment_message, build_listing_message,
)
import config

app = FastAPI(title="IPO Tracker API")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "scheduler_running": True,
        "active_ipos": list(scheduler_module._ACTIVE_IPOS.keys()),
    }


@app.post("/trigger/{stage}")
def trigger(
    stage: Literal["OPEN", "CLOSE", "ALLOTMENT", "LISTING"],
    ipo_id: str = Query(..., description="IPO ID to trigger for"),
):
    if stage == "OPEN":
        scheduler_module.run_daily_scan()
    elif stage == "CLOSE":
        scheduler_module.run_close_reminder()
    elif stage == "ALLOTMENT":
        scheduler_module.run_allotment_check()
    elif stage == "LISTING":
        ticker = ipo_id.replace("_", "") + ".NS"
        scheduler_module.run_listing_day(ipo_id, ticker)
    return {"message": f"{stage} triggered for {ipo_id}"}


@app.post("/test-notification")
def test_notification():
    """Send a sample IPO alert via Telegram to verify the notification pipeline."""
    notifier = TelegramNotifier(
        bot_token=config.TELEGRAM_BOT_TOKEN,
        chat_id=config.TELEGRAM_CHAT_ID,
    )
    sample_messages = [
        build_open_message(
            company_name="Demo Corp Ltd",
            price_band_low=162, price_band_high=171,
            lot_size=87, open_date="12 May 2026", close_date="14 May 2026",
            fundamental_score=7.8, sentiment_score=8.2,
            gmp_pct=35.0, verdict="SUBSCRIBE",
        ),
        build_close_reminder_message(
            company_name="Demo Corp Ltd",
            close_date="14 May 2026",
            qib=42.3, nii=18.6, retail=5.2, total=22.0,
            gmp_pct=38.0, verdict="SUBSCRIBE",
        ),
        build_allotment_message(
            company_name="Demo Corp Ltd",
            total_subscription=22.0,
            allotment_odds="1 in 22",
            refund_timeline="T+2 days",
            allotment_date="16 May 2026",
            listing_date="19 May 2026",
        ),
        build_listing_message(
            company_name="Demo Corp Ltd",
            issue_price=171, listing_open=225,
            listing_gain_pct=31.6, cmp=218.0,
            rsi=64.2, support=205.0, resistance=240.0,
            volume_ratio=6.8, verdict="HOLD",
        ),
    ]
    sent = []
    for msg in sample_messages:
        msg_id = notifier.send(msg)
        sent.append({"sent": msg_id is not None, "message_id": msg_id})
    return {"results": sent}


@app.get("/data/{table_key}")
def get_table_data(table_key: Literal["master", "analysis", "sentiment", "notifications"]):
    """Return all rows from a HANA table as JSON."""
    table_map = {
        "master": "ZIPO_MASTER",
        "analysis": "ZIPO_ANALYSIS",
        "sentiment": "ZIPO_SENTIMENT",
        "notifications": "ZIPO_NOTIFY",
    }
    rows = scheduler_module.sap_client.query(table_map[table_key])
    return {"table": table_map[table_key], "count": len(rows), "rows": rows}


@app.post("/seed-test-data")
def seed_test_data():
    """Insert sample IPO records into all HANA tables for testing."""
    import uuid
    from datetime import date
    client = scheduler_module.sap_client
    today = date.today().strftime("%Y%m%d")

    client.write_master({
        "MANDT": "001", "IPO_ID": "DEMO_CORP_LTD",
        "COMPANY_NAME": "Demo Corp Ltd", "EXCHANGE": "NSE",
        "PRICE_BAND_LOW": 162.0, "PRICE_BAND_HIGH": 171.0,
        "LOT_SIZE": 87, "OPEN_DATE": "20260512", "CLOSE_DATE": "20260514",
        "STATUS": "LISTED",
    })
    client.write_analysis({
        "MANDT": "001", "IPO_ID": "DEMO_CORP_LTD",
        "FUNDAMENTAL_SCORE": 7.8, "VERDICT": "SUBSCRIBE",
        "REVENUE_GROWTH_3Y": 28.4, "EBITDA_MARGIN": 22.1,
        "DEBT_EQUITY": 0.4, "PE_RATIO": 31.2, "PROMOTER_HOLDING": 68.5,
        "LISTING_OPEN": 225.0, "LISTING_GAIN_PCT": 31.58,
        "RSI_15M": 64.2, "SUPPORT_LEVEL": 205.0, "RESIST_LEVEL": 240.0,
    })
    client.write_sentiment({
        "MANDT": "001", "IPO_ID": "DEMO_CORP_LTD",
        "SNAP_DATE": "20260512", "GMP_PREMIUM": 59.0,
        "GMP_PCT": 35.0, "NEWS_POSITIVE_PCT": 72.0,
        "TWITTER_BULLISH_PCT": 0.0, "REDDIT_SENTIMENT": 65.0,
        "OVERALL_SCORE": 8.2,
    })
    client.write_notification({
        "MANDT": "001", "NOTIF_ID": uuid.uuid4().hex,
        "IPO_ID": "DEMO_CORP_LTD", "STAGE": "OPEN",
        "SENT_AT": "20260512", "WA_MSG_ID": "test-msg-001", "STATUS": "SENT",
    })
    return {"message": "Test data seeded into all 4 HANA tables"}


@app.get("/schema")
def get_schema():
    """Return actual column names for all ZIPO tables from HANA catalog."""
    try:
        cursor = scheduler_module.sap_client._ctx.connection.cursor()
        cursor.execute(
            "SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE_NAME, LENGTH "
            "FROM SYS.TABLE_COLUMNS "
            "WHERE TABLE_NAME IN ('ZIPO_MASTER','ZIPO_ANALYSIS','ZIPO_SENTIMENT','ZIPO_NOTIFY') "
            "ORDER BY TABLE_NAME, POSITION"
        )
        cols = [d[0] for d in cursor.description]
        rows = [dict(zip(cols, row)) for row in cursor.fetchall()]
        schema: dict = {}
        for row in rows:
            schema.setdefault(row["TABLE_NAME"], []).append(
                {"column": row["COLUMN_NAME"], "type": row["DATA_TYPE_NAME"], "length": row["LENGTH"]}
            )
        return schema
    except Exception as exc:
        return {"error": str(exc)}


@app.post("/fix-schema")
def fix_schema():
    """Widen SENT_AT column in ZIPO_NOTIFY from NVARCHAR(6) to NVARCHAR(8)."""
    try:
        cursor = scheduler_module.sap_client._ctx.connection.cursor()
        cursor.execute("ALTER TABLE ZIPO_NOTIFY ALTER (SENT_AT NVARCHAR(8))")
        return {"message": "SENT_AT column widened to NVARCHAR(8)"}
    except Exception as exc:
        return {"error": str(exc)}
