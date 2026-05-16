import httpx


def build_open_message(
    company_name: str,
    price_band_low: float,
    price_band_high: float,
    lot_size: int,
    open_date: str,
    close_date: str,
    fundamental_score: float,
    sentiment_score: float,
    gmp_pct: float,
    verdict: str,
) -> str:
    verdict_emoji = {"SUBSCRIBE": "✅", "NEUTRAL": "⚠️", "AVOID": "❌"}.get(verdict, "")
    return (
        f"📢 *IPO OPEN: {company_name}*\n\n"
        f"💰 Price Band: ₹{price_band_low}–{price_band_high} | Lot: {lot_size} shares\n"
        f"📅 Open: {open_date} | Close: {close_date}\n\n"
        f"📊 Fundamental Score: {fundamental_score}/10\n"
        f"💬 Sentiment Score: {sentiment_score}/10\n"
        f"🔮 GMP: {gmp_pct:+.1f}%\n\n"
        f"{verdict_emoji} *Verdict: {verdict}*"
    )


def build_close_reminder_message(
    company_name: str,
    close_date: str,
    qib: float,
    nii: float,
    retail: float,
    total: float,
    gmp_pct: float,
    verdict: str,
) -> str:
    return (
        f"⏰ *CLOSE REMINDER: {company_name}*\n\n"
        f"📅 Closes: {close_date}\n\n"
        f"📈 Subscription:\n"
        f"  QIB: {qib:.1f}x | NII: {nii:.1f}x | Retail: {retail:.1f}x\n"
        f"  Avg: {total:.1f}x\n"
        f"🔮 GMP: {gmp_pct:+.1f}%\n\n"
        f"*Verdict: {verdict}*"
    )


def build_allotment_message(
    company_name: str,
    total_subscription: float,
    allotment_odds: str,
    refund_timeline: str,
    allotment_date: str,
    listing_date: str,
) -> str:
    return (
        f"🎯 *ALLOTMENT: {company_name}*\n\n"
        f"📊 Total Subscription: {total_subscription:.2f}x\n"
        f"🎲 Allotment Odds: {allotment_odds}\n"
        f"💸 Refund Timeline: {refund_timeline}\n"
        f"📅 Allotment Date: {allotment_date}\n"
        f"🏛️ Listing Date: {listing_date}"
    )


def build_listing_message(
    company_name: str,
    issue_price: float,
    listing_open: float,
    listing_gain_pct: float,
    cmp: float,
    rsi: float,
    support: float,
    resistance: float,
    volume_ratio: float,
    verdict: str,
) -> str:
    gain_emoji = "🟢" if listing_gain_pct > 0 else "🔴"
    verdict_emoji = {"HOLD": "✅", "BOOK PARTIAL": "💰", "EXIT": "🚪"}.get(verdict, "")
    return (
        f"🏛️ *LISTING DAY: {company_name}*\n\n"
        f"💵 Issue: ₹{issue_price} | Open: ₹{listing_open}\n"
        f"{gain_emoji} Gain at Open: {listing_gain_pct:+.1f}%\n"
        f"📍 CMP: ₹{cmp}\n\n"
        f"📊 RSI(15m): {rsi:.1f} | Vol Ratio: {volume_ratio:.1f}x\n"
        f"🔵 Support: ₹{support} | Resistance: ₹{resistance}\n\n"
        f"{verdict_emoji} *Action: {verdict}*"
    )


class TelegramNotifier:
    _API = "https://api.telegram.org/bot{token}/sendMessage"

    def __init__(self, bot_token: str, chat_id: str):
        self._token = bot_token
        self._chat_id = chat_id

    def send(self, text: str) -> str | None:
        """Send a Markdown message via Telegram Bot API. Returns message_id or None on failure."""
        if not self._token or not self._chat_id:
            print("[notifier] Telegram credentials not configured, skipping send")
            return None
        url = self._API.format(token=self._token)
        payload = {
            "chat_id": self._chat_id,
            "text": text,
            "parse_mode": "Markdown",
        }
        try:
            response = httpx.post(url, json=payload, timeout=15)
            if response.status_code == 200:
                data = response.json()
                return str(data["result"]["message_id"])
            print(f"[notifier] Telegram API error {response.status_code}: {response.text}")
        except Exception as exc:
            print(f"[notifier] send failed: {exc}")
        return None
