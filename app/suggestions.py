# app/suggestions.py
# Sell suggestions for the dashboard. Plain math on the holdings from build_portfolio.

import csv
import io
import math

DEFAULT_LOSS_PCT = 20   # suggest selling a stock that is down 20% or more
DEFAULT_GAIN_PCT = 50   # suggest taking profit on a stock that is up 50% or more

STOP_LOSS = "Stop-loss"
TAKE_PROFIT = "Take profit"
RAISE_CASH = "Raise cash"

CSV_COLUMNS = [
    "Ticker", "Company", "Reason", "Shares to sell", "Price",
    "Proceeds", "Realized gain/loss", "Return",
]


def _sale(h, shares, reason):
    return {
        "ticker": h["ticker"],
        "name": h["name"],
        "yahoo_url": h["yahoo_url"],
        "reason": reason,
        "shares": shares,
        "price": h["price"],
        "proceeds": shares * h["price"],
        "gain": shares * (h["price"] - h["cost_per_share"]),
        "return_pct": h["return_pct"],
    }


def _priority(h, loss_pct, gain_pct):
    """Which holdings sell first (lower number first) and why."""
    r = h["return_pct"]
    if r is not None and loss_pct is not None and r <= -loss_pct / 100:
        return 0, STOP_LOSS
    if h["gain"] < 0:
        return 1, RAISE_CASH      # other losing stocks
    if r is not None and gain_pct is not None and r >= gain_pct / 100:
        return 2, TAKE_PROFIT
    return 3, RAISE_CASH          # other winning stocks


def sell_suggestions(holdings, loss_pct=DEFAULT_LOSS_PCT, gain_pct=DEFAULT_GAIN_PCT, cash_needed=None):
    """Returns (sales, summary).

    loss_pct and gain_pct are percents, like 20 for 20%. None turns that rule off.
    No cash_needed: sell every stop-loss stock (down loss_pct or more) and every
    take-profit stock (up gain_pct or more), whole positions.
    With cash_needed: sell in this order and stop once the cash is raised:
    stop-loss stocks, other losing stocks, take-profit stocks, other winning stocks,
    lowest gain first within each group, in whole shares.
    """
    cash_needed = cash_needed or 0
    ranked = sorted(holdings, key=lambda h: (_priority(h, loss_pct, gain_pct)[0], h["gain"]))

    sales = []
    still_needed = cash_needed
    for h in ranked:
        _, reason = _priority(h, loss_pct, gain_pct)
        if cash_needed:
            if still_needed <= 0:
                break
            if h["price"] <= 0:
                continue
            shares = min(h["qty"], math.ceil(still_needed / h["price"]))
        elif reason == RAISE_CASH:
            continue              # no cash goal, so only the two rules sell
        else:
            shares = h["qty"]
        sales.append(_sale(h, shares, reason))
        still_needed -= shares * h["price"]

    proceeds = sum(s["proceeds"] for s in sales)

    summary = {
        "count": len(sales),
        "proceeds": proceeds,
        "realized_gain": sum(s["gain"] for s in sales),
        "cash_needed": cash_needed,
        "shortfall": max(cash_needed - proceeds, 0),
    }
    return sales, summary


def suggestions_csv(sales):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(CSV_COLUMNS)
    for s in sales:
        writer.writerow([
            s["ticker"],
            s["name"],
            s["reason"],
            f"{s['shares']:g}",
            f"{s['price']:.2f}",
            f"{s['proceeds']:.2f}",
            f"{s['gain']:.2f}",
            "" if s["return_pct"] is None else f"{s['return_pct'] * 100:.2f}%",
        ])
    return out.getvalue()