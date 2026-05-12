import requests
from bs4 import BeautifulSoup
from functools import lru_cache

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    )
}


@lru_cache(maxsize=1)
def _get_finbert_pipeline():
    from transformers import pipeline
    return pipeline(
        "text-classification",
        model="ProsusAI/finbert",
        top_k=None,
    )


def score_texts_with_finbert(texts: list[str]) -> float:
    """Returns % of texts classified as positive by FinBERT."""
    if not texts:
        return 50.0
    pipe = _get_finbert_pipeline()
    positive_count = 0
    for text in texts[:50]:
        results = pipe(text[:512])
        top = max(results[0], key=lambda x: x["score"])
        if top["label"] == "positive":
            positive_count += 1
    return round((positive_count / len(texts[:50])) * 100, 2)


def fetch_gmp(company_name: str) -> dict:
    """Scrape current GMP from chittorgarh GMP table."""
    url = "https://www.chittorgarh.com/ipo_gmp/index.asp"
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.raise_for_status()
    except requests.exceptions.RequestException:
        return {"gmp_premium": 0.0, "gmp_pct": 0.0}

    soup = BeautifulSoup(r.text, "lxml")
    table = soup.find("table", id="mainTable")
    if not table:
        return {"gmp_premium": 0.0, "gmp_pct": 0.0}

    name_lower = company_name.lower().split()[0]
    for row in table.find_all("tr"):
        cols = row.find_all("td")
        if len(cols) < 4:
            continue
        row_name = cols[0].get_text(strip=True).lower()
        if name_lower in row_name:
            try:
                premium = float(cols[2].get_text(strip=True).replace(",", ""))
                pct_text = cols[3].get_text(strip=True).replace("%", "").replace(",", "")
                pct = float(pct_text)
                return {"gmp_premium": premium, "gmp_pct": pct}
            except ValueError:
                pass
    return {"gmp_premium": 0.0, "gmp_pct": 0.0}


def fetch_news_sentiment(company_name: str, api_key: str) -> float:
    """Returns % positive news articles about the company."""
    from newsapi import NewsApiClient
    newsapi = NewsApiClient(api_key=api_key)
    try:
        articles = newsapi.get_everything(
            q=f"{company_name} IPO",
            language="en",
            sort_by="publishedAt",
            page_size=20,
        )
        texts = [
            f"{a['title']} {a.get('description', '')}"
            for a in articles.get("articles", [])
        ]
        return score_texts_with_finbert(texts)
    except Exception:
        return 50.0


def fetch_twitter_sentiment(company_name: str, bearer_token: str) -> float | None:
    """Returns % bullish tweets. Returns None if token unavailable."""
    if not bearer_token:
        return None
    import tweepy
    client = tweepy.Client(bearer_token=bearer_token)
    try:
        results = client.search_recent_tweets(
            query=f"{company_name} IPO -is:retweet lang:en",
            max_results=50,
            tweet_fields=["text"],
        )
        if not results.data:
            return 50.0
        texts = [t.text for t in results.data]
        return score_texts_with_finbert(texts)
    except Exception:
        return None


def fetch_reddit_sentiment(company_name: str, client_id: str,
                            client_secret: str, user_agent: str) -> float:
    """Returns % positive Reddit posts from Indian investing subs."""
    import praw
    reddit = praw.Reddit(
        client_id=client_id,
        client_secret=client_secret,
        user_agent=user_agent,
    )
    texts = []
    for sub in ["IndiaInvestments", "IndianStockMarket"]:
        try:
            for post in reddit.subreddit(sub).search(
                f"{company_name} IPO", limit=15, time_filter="month"
            ):
                texts.append(f"{post.title} {post.selftext[:200]}")
        except Exception:
            pass
    return score_texts_with_finbert(texts) if texts else 50.0


def compute_sentiment_score(
    gmp_pct: float,
    news_positive_pct: float,
    twitter_bullish_pct: float | None,
    reddit_sentiment_pct: float,
) -> float:
    """
    Weighted sentiment score 0–10.
    Weights: GMP 40%, News 25%, Twitter 20%, Reddit 15%.
    If Twitter is None (token unavailable), its 20% weight is split:
    GMP +10% → 50%, News +10% → 35%, Reddit unchanged at 15%.
    """
    gmp_norm = min(gmp_pct / 50.0, 1.0)
    if twitter_bullish_pct is None:
        raw = (
            0.50 * gmp_norm
            + 0.35 * (news_positive_pct / 100.0)
            + 0.15 * (reddit_sentiment_pct / 100.0)
        )
    else:
        raw = (
            0.40 * gmp_norm
            + 0.25 * (news_positive_pct / 100.0)
            + 0.20 * (twitter_bullish_pct / 100.0)
            + 0.15 * (reddit_sentiment_pct / 100.0)
        )
    return round(min(max(raw * 10, 0.0), 10.0), 2)
