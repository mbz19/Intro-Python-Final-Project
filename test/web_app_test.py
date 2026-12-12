import pytest

from web_app import create_app

HOLDINGS = [["Apple Inc", "NASDAQ:AAPL", 10, 100, 1000, 150, 1500, 0.5, 0.02, 500, 30]]
ATTENDANCE = [
    ["Timestamp", "Are you here?", "What day is today?", "NetID"],
    ["9/30/2026 20:05:00", "Yes", "9/30/2026", "ab123"],
]


@pytest.fixture
def client(monkeypatch):
    # swap the Google calls for fake rows, so tests never touch the real sheets
    monkeypatch.setattr("web_app.routes.home_routes.get_holdings_rows", lambda: HOLDINGS)
    monkeypatch.setattr("web_app.routes.holdings_routes.get_holdings_rows", lambda: HOLDINGS)
    monkeypatch.setattr("web_app.routes.attendance_routes.get_attendance_rows", lambda: ATTENDANCE)
    monkeypatch.setenv("ADMIN_KEY", "test-key")

    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_dashboard(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"AAPL" in response.data


def test_holdings(client):
    response = client.get("/holdings?sort=gain&order=desc&movers=1")
    assert response.status_code == 200
    assert b"finance.yahoo.com/quote/AAPL" in response.data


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