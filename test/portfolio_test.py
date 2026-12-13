import pytest

from app.portfolio import (
    to_number, to_usd, to_pct, yahoo_ticker, parse_holding,
    build_portfolio, sort_holdings, big_movers,
)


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
    assert yahoo_ticker("NASDAQ:TESTA") == "TESTA"
    assert yahoo_ticker("NYSE:TESTB.B") == "TESTB-B"


def test_parse_holding_skips_non_holdings():
    assert parse_holding([]) is None
    assert parse_holding(["Total", "", "", "", 1600]) is None


def test_build_portfolio(stocks, sheet_rows):
    holdings, summary = build_portfolio(sheet_rows)
    total_cost = sum(row[4] for row in stocks)
    total_value = sum(row[6] for row in stocks)
    assert summary["count"] == len(stocks)
    assert summary["total_cost"] == total_cost
    assert summary["total_value"] == total_value
    assert summary["total_gain"] == total_value - total_cost
    assert summary["total_return"] == pytest.approx(total_value / total_cost - 1)
    assert summary["winners"] == sum(1 for row in stocks if row[9] > 0)
    assert summary["losers"] == sum(1 for row in stocks if row[9] < 0)
    for holding, row in zip(holdings, stocks):
        assert holding["gain"] == row[9]
        assert holding["weight"] == pytest.approx(row[6] / total_value)
        assert holding["pe"] == to_number(row[10])


# (sort key, position of the sheet column it should follow)
@pytest.mark.parametrize("sort_by, column", [
    ("name", 0),
    ("qty", 2),
    ("cost", 3),
    ("price", 5),
    ("value", 6),
    ("return", 7),
    ("weekly", 8),
    ("gain", 9),
    ("weight", 6),  # the bigger the market value, the bigger the weight
])
@pytest.mark.parametrize("descending", [True, False])
def test_sort_by_column(stocks, sheet_rows, sort_by, column, descending):
    holdings, _ = build_portfolio(sheet_rows)
    expected = sorted(stocks, key=lambda row: row[column], reverse=descending)
    result = sort_holdings(holdings, sort_by, descending=descending)
    assert [h["name"] for h in result] == [row[0] for row in expected]


def test_sort_by_ticker_ignores_exchange(stocks, sheet_rows):
    holdings, _ = build_portfolio(sheet_rows)
    result = sort_holdings(holdings, "symbol", descending=False)
    assert [h["ticker"] for h in result] == sorted(yahoo_ticker(row[1]) for row in stocks)


@pytest.mark.parametrize("descending", [True, False])
def test_sort_keeps_missing_values_last(stocks, sheet_rows, descending):
    holdings, _ = build_portfolio(sheet_rows)
    ratios = sorted((row[10] for row in stocks if row[10] != "Not Available"), reverse=descending)
    result = sort_holdings(holdings, "pe", descending=descending)
    assert [h["pe"] for h in result] == ratios + [None]


def test_big_movers(stocks, sheet_rows):
    holdings, _ = build_portfolio(sheet_rows)
    expected = [row[0] for row in stocks if abs(row[8]) >= 0.05]
    assert 0 < len(expected) < len(stocks)  # some stocks pass the filter and some don't
    assert [h["name"] for h in big_movers(holdings, 5)] == expected