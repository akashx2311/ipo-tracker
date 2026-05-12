import os
from dotenv import load_dotenv

load_dotenv()

META_WA_TOKEN = os.environ["META_WA_TOKEN"]
META_WA_PHONE_ID = os.environ["META_WA_PHONE_ID"]
META_WA_RECIPIENT = os.environ["META_WA_RECIPIENT"]

NEWS_API_KEY = os.environ["NEWS_API_KEY"]
TWITTER_BEARER_TOKEN = os.getenv("TWITTER_BEARER_TOKEN")  # optional
REDDIT_CLIENT_ID = os.environ["REDDIT_CLIENT_ID"]
REDDIT_CLIENT_SECRET = os.environ["REDDIT_CLIENT_SECRET"]
REDDIT_USER_AGENT = os.getenv("REDDIT_USER_AGENT", "ipo-tracker/1.0")

SAP_CONN = {
    "ashost": os.environ["SAP_ASHOST"],
    "sysnr": os.environ["SAP_SYSNR"],
    "client": os.environ["SAP_CLIENT"],
    "user": os.environ["SAP_USER"],
    "passwd": os.environ["SAP_PASSWD"],
    "lang": os.getenv("SAP_LANG", "EN"),
}
