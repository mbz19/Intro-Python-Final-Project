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
    page = client.get("/?loss=0&gain=").data.decode()  # stop-loss at 0% flags every losing stock
    assert "Sell suggestions" in page
    assert "Stop-loss" in page
    off = client.get("/?loss=&gain=").data.decode()
    assert "No sales suggested with these settings." in off


def test_sell_list_download(client):
    response = client.get("/dashboard/sell-list.csv?loss=0&gain=0")
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "attachment" in response.headers["Content-Disposition"]
    lines = response.data.decode().splitlines()
    assert lines[0].startswith("Ticker,Company,Reason")
    assert len(lines) == 1 + 6  # every test stock is either down or up