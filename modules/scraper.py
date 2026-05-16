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


def _parse_ipo_detail(slug: str) -> dict:
    """Fetch price band, lot size, dates from chittorgarh IPO detail page."""
    soup = _get(f"https://www.chittorgarh.com/ipo/{slug}/")
    if not soup:
        return {}
    result: dict = {}
    for row in soup.find_all("tr"):
        cols = [td.get_text(strip=True) for td in row.find_all(["td", "th"])]
        if len(cols) < 2:
            continue
        label, value = cols[0].strip(), cols[1].strip()
        if label == "Price Band":
            # e.g. "₹162 to ₹171" or "₹95.00 to ₹100.00"
            import re as _re
            nums = _re.findall(r"[\d.]+", value.replace(",", ""))
            if len(nums) >= 2:
                result["price_band_low"] = float(nums[0])
                result["price_band_high"] = float(nums[1])
            elif len(nums) == 1:
                result["price_band_low"] = result["price_band_high"] = float(nums[0])
        elif label == "Lot Size":
            import re as _re
            m = _re.search(r"(\d+)", value.replace(",", ""))
            if m:
                result["lot_size"] = int(m.group(1))
        elif label == "IPO Date":
            # e.g. "5 to 7 May, 2026" or "30 Apr to 5 May, 2026"
            import re as _re
            parts = _re.split(r"\s+to\s+", value, flags=_re.I)
            if len(parts) == 2:
                result["open_date"] = parts[0].strip()
                result["close_date"] = parts[1].strip()
        elif label == "Listing At":
            result["exchange"] = "BOTH" if ("BSE" in value and "NSE" in value) else value.split(",")[0].strip()
    return result


def fetch_active_ipos() -> list[dict]:
    """Scrape chittorgarh dashboard and return list of currently open IPOs."""
    import re
    from datetime import datetime

    soup = _get("https://www.chittorgarh.com/ipo/ipo_dashboard.asp")
    if not soup:
        return []
    table = soup.find("table")
    if not table:
        return []

    today = datetime.today()
    ipos = []
    for row in table.find_all("tr")[1:]:
        td = row.find("td")
        a = row.find("a", href=True)
        if not td or not a:
            continue
        company_name = a.get_text(strip=True)
        # date text follows the link, e.g. "05 - 07 May" or "30 Apr - 05 May"
        full_text = td.get_text(strip=True)
        date_text = full_text.replace(company_name, "").strip()
        # parse close date (right side of " - ")
        parts = date_text.split("-")
        if len(parts) < 2:
            continue
        close_raw = parts[-1].strip()  # e.g. "07 May" or "05 May"
        try:
            close_date = datetime.strptime(f"{close_raw} {today.year}", "%d %b %Y")
        except ValueError:
            continue
        # open date
        open_raw = parts[0].strip()  # e.g. "05" or "30 Apr"
        try:
            if re.match(r"^\d+$", open_raw):  # just a day number
                open_date = datetime.strptime(f"{open_raw} {close_date.strftime('%b %Y')}", "%d %b %Y")
            else:
                open_date = datetime.strptime(f"{open_raw} {today.year}", "%d %b %Y")
        except ValueError:
            open_date = close_date

        # only include currently open IPOs
        if not (open_date.date() <= today.date() <= close_date.date()):
            continue

        slug = a["href"].strip("/").split("/")[-2]  # e.g. "onemi-technology-ipo"
        detail = _parse_ipo_detail(slug)
        if not detail.get("price_band_high"):
            continue

        ipos.append({
            "company_name": company_name,
            "open_date": open_date.strftime("%Y%m%d"),
            "close_date": close_date.strftime("%Y%m%d"),
            "price_band_low": detail.get("price_band_low", 0.0),
            "price_band_high": detail.get("price_band_high", 0.0),
            "lot_size": detail.get("lot_size", 0),
            "exchange": detail.get("exchange", "NSE"),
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
