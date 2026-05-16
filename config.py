import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

NEWS_API_KEY = os.getenv("NEWS_API_KEY", "")
TWITTER_BEARER_TOKEN = os.getenv("TWITTER_BEARER_TOKEN", "")
REDDIT_CLIENT_ID = os.getenv("REDDIT_CLIENT_ID", "")
REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET", "")
REDDIT_USER_AGENT = os.getenv("REDDIT_USER_AGENT", "ipo-tracker/1.0")

HANA_MANDT = os.getenv("HANA_MANDT", "001")

HANA_CONN = {
    "address": os.environ["HANA_ADDRESS"],
    "port": int(os.getenv("HANA_PORT", "443")),
    "user": os.environ["HANA_USER"],
    "password": os.environ["HANA_PASSWORD"],
    "encrypt": os.getenv("HANA_ENCRYPT", "true").lower() == "true",
    "sslValidateCertificate": os.getenv("HANA_SSL_VERIFY", "false").lower() == "true",
}
