from app.portfolio import (
    to_number, to_usd, to_pct, yahoo_ticker, parse_holding,
    build_portfolio, sort_holdings, big_movers,
)

# Same column order as the sheet: Name, Symbol, Qty, Cost/share, Cost, Price, Mkt value,
ROWS = [
    ["Apple Inc", "NASDAQ:AAPL", 10, 100, 1000, 150, 1500, 0.5, 0.02, 500, 30],
    ["Capri Holdings Ltd", "NYSE:CPRI", 10, 40, 400, 20, 200, -0.5, -0.06, -200, 9.4],
    ["Berkshire Hathaway Inc Class B", "NYSE:BRK.B", 2, 100, 200, 150, 300, 0.5, 0.001, 100, "Not Available"],
    [],                           # blank row
    ["Total", "", "", "", 1600],  # not a holding
]


def test_to_number():
    assert to_number(12.5) == 12.5
    assert to_number("$1,394.72") == 1394.72
    assert to_number("(134.54)") == -134.54
    assert to_number("Not Available") is None


def test_formatting():
    assert to_usd(1234.5) == "$1,234.50"
    assert to_usd(-67.21) == "-$67.21"
    assert to_pct(0.0528) == "5.28%"
    assert to_usd(None) == "—"


def test_yahoo_ticker():
    assert yahoo_ticker("NASDAQ:AAPL") == "AAPL"
    assert yahoo_ticker("NYSE:BRK.B") == "BRK-B"


def test_parse_holding_skips_non_holdings():
    assert parse_holding([]) is None
    assert parse_holding(["Total", "", "", "", 1600]) is None


def test_build_portfolio():
    holdings, summary = build_portfolio(ROWS)
    assert summary["count"] == 3
    assert summary["total_cost"] == 1600
    assert summary["total_value"] == 2000
    assert summary["total_gain"] == 400
    assert summary["total_return"] == 0.25
    assert holdings[0]["gain"] == 500
    assert holdings[0]["weight"] == 0.75
    assert holdings[2]["pe"] is None


def test_sort_and_movers():
    holdings, _ = build_portfolio(ROWS)
    assert [h["ticker"] for h in sort_holdings(holdings, "gain")] == ["AAPL", "BRK-B", "CPRI"]
    assert [h["ticker"] for h in big_movers(holdings, 5)] == ["CPRI"]