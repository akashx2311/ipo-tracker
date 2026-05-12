import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    )
}


def fetch_financials(symbol: str) -> dict:
    """
    Fetch key financial ratios from screener.in.
    symbol: NSE/BSE ticker, e.g. 'OLAELEC'
    """
    url = f"https://www.screener.in/company/{symbol}/"
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.raise_for_status()
    except requests.exceptions.RequestException:
        return {}

    soup = BeautifulSoup(r.text, "lxml")
    data = {}

    ratios_ul = soup.find("ul", id="top-ratios")
    if ratios_ul:
        for li in ratios_ul.find_all("li"):
            name_el = li.find("span", class_="name")
            val_el = li.find("span", class_="value")
            if not name_el or not val_el:
                continue
            name = name_el.get_text(strip=True).lower()
            val_text = val_el.get_text(strip=True).replace(",", "").replace("%", "")
            try:
                val = float(val_text)
            except ValueError:
                continue
            if "p/e" in name:
                data["pe_ratio"] = val
            elif "debt / equity" in name or "d/e" in name:
                data["debt_equity"] = val
            elif "opm" in name or "ebitda" in name:
                data["ebitda_margin"] = val

    pl_section = soup.find("section", id="profit-loss")
    if pl_section:
        for row in pl_section.find_all("tr"):
            header = row.find("th")
            if header and "revenue" in header.get_text(strip=True).lower():
                cells = [td.get_text(strip=True).replace(",", "") for td in row.find_all("td")]
                nums = []
                for c in cells[-3:]:
                    try:
                        nums.append(float(c))
                    except ValueError:
                        pass
                if len(nums) >= 2 and nums[0] > 0:
                    cagr = ((nums[-1] / nums[0]) ** (1 / max(len(nums) - 1, 1)) - 1) * 100
                    data["revenue_growth_3y"] = round(cagr, 2)
                break

    return data


def compute_fundamental_score(data: dict) -> float:
    """
    Compute a 0–10 fundamental score from financial data.
    Weights: revenue_growth(25%) + ebitda_margin(20%) + debt_equity(20%)
             + promoter_holding(20%) + pe_vs_peer(15%)
    """
    score = 0.0

    growth = data.get("revenue_growth_3y", 0.0)
    score += min(max(growth / 100.0, 0.0), 1.0) * 10 * 0.25

    margin = data.get("ebitda_margin", 0.0)
    score += min(max(margin / 30.0, 0.0), 1.0) * 10 * 0.20

    de = data.get("debt_equity", 2.0)
    score += min(max((4.0 - de) / 4.0, 0.0), 1.0) * 10 * 0.20

    prom = data.get("promoter_holding", 30.0)
    score += min(max((prom - 20.0) / 50.0, 0.0), 1.0) * 10 * 0.20

    pe = data.get("pe_ratio", 50.0)
    peer_pe = data.get("peer_avg_pe", 40.0)
    if peer_pe > 0:
        pe_ratio_norm = min(max(1.0 - (pe / (peer_pe * 2)), 0.0), 1.0)
        score += pe_ratio_norm * 10 * 0.15

    return round(min(score, 10.0), 2)
