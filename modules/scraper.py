# modules/scraper.py
import re
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "en-IN,en;q=0.9",
}


def _get(url: str) -> BeautifulSoup | None:
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.raise_for_status()
        return BeautifulSoup(r.text, "lxml")
    except requests.exceptions.RequestException:
        return None


def fetch_active_ipos() -> list[dict]:
    """Scrape NSE IPO page and return list of active IPOs."""
    soup = _get("https://www.nseindia.com/market-data/ipo")
    if not soup:
        return []
    table = soup.find("table", class_="mDataTable")
    if not table:
        return []
    rows = table.find_all("tr")[1:]
    ipos = []
    for row in rows:
        cols = [td.get_text(strip=True) for td in row.find_all("td")]
        if len(cols) < 5:
            continue
        price_text = cols[3]  # e.g. "72-76" or "76"
        parts = price_text.replace("Rs.", "").strip().split("-")
        try:
            price_low = float(parts[0].strip())
            price_high = float(parts[-1].strip())
            lot_size = int(cols[4].replace(",", ""))
        except (ValueError, IndexError):
            continue
        ipos.append({
            "company_name": cols[0],
            "open_date": cols[1],
            "close_date": cols[2],
            "price_band_low": price_low,
            "price_band_high": price_high,
            "lot_size": lot_size,
            "exchange": "NSE",
        })
    return ipos


def fetch_subscription_status(ipo_slug: str) -> dict:
    """
    Scrape subscription figures from chittorgarh.
    ipo_slug: e.g. 'ola-electric'
    """
    url = f"https://www.chittorgarh.com/ipo/{ipo_slug}/subscription/"
    soup = _get(url)
    if not soup:
        return {}
    table = soup.find("table", id="tblIPOsubscription")
    if not table:
        return {}
    data = {"qib": 0.0, "nii": 0.0, "retail": 0.0}
    for row in table.find_all("tr"):
        cols = row.find_all("td")
        if len(cols) < 2:
            continue
        label = cols[0].get_text(strip=True).lower()
        try:
            val = float(cols[1].get_text(strip=True).replace(",", ""))
        except ValueError:
            continue
        if "qib" in label:
            data["qib"] = val
        elif "nii" in label or "hni" in label:
            data["nii"] = val
        elif "retail" in label:
            data["retail"] = val
    data["avg_subscription"] = (data["qib"] + data["nii"] + data["retail"]) / 3
    return data


def fetch_allotment_status(ipo_slug: str) -> dict:
    """
    Scrape allotment details from chittorgarh IPO allotment page.
    Returns dict with allotment_date if found.
    """
    url = f"https://www.chittorgarh.com/ipo/{ipo_slug}/allotment/"
    soup = _get(url)
    if not soup:
        return {}
    result = {}
    text = soup.get_text()
    match = re.search(r"allotment\s+date[:\s]+(\d{1,2}[- ]\w+[- ]\d{4})", text, re.I)
    if match:
        result["allotment_date"] = match.group(1)
    return result
