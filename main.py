import uuid
from datetime import date
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

import config
from modules.scraper import fetch_active_ipos, fetch_subscription_status, fetch_allotment_status
from modules.fundamental_analyzer import fetch_financials, compute_fundamental_score
from modules.sentiment_analyzer import (
    fetch_gmp, fetch_news_sentiment, fetch_twitter_sentiment,
    fetch_reddit_sentiment, compute_sentiment_score,
)
from modules.technical_analyzer import fetch_intraday, compute_technicals, get_listing_verdict
from modules.sap_client import SapClient
from modules.notifier import (
    WhatsAppNotifier,
    build_open_message, build_close_reminder_message,
    build_allotment_message, build_listing_message,
)

sap_client = SapClient(config.SAP_CONN)
notifier = WhatsAppNotifier(
    token=config.META_WA_TOKEN,
    phone_id=config.META_WA_PHONE_ID,
    recipient=config.META_WA_RECIPIENT,
)

_ACTIVE_IPOS: dict[str, dict] = {}  # ipo_id -> ipo metadata


def _ipo_id(company_name: str) -> str:
    return company_name.upper().replace(" ", "_")[:20]


def _make_slug(company_name: str) -> str:
    return company_name.lower().replace(" ", "-").replace("ltd", "").strip("-")


def run_daily_scan():
    """09:00 daily — detect new IPOs, run analysis, send Stage 1 alert."""
    ipos = fetch_active_ipos()
    for ipo in ipos:
        ipo_id = _ipo_id(ipo["company_name"])
        if ipo_id in _ACTIVE_IPOS:
            continue  # already processed

        financials = fetch_financials(ipo["company_name"].split()[0])
        fund_score = compute_fundamental_score(financials)

        gmp = fetch_gmp(ipo["company_name"])
        news_pct = fetch_news_sentiment(ipo["company_name"], config.NEWS_API_KEY)
        twitter_pct = fetch_twitter_sentiment(ipo["company_name"], config.TWITTER_BEARER_TOKEN)
        reddit_pct = fetch_reddit_sentiment(
            ipo["company_name"],
            config.REDDIT_CLIENT_ID, config.REDDIT_CLIENT_SECRET, config.REDDIT_USER_AGENT,
        )
        sent_score = compute_sentiment_score(gmp["gmp_pct"], news_pct, twitter_pct, reddit_pct)

        combined = round((fund_score * 0.5) + (sent_score * 0.5), 2)
        verdict = "SUBSCRIBE" if combined >= 7.5 else ("AVOID" if combined < 5.0 else "NEUTRAL")

        today = date.today().strftime("%Y%m%d")
        sap_client.write_master({
            "MANDT": config.SAP_CONN["client"],
            "IPO_ID": ipo_id,
            "COMPANY_NAME": ipo["company_name"],
            "EXCHANGE": ipo.get("exchange", "NSE"),
            "PRICE_BAND_LOW": ipo["price_band_low"],
            "PRICE_BAND_HIGH": ipo["price_band_high"],
            "CURRENCY_KEY": "INR",
            "LOT_SIZE": ipo["lot_size"],
            "STATUS": "OPEN",
            "CREATED_AT": today,
        })
        sap_client.write_analysis({
            "MANDT": config.SAP_CONN["client"],
            "IPO_ID": ipo_id,
            "FUNDAMENTAL_SCORE": fund_score,
            "VERDICT": verdict,
            **{k: v for k, v in financials.items() if k in
               ("revenue_growth_3y", "ebitda_margin", "debt_equity",
                "pe_ratio", "promoter_holding")},
        })
        sap_client.write_sentiment({
            "MANDT": config.SAP_CONN["client"],
            "IPO_ID": ipo_id,
            "SNAP_DATE": today,
            "GMP_PREMIUM": gmp["gmp_premium"],
            "GMP_PCT": gmp["gmp_pct"],
            "NEWS_POSITIVE_PCT": news_pct,
            "TWITTER_BULLISH_PCT": twitter_pct or 0.0,
            "REDDIT_SENTIMENT": reddit_pct,
            "OVERALL_SCORE": sent_score,
            "CURRENCY_KEY": "INR",
        })

        msg = build_open_message(
            company_name=ipo["company_name"],
            price_band_low=ipo["price_band_low"],
            price_band_high=ipo["price_band_high"],
            lot_size=ipo["lot_size"],
            open_date=ipo["open_date"],
            close_date=ipo["close_date"],
            fundamental_score=fund_score,
            sentiment_score=sent_score,
            gmp_pct=gmp["gmp_pct"],
            verdict=verdict,
        )
        msg_id = notifier.send(msg)
        sap_client.write_notification({
            "MANDT": config.SAP_CONN["client"],
            "NOTIF_ID": uuid.uuid4().hex,
            "IPO_ID": ipo_id,
            "STAGE": "OPEN",
            "SENT_DATE": today,
            "WA_MSG_ID": msg_id or "",
            "STATUS": "SENT" if msg_id else "FAILED",
        })

        _ACTIVE_IPOS[ipo_id] = {**ipo, "ipo_id": ipo_id, "verdict": verdict,
                                  "fund_score": fund_score, "sent_score": sent_score}


def run_close_reminder():
    """T-1 day 09:00 — send close reminder with subscription figures."""
    today = date.today().strftime("%Y%m%d")
    for ipo_id, ipo in list(_ACTIVE_IPOS.items()):
        slug = _make_slug(ipo["company_name"])
        sub = fetch_subscription_status(slug)
        if not sub:
            continue
        gmp = fetch_gmp(ipo["company_name"])
        msg = build_close_reminder_message(
            company_name=ipo["company_name"],
            close_date=ipo.get("close_date", ""),
            qib=sub.get("qib", 0),
            nii=sub.get("nii", 0),
            retail=sub.get("retail", 0),
            total=sub.get("avg_subscription", 0),
            gmp_pct=gmp["gmp_pct"],
            verdict=ipo.get("verdict", "NEUTRAL"),
        )
        msg_id = notifier.send(msg)
        sap_client.write_notification({
            "MANDT": config.SAP_CONN["client"],
            "NOTIF_ID": uuid.uuid4().hex,
            "IPO_ID": ipo_id,
            "STAGE": "CLOSE",
            "SENT_DATE": today,
            "WA_MSG_ID": msg_id or "",
            "STATUS": "SENT" if msg_id else "FAILED",
        })


def run_allotment_check():
    """Allotment day 09:00 — send allotment stage alert."""
    today = date.today().strftime("%Y%m%d")
    for ipo_id, ipo in list(_ACTIVE_IPOS.items()):
        slug = _make_slug(ipo["company_name"])
        allot = fetch_allotment_status(slug)
        msg = build_allotment_message(
            company_name=ipo["company_name"],
            total_subscription=0.0,
            allotment_odds="N/A",
            refund_timeline="T+2 days",
            allotment_date=allot.get("allotment_date", ""),
            listing_date=ipo.get("listing_date", ""),
        )
        msg_id = notifier.send(msg)
        sap_client.write_notification({
            "MANDT": config.SAP_CONN["client"],
            "NOTIF_ID": uuid.uuid4().hex,
            "IPO_ID": ipo_id,
            "STAGE": "ALLOTMENT",
            "SENT_DATE": today,
            "WA_MSG_ID": msg_id or "",
            "STATUS": "SENT" if msg_id else "FAILED",
        })


def run_listing_day(ipo_id: str, ticker_ns: str):
    """Listing day 15:45 — fetch intraday data and send listing summary."""
    ipo = _ACTIVE_IPOS.get(ipo_id)
    if not ipo:
        return
    today = date.today().strftime("%Y%m%d")
    df = fetch_intraday(ticker_ns)
    if df.empty:
        return
    tech = compute_technicals(df)
    issue_price = ipo["price_band_high"]
    listing_open = float(df["Open"].iloc[0])
    cmp = float(df["Close"].iloc[-1])
    gain_pct = round(((listing_open - issue_price) / issue_price) * 100, 2)
    verdict = get_listing_verdict(gain_pct, tech["rsi"], tech["volume_ratio"])

    sap_client.write_analysis({
        "MANDT": config.SAP_CONN["client"],
        "IPO_ID": ipo_id,
        "LISTING_OPEN": listing_open,
        "LISTING_GAIN_PCT": gain_pct,
        "RSI_15M": tech["rsi"],
        "SUPPORT_LEVEL": tech["support"],
        "RESIST_LEVEL": tech["resistance"],
        "VERDICT": verdict,
        "CURRENCY_KEY": "INR",
    })
    msg = build_listing_message(
        company_name=ipo["company_name"],
        issue_price=issue_price,
        listing_open=listing_open,
        listing_gain_pct=gain_pct,
        cmp=cmp,
        rsi=tech["rsi"],
        support=tech["support"],
        resistance=tech["resistance"],
        volume_ratio=tech["volume_ratio"],
        verdict=verdict,
    )
    msg_id = notifier.send(msg)
    sap_client.write_notification({
        "MANDT": config.SAP_CONN["client"],
        "NOTIF_ID": uuid.uuid4().hex,
        "IPO_ID": ipo_id,
        "STAGE": "LISTING",
        "SENT_DATE": today,
        "WA_MSG_ID": msg_id or "",
        "STATUS": "SENT" if msg_id else "FAILED",
    })


def run_intraday_update():
    """Every 15 min on listing day — fetch price data and update SAP for listing IPOs."""
    today_str = date.today().strftime("%Y%m%d")
    for ipo_id, ipo in list(_ACTIVE_IPOS.items()):
        listing_date = ipo.get("listing_date", "")
        if listing_date != today_str:
            continue
        ticker = ipo_id.replace("_", "") + ".NS"
        df = fetch_intraday(ticker)
        if df.empty:
            continue
        tech = compute_technicals(df)
        sap_client.write_analysis({
            "MANDT": config.SAP_CONN["client"],
            "IPO_ID": ipo_id,
            "RSI_15M": tech["rsi"],
            "SUPPORT_LEVEL": tech["support"],
            "RESIST_LEVEL": tech["resistance"],
            "CURRENCY_KEY": "INR",
        })


def run_listing_summary():
    """15:45 on listing day — send Stage 4 WhatsApp alert for listing IPOs."""
    today_str = date.today().strftime("%Y%m%d")
    for ipo_id, ipo in list(_ACTIVE_IPOS.items()):
        listing_date = ipo.get("listing_date", "")
        if listing_date != today_str:
            continue
        ticker = ipo_id.replace("_", "") + ".NS"
        run_listing_day(ipo_id, ticker)


def start_scheduler():
    scheduler = BlockingScheduler(timezone="Asia/Kolkata")
    scheduler.add_job(run_daily_scan, CronTrigger(hour=9, minute=0))
    scheduler.add_job(run_close_reminder, CronTrigger(hour=9, minute=5))
    scheduler.add_job(run_allotment_check, CronTrigger(hour=9, minute=10))
    # Listing day: intraday update every 15 min from 09:45 to 15:30
    scheduler.add_job(
        run_intraday_update,
        CronTrigger(hour="9-15", minute="45,0,15,30", day_of_week="mon-fri",
                    timezone="Asia/Kolkata"),
    )
    # Listing day: send Stage 4 summary at 15:45
    scheduler.add_job(run_listing_summary, CronTrigger(hour=15, minute=45))
    scheduler.start()


if __name__ == "__main__":
    import threading
    from api.server import app
    import uvicorn

    t = threading.Thread(
        target=uvicorn.run,
        kwargs={"app": app, "host": "0.0.0.0", "port": 8000},
        daemon=True,
    )
    t.start()
    start_scheduler()
