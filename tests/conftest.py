import sys
import os
from unittest.mock import MagicMock

# Mock hana_ml before any imports that depend on it
_mock_hana = MagicMock()
sys.modules['hana_ml'] = _mock_hana
sys.modules['hana_ml.dataframe'] = _mock_hana.dataframe

os.environ.setdefault("TELEGRAM_BOT_TOKEN", "test")
os.environ.setdefault("TELEGRAM_CHAT_ID", "test")
os.environ.setdefault("NEWS_API_KEY", "test")
os.environ.setdefault("TWITTER_BEARER_TOKEN", "test")
os.environ.setdefault("REDDIT_CLIENT_ID", "test")
os.environ.setdefault("REDDIT_CLIENT_SECRET", "test")
os.environ.setdefault("REDDIT_USER_AGENT", "ipo-tracker/1.0")
os.environ.setdefault("HANA_ADDRESS", "test-hana.example.com")
os.environ.setdefault("HANA_PORT", "443")
os.environ.setdefault("HANA_USER", "test")
os.environ.setdefault("HANA_PASSWORD", "test")
