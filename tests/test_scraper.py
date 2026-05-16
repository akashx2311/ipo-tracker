# tests/test_scraper.py
import responses as rsps
import pytest
from modules.scraper import (
    fetch_active_ipos,
    fetch_subscription_status,
    fetch_allotment_status,
)

from datetime import datetime

# Today's date for building mock open/close dates
_TODAY = datetime.today()
_OPEN  = f"{_TODAY.strftime('%d %b').lstrip('0')} - {_TODAY.strftime('%d %b')}"  # same-day range

CHITTORGARH_DASHBOARD_HTML = f"""
<html><body>
<table>
  <tr><th>Company</th><th>Issue Date</th></tr>
  <tr>
    <td><a href="/ipo/demo-corp-ipo/999/">Demo Corp Ltd</a>{_OPEN}</td>
  </tr>
</table>
</body></html>
"""

CHITTORGARH_DETAIL_HTML = f"""
<html><body>
<table>
  <tr><td>Price Band</td><td>₹72 to ₹76</td></tr>
  <tr><td>Lot Size</td><td>195 Shares</td></tr>
  <tr><td>IPO Date</td><td>{_TODAY.strftime('%-d %b')} to {_TODAY.strftime('%-d %b, %Y')}</td></tr>
  <tr><td>Listing At</td><td>BSE, NSE</td></tr>
</table>
</body></html>
"""

@rsps.activate
def test_fetch_active_ipos_returns_list():
    rsps.add(rsps.GET, "https://www.chittorgarh.com/ipo/ipo_dashboard.asp",
             body=CHITTORGARH_DASHBOARD_HTML, status=200)
    rsps.add(rsps.GET, "https://www.chittorgarh.com/ipo/demo-corp-ipo/",
             body=CHITTORGARH_DETAIL_HTML, status=200)
    ipos = fetch_active_ipos()
    assert isinstance(ipos, list)
    assert len(ipos) == 1
    assert ipos[0]["company_name"] == "Demo Corp Ltd"
    assert ipos[0]["price_band_high"] == 76.0
    assert ipos[0]["lot_size"] == 195

@rsps.activate
def test_fetch_active_ipos_returns_empty_on_error():
    rsps.add(rsps.GET, "https://www.chittorgarh.com/ipo/ipo_dashboard.asp",
             body="", status=500)
    ipos = fetch_active_ipos()
    assert ipos == []

SUB_HTML = """
<html><body>
<table id="tblIPOsubscription">
  <tr><td>QIB</td><td>38.40</td></tr>
  <tr><td>NII</td><td>12.10</td></tr>
  <tr><td>Retail</td><td>3.20</td></tr>
</table>
</body></html>
"""

@rsps.activate
def test_fetch_subscription_status():
    rsps.add(rsps.GET,
             "https://www.chittorgarh.com/ipo/demo-corp/subscription/",
             body=SUB_HTML, status=200)
    status = fetch_subscription_status("demo-corp")
    assert status["qib"] == 38.40
    assert status["nii"] == 12.10
    assert status["retail"] == 3.20
    assert status["avg_subscription"] == pytest.approx((38.40 + 12.10 + 3.20) / 3, abs=0.1)

@rsps.activate
def test_fetch_subscription_status_empty_table():
    rsps.add(rsps.GET,
             "https://www.chittorgarh.com/ipo/unknown-co/subscription/",
             body="<html><body></body></html>", status=200)
    status = fetch_subscription_status("unknown-co")
    assert status == {}

ALLOTMENT_HTML_MATCH = """
<html><body>
<p>Allotment Date: 20 May 2026</p>
</body></html>
"""

ALLOTMENT_HTML_NO_MATCH = """
<html><body>
<p>No allotment information available.</p>
</body></html>
"""

@rsps.activate
def test_fetch_allotment_status_found():
    rsps.add(rsps.GET,
             "https://www.chittorgarh.com/ipo/demo-corp/allotment/",
             body=ALLOTMENT_HTML_MATCH, status=200)
    result = fetch_allotment_status("demo-corp")
    assert "allotment_date" in result
    assert "2026" in result["allotment_date"]

@rsps.activate
def test_fetch_allotment_status_not_found():
    rsps.add(rsps.GET,
             "https://www.chittorgarh.com/ipo/demo-corp/allotment/",
             body=ALLOTMENT_HTML_NO_MATCH, status=200)
    result = fetch_allotment_status("demo-corp")
    assert result == {}
