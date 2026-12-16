from app.portfolio import build_portfolio
from app.suggestions import sell_suggestions, sell_alerts, suggestions_csv, CSV_COLUMNS


def row(symbol, qty, cost_per_share, price, below="", above=""):
    # same column order as the sheet; only these four and the two sell limits matter here
    return [f"{symbol} Inc", f"NYSE:{symbol}", qty, cost_per_share, "", price, "", "", 0, "", 10, below, above]


HOLDINGS, _ = build_portfolio([
    row("LOSE", 10, 100, 70),    # -30%, worth $700
    row("DOWN", 10, 100, 95),    # -5%,  worth $950
    row("FLAT", 10, 100, 101),   # +1%,  worth $1,010
    row("WIN", 10, 100, 200),    # +100%, worth $2,000
])


def tickers(sales):
    return [(s["ticker"], s["reason"]) for s in sales]


def test_sell_if_below_and_above():
    sales, summary = sell_suggestions(HOLDINGS, loss_pct=20, gain_pct=50)
    assert tickers(sales) == [("LOSE", "Sell if below"), ("WIN", "Sell if above")]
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


def test_losses_are_sold_first():
    # all of LOSE ($700) and DOWN ($950), then 7 shares of WIN ($1,400); FLAT is never reached
    sales, summary = sell_suggestions(HOLDINGS, loss_pct=20, gain_pct=50, cash_needed=3000)
    assert tickers(sales) == [("LOSE", "Sell if below"), ("DOWN", "Raise cash"), ("WIN", "Sell if above")]
    assert [s["shares"] for s in sales] == [10, 10, 7]
    assert summary["proceeds"] == 3050


def test_shortfall_when_portfolio_is_too_small():
    sales, summary = sell_suggestions(HOLDINGS, loss_pct=None, gain_pct=None, cash_needed=10000)
    assert len(sales) == 4
    assert summary["proceeds"] == 4660
    assert summary["shortfall"] == 5340


def test_csv():
    sales, _ = sell_suggestions(HOLDINGS, loss_pct=20, gain_pct=50)
    lines = suggestions_csv(sales).splitlines()
    assert lines[0] == ",".join(CSV_COLUMNS)
    assert lines[1] == "LOSE,LOSE Inc,Sell if below,10,70.00,700.00,-300.00,-30.00%"
    assert len(lines) == 3

def test_cash_need_caps_the_list():
    # $300 needed: 5 shares of LOSE ($350) is enough, so nothing else is sold
    sales, summary = sell_suggestions(HOLDINGS, loss_pct=20, gain_pct=50, cash_needed=300)
    assert tickers(sales) == [("LOSE", "Sell if below")]
    assert sales[0]["shares"] == 5
    assert summary["proceeds"] == 350


def test_sell_alerts():
    holdings, _ = build_portfolio([
        row("LOSE", 10, 100, 70, below=20),             # -30%, past its -20% limit
        row("DOWN", 10, 100, 95, below=20),             # -5%, not past it yet
        row("WIN", 10, 100, 200, below=20, above=50),   # +100%, past its +50% limit
        row("FLAT", 10, 100, 101),                      # no limits, so never an alert
    ])
    alerts = sell_alerts(holdings)
    assert [(a["ticker"], a["rule"], a["limit"]) for a in alerts] == [
        ("LOSE", "Sell if below", -0.2),
        ("WIN", "Sell if above", 0.5),
    ]


def test_sell_alert_at_exactly_the_limit():
    holdings, _ = build_portfolio([row("EVEN", 10, 100, 80, below=20)])  # down exactly 20%
    assert [a["ticker"] for a in sell_alerts(holdings)] == ["EVEN"]
