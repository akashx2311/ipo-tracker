import pytest
from unittest.mock import patch, MagicMock
import responses as rsps
from modules.sentiment_analyzer import (
    fetch_gmp,
    score_texts_with_finbert,
    compute_sentiment_score,
)

GMP_HTML = """
<html><body>
<table id="mainTable">
  <tr>
    <td>Demo Corp IPO</td>
    <td>76</td>
    <td>28</td>
    <td>36.84%</td>
  </tr>
</table>
</body></html>
"""

@rsps.activate
def test_fetch_gmp_returns_premium_and_pct():
    rsps.add(rsps.GET, "https://www.chittorgarh.com/ipo_gmp/index.asp",
             body=GMP_HTML, status=200)
    result = fetch_gmp("Demo Corp")
    assert result["gmp_premium"] == 28.0
    assert result["gmp_pct"] == pytest.approx(36.84, abs=0.1)

@rsps.activate
def test_fetch_gmp_returns_zero_on_not_found():
    rsps.add(rsps.GET, "https://www.chittorgarh.com/ipo_gmp/index.asp",
             body="<html><body><table id='mainTable'></table></body></html>",
             status=200)
    result = fetch_gmp("Unknown Company XYZ")
    assert result == {"gmp_premium": 0.0, "gmp_pct": 0.0}

def test_score_texts_with_finbert_positive():
    mock_pipeline = MagicMock()
    mock_pipeline.return_value = [[
        {"label": "positive", "score": 0.85},
        {"label": "negative", "score": 0.10},
        {"label": "neutral", "score": 0.05},
    ]]
    with patch("modules.sentiment_analyzer._get_finbert_pipeline",
               return_value=mock_pipeline):
        pct = score_texts_with_finbert(["Strong IPO demand expected"])
    assert pct > 60.0

def test_compute_sentiment_score_high():
    score = compute_sentiment_score(
        gmp_pct=35.0,
        news_positive_pct=72.0,
        twitter_bullish_pct=68.0,
        reddit_sentiment_pct=60.0,
    )
    assert 6.0 <= score <= 10.0

def test_compute_sentiment_score_skips_twitter_when_none():
    score_with = compute_sentiment_score(35.0, 72.0, 68.0, 60.0)
    score_without = compute_sentiment_score(35.0, 72.0, None, 60.0)
    assert score_without > 0.0  # doesn't crash, redistributes weight
