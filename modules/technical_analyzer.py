import yfinance as yf
import pandas as pd
import ta


def fetch_intraday(ticker: str, interval: str = "15m") -> pd.DataFrame:
    """Fetch today's intraday data. ticker: e.g. 'OLAELEC.NS'"""
    df = yf.download(ticker, period="1d", interval=interval, progress=False)
    return df


def compute_technicals(df: pd.DataFrame) -> dict:
    """
    Compute RSI, pivot-point support/resistance, and volume ratio
    from an OHLCV DataFrame with at least 2 rows.
    """
    if len(df) < 2:
        return {"rsi": 50.0, "support": 0.0, "resistance": 0.0, "volume_ratio": 1.0}

    close = df["Close"]
    high = df["High"]
    low = df["Low"]
    volume = df["Volume"]

    rsi_series = ta.momentum.RSIIndicator(close=close, window=min(14, len(df) - 1)).rsi()
    rsi = float(rsi_series.iloc[-1]) if not rsi_series.empty else 50.0
    if pd.isna(rsi):
        rsi = 50.0

    prev_high = float(high.iloc[-2])
    prev_low = float(low.iloc[-2])
    prev_close = float(close.iloc[-2])
    pivot = (prev_high + prev_low + prev_close) / 3
    support = (2 * pivot) - prev_high
    resistance = (2 * pivot) - prev_low

    avg_volume = float(volume.mean())
    last_volume = float(volume.iloc[-1])
    volume_ratio = round(last_volume / avg_volume, 2) if avg_volume > 0 else 1.0

    return {
        "rsi": round(rsi, 2),
        "support": round(support, 2),
        "resistance": round(resistance, 2),
        "volume_ratio": volume_ratio,
    }


def get_listing_verdict(
    listing_gain_pct: float, rsi: float, volume_ratio: float
) -> str:
    """
    Derive listing day action from gain, RSI, and volume.
    HOLD: moderate gain, neutral RSI
    BOOK PARTIAL: high gain or overbought RSI
    EXIT: negative or near-zero gain with weak momentum
    """
    if listing_gain_pct < 2.0 or (rsi < 40 and volume_ratio < 1.0):
        return "EXIT"
    if listing_gain_pct >= 25.0 or rsi >= 70:
        return "BOOK PARTIAL"
    return "HOLD"
