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


def sell_suggestions(holdings, loss_pct=DEFAULT_LOSS_PCT, gain_pct=DEFAULT_GAIN_PCT, cash_needed=None):
    """Returns (sales, summary).

    loss_pct and gain_pct are percents, like 20 for 20%. None turns that rule off.
    1. Stop-loss: sell the whole position if its return is down loss_pct or more.
    2. Take profit: sell the whole position if its return is up gain_pct or more.
    3. Raise cash: if those sales don't cover cash_needed, sell the other holdings,
       lowest gain first, in whole shares, until they do.
    """
    sales, others = [], []
    for h in holdings:
        r = h["return_pct"]
        if r is not None and loss_pct is not None and r <= -loss_pct / 100:
            sales.append(_sale(h, h["qty"], STOP_LOSS))
        elif r is not None and gain_pct is not None and r >= gain_pct / 100:
            sales.append(_sale(h, h["qty"], TAKE_PROFIT))
        else:
            others.append(h)

    cash_needed = cash_needed or 0
    still_needed = cash_needed - sum(s["proceeds"] for s in sales)
    for h in sorted(others, key=lambda h: h["gain"]):  # lowest gain first
        if still_needed <= 0:
            break
        if h["price"] <= 0:
            continue
        shares = min(h["qty"], math.ceil(still_needed / h["price"]))
        sales.append(_sale(h, shares, RAISE_CASH))
        still_needed -= shares * h["price"]

    sales.sort(key=lambda s: s["gain"])  # losses first, biggest loss at the top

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