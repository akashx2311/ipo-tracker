import responses as rsps
from modules.fundamental_analyzer import fetch_financials, compute_fundamental_score

SCREENER_HTML = """
<html><body>
  <section id="profit-loss">
    <table>
      <tr><th>Revenue</th><td>800</td><td>1000</td><td>2000</td><td>3500</td></tr>
    </table>
  </section>
  <ul id="top-ratios">
    <li><span class="name">P/E</span><span class="value">45.2</span></li>
    <li><span class="name">Debt / Equity</span><span class="value">1.2</span></li>
    <li><span class="name">OPM</span><span class="value">18%</span></li>
    <li><span class="name">Price / Sales</span><span class="value">5.3</span></li>
  </ul>
  <section id="shareholding">
    <table>
      <tr><th>Promoters</th><td>62.5%</td></tr>
    </table>
  </section>
  <section id="peers">
    <table>
      <tr><th>Company</th><th>P/E</th></tr>
      <tr><td>Peer A</td><td>40.0</td></tr>
      <tr><td>Peer B</td><td>50.0</td></tr>
    </table>
  </section>
</body></html>
"""

@rsps.activate
def test_fetch_financials_parses_pe_and_de():
    rsps.add(rsps.GET, "https://www.screener.in/company/DEMOCORP/",
             body=SCREENER_HTML, status=200)
    data = fetch_financials("DEMOCORP")
    assert data["pe_ratio"] == 45.2
    assert data["debt_equity"] == 1.2
    assert data["ebitda_margin"] == 18.0
    assert data["ps_ratio"] == 5.3
    assert data["promoter_holding"] == 62.5
    assert data["peer_avg_pe"] == 45.0  # (40+50)/2
    assert "revenue_growth_3y" in data

@rsps.activate
def test_fetch_financials_returns_empty_on_error():
    rsps.add(rsps.GET, "https://www.screener.in/company/BAD/",
             body="", status=404)
    data = fetch_financials("BAD")
    assert data == {}

def test_compute_fundamental_score_high():
    data = {
        "revenue_growth_3y": 120.0,
        "ebitda_margin": 22.0,
        "debt_equity": 0.5,
        "promoter_holding": 65.0,
        "pe_ratio": 20.0,
        "peer_avg_pe": 30.0,
    }
    score = compute_fundamental_score(data)
    assert 7.0 <= score <= 10.0

def test_compute_fundamental_score_low():
    data = {
        "revenue_growth_3y": -10.0,
        "ebitda_margin": -5.0,
        "debt_equity": 5.0,
        "promoter_holding": 10.0,
        "pe_ratio": 200.0,
        "peer_avg_pe": 30.0,
    }
    score = compute_fundamental_score(data)
    assert 0.0 <= score <= 4.0

def test_compute_fundamental_score_clamped():
    score = compute_fundamental_score({
        "revenue_growth_3y": 500.0, "ebitda_margin": 80.0,
        "debt_equity": 0.0, "promoter_holding": 100.0,
        "pe_ratio": 0.1, "peer_avg_pe": 50.0,
    })
    assert score == 10.0
