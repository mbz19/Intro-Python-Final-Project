from app.portfolio import build_portfolio
from app.suggestions import sell_suggestions, suggestions_csv, CSV_COLUMNS


def row(symbol, qty, cost_per_share, price):
    # same column order as the sheet; only these four matter here
    return [f"{symbol} Inc", f"NYSE:{symbol}", qty, cost_per_share, "", price, "", "", 0, "", 10]


HOLDINGS, _ = build_portfolio([
    row("LOSE", 10, 100, 70),    # -30%, worth $700
    row("DOWN", 10, 100, 95),    # -5%,  worth $950
    row("FLAT", 10, 100, 101),   # +1%,  worth $1,010
    row("WIN", 10, 100, 200),    # +100%, worth $2,000
])


def tickers(sales):
    return [(s["ticker"], s["reason"]) for s in sales]


def test_stop_loss_and_take_profit():
    sales, summary = sell_suggestions(HOLDINGS, loss_pct=20, gain_pct=50)
    assert tickers(sales) == [("LOSE", "Stop-loss"), ("WIN", "Take profit")]
    assert summary["proceeds"] == 2700
    assert summary["realized_gain"] == -300 + 1000


def test_rules_can_be_turned_off():
    sales, summary = sell_suggestions(HOLDINGS, loss_pct=None, gain_pct=None)
    assert sales == []
    assert summary["shortfall"] == 0


def test_raise_cash_sells_lowest_gain_first():
    sales, summary = sell_suggestions(HOLDINGS, loss_pct=None, gain_pct=None, cash_needed=1000)
    assert tickers(sales) == [("LOSE", "Raise cash"), ("DOWN", "Raise cash")]
    assert sales[0]["shares"] == 10           # all of LOSE: $700
    assert sales[1]["shares"] == 4            # 4 x $95 covers the last $300
    assert summary["proceeds"] == 1080
    assert summary["shortfall"] == 0


def test_rule_sales_count_toward_cash():
    sales, _ = sell_suggestions(HOLDINGS, loss_pct=20, gain_pct=50, cash_needed=1000)
    assert "Raise cash" not in [s["reason"] for s in sales]


def test_shortfall_when_portfolio_is_too_small():
    sales, summary = sell_suggestions(HOLDINGS, loss_pct=None, gain_pct=None, cash_needed=10000)
    assert len(sales) == 4
    assert summary["proceeds"] == 4660
    assert summary["shortfall"] == 5340


def test_csv():
    sales, _ = sell_suggestions(HOLDINGS, loss_pct=20, gain_pct=50)
    lines = suggestions_csv(sales).splitlines()
    assert lines[0] == ",".join(CSV_COLUMNS)
    assert lines[1] == "LOSE,LOSE Inc,Stop-loss,10,70.00,700.00,-300.00,-30.00%"
    assert len(lines) == 3

def test_losses_are_listed_first():
    # LOSE (stop-loss) + WIN (take profit) raise $2,700, so 4 shares of DOWN cover the last $300
    sales, _ = sell_suggestions(HOLDINGS, loss_pct=20, gain_pct=50, cash_needed=3000)
    assert tickers(sales) == [("LOSE", "Stop-loss"), ("DOWN", "Raise cash"), ("WIN", "Take profit")]