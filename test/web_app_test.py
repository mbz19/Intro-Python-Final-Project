import pytest

from app.portfolio import SORT_KEYS, yahoo_ticker
from web_app import create_app

ATTENDANCE = [
    ["Timestamp", "Are you here?", "What day is today?", "NetID"],
    ["9/30/2026 20:05:00", "Yes", "9/30/2026", "ab123"],
]


@pytest.fixture
def client(monkeypatch, sheet_rows):
    # Swap the Google calls for fake rows, so tests never touch the real sheets
    monkeypatch.setattr("web_app.routes.home_routes.get_holdings_rows", lambda: sheet_rows)
    monkeypatch.setattr("web_app.routes.holdings_routes.get_holdings_rows", lambda: sheet_rows)
    monkeypatch.setattr("web_app.routes.attendance_routes.get_attendance_rows", lambda: ATTENDANCE)
    monkeypatch.setenv("ADMIN_KEY", "test-key")

    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_dashboard(client, stocks):
    response = client.get("/")
    assert response.status_code == 200
    top_gainer = max(stocks, key=lambda row: row[9])
    assert yahoo_ticker(top_gainer[1]) in response.data.decode()


def test_holdings(client, stocks):
    response = client.get("/holdings?sort=gain&order=desc&movers=5")
    assert response.status_code == 200
    page = response.data.decode()
    for row in stocks:
        is_mover = abs(row[8]) >= 0.05
        link = f"finance.yahoo.com/quote/{yahoo_ticker(row[1])}/news"
        assert (link in page) == is_mover


def test_holdings_columns_are_sortable(client):
    page = client.get("/holdings").data.decode()
    for key in SORT_KEYS:
        assert f"sort={key}&" in page
        assert "▼" in client.get(f"/holdings?sort={key}&order=desc").data.decode()


def test_attendance_requires_admin(client):
    response = client.get("/attendance")
    assert response.status_code == 302
    assert "/admin/login" in response.headers["Location"]


def test_wrong_admin_key(client):
    response = client.post("/admin/login", data={"admin_key": "wrong"})
    assert b"Wrong admin key" in response.data


def test_attendance_after_login(client):
    client.post("/admin/login", data={"admin_key": "test-key"})
    response = client.get("/attendance")
    assert response.status_code == 200
    assert b"ab123" in response.data

def test_dashboard_sell_suggestions(client):
    page = client.get("/?loss=0&gain=").data.decode()  # sell if below 0% flags every losing stock
    assert "Sell suggestions" in page
    assert "Sell if below" in page
    off = client.get("/?loss=&gain=").data.decode()
    assert "No sales suggested with these settings." in off


def test_dashboard_sell_alerts(client, monkeypatch, stocks):
    assert "past a sell limit" not in client.get("/").data.decode()  # the test sheet has no limits

    rows = [row + [10, 10] for row in stocks]  # sell if down 10%, sell if up 10%
    monkeypatch.setattr("web_app.routes.home_routes.get_holdings_rows", lambda: rows)
    page = client.get("/").data.decode()
    crossed = [row for row in stocks if abs(row[7]) >= 0.10]  # column 7 is the total return
    assert 0 < len(crossed) < len(stocks)  # some stocks are past a limit and some aren't
    assert f"{len(crossed)} holdings are past a sell limit" in page

def test_dashboard_ignores_infinite_cash(client):
    assert client.get("/?cash=inf").status_code == 200
    assert client.get("/dashboard/sell-list.csv?cash=1e999").status_code == 200

def test_sell_list_download(client):
    response = client.get("/dashboard/sell-list.csv?loss=0&gain=0")
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "attachment" in response.headers["Content-Disposition"]
    lines = response.data.decode().splitlines()
    assert lines[0].startswith("Ticker,Company,Reason")
    assert len(lines) == 1 + 6  # every test stock is either down or up


GOOD_HOLDING = {"symbol": "NASDAQ:NVDA", "qty": "5", "cost_per_share": "120", "sell_below": "20", "sector": "TMT"}


def test_add_holding_requires_admin(client):
    response = client.get("/admin/holdings/new")
    assert response.status_code == 302
    assert "/admin/login" in response.headers["Location"]


def test_add_holding(client, monkeypatch):
    added = []
    monkeypatch.setattr("web_app.routes.admin_routes.add_holding", lambda holding: added.append(holding) or 42)
    client.post("/admin/login", data={"admin_key": "test-key"})
    assert "Add a holding" in client.get("/admin").data.decode()

    response = client.post("/admin/holdings/new", data=GOOD_HOLDING)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/holdings")
    assert added[0]["symbol"] == "NASDAQ:NVDA"
    assert added[0]["sell_below"] == 20
    assert added[0]["sector"] == "TMT"
    assert "Added NASDAQ:NVDA to row 42" in client.get("/holdings").data.decode()


def test_add_holding_form_errors(client, monkeypatch):
    added = []
    monkeypatch.setattr("web_app.routes.admin_routes.add_holding", lambda holding: added.append(holding))
    client.post("/admin/login", data={"admin_key": "test-key"})
    page = client.post("/admin/holdings/new", data={**GOOD_HOLDING, "qty": "0"}).data.decode()
    assert "Shares must be a number above 0." in page
    assert 'value="NASDAQ:NVDA"' in page  # what was typed stays in the form
    assert added == []  # nothing was written to the sheet


def test_add_holding_without_credentials(client, monkeypatch):
    def no_key_file(holding):
        raise FileNotFoundError("google-credentials.json")

    monkeypatch.setattr("web_app.routes.admin_routes.add_holding", no_key_file)
    client.post("/admin/login", data={"admin_key": "test-key"})
    page = client.post("/admin/holdings/new", data=GOOD_HOLDING).data.decode()
    assert "needs the service account key file" in page
