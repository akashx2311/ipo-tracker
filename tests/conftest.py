import sys
import os
from unittest.mock import MagicMock

# Mock pyrfc module before any imports that depend on it
sys.modules['pyrfc'] = MagicMock()

os.environ.setdefault("META_WA_TOKEN", "test")
os.environ.setdefault("META_WA_PHONE_ID", "test")
os.environ.setdefault("META_WA_RECIPIENT", "test")
os.environ.setdefault("NEWS_API_KEY", "test")
os.environ.setdefault("TWITTER_BEARER_TOKEN", "test")
os.environ.setdefault("REDDIT_CLIENT_ID", "test")
os.environ.setdefault("REDDIT_CLIENT_SECRET", "test")
os.environ.setdefault("REDDIT_USER_AGENT", "ipo-tracker/1.0")
os.environ.setdefault("SAP_ASHOST", "test")
os.environ.setdefault("SAP_SYSNR", "00")
os.environ.setdefault("SAP_CLIENT", "001")
os.environ.setdefault("SAP_USER", "test")
os.environ.setdefault("SAP_PASSWD", "test")
