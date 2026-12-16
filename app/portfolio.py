# app/portfolio.py

import math

SORT_KEYS = {
    "name": "name",
    "symbol": "ticker",  
    "qty": "qty",
    "cost": "cost_per_share",
    "price": "price",
    "value": "market_value",
    "gain": "gain",
    "return": "return_pct",
    "weekly": "weekly_pct",
    "weight": "weight",
    "pe": "pe",
    "sector": "sector",
}


def to_number(value):
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        text = str(value).replace("$", "").replace(",", "").replace("%", "").strip()
        if text.startswith("(") and text.endswith(")"):
            text = "-" + text[1:-1]
        try:
            number = float(text)
        except ValueError:
            return None
    return number if math.isfinite(number) else None

def to_usd(value):
    if value is None:
        return "—"
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.2f}"


def to_pct(fraction):
    if fraction is None:
        return "—"
    return f"{fraction * 100:.2f}%"


def yahoo_ticker(symbol):
    return symbol.split(":")[-1].strip().replace(".", "-")


def yahoo_link(symbol):
    return f"https://finance.yahoo.com/quote/{yahoo_ticker(symbol)}/news"


def to_limit(value):
    """A sell limit typed in the sheet, as a percent: 20 means 20%. Blank -> None. -20 counts the same as 20."""
    number = to_number(value)
    return abs(number) if number is not None else None


def parse_holding(row):
    row = list(row) + [""] * (14 - len(row))  # the API drops empty cells at the end of a row
    (name, symbol, qty, cost_per_share, _cost, price, _mkt, _total_pct, weekly_pct, _gain, pe,
     sell_below, sell_above, sector) = row[:14]

    symbol = str(symbol).strip()
    qty = to_number(qty)
    cost_per_share = to_number(cost_per_share)
    price = to_number(price)
    if not symbol or qty is None or cost_per_share is None or price is None:
        return None

    cost = qty * cost_per_share
    market_value = qty * price
    gain = market_value - cost
    return {
        "name": str(name).strip(),
        "symbol": symbol,
        "ticker": yahoo_ticker(symbol),
        "yahoo_url": yahoo_link(symbol),
        "qty": qty,
        "cost_per_share": cost_per_share,
        "price": price,
        "cost": cost,
        "market_value": market_value,
        "gain": gain,
        "return_pct": gain / cost if cost else None,
        "weekly_pct": to_number(weekly_pct),
        "pe": to_number(pe),
        "sell_below": to_limit(sell_below),  # column M: 20 means "sell if it falls 20% below cost"
        "sell_above": to_limit(sell_above),  # column N: 50 means "sell if it rises 50% above cost"
        "sector": str(sector).strip() or None,  # column O: HC, TMT, ... (blank sorts last)
        "weight": None,  # set in build_portfolio
    }


def build_portfolio(rows):
    holdings = [h for h in (parse_holding(row) for row in rows) if h]
    total_cost = sum(h["cost"] for h in holdings)
    total_value = sum(h["market_value"] for h in holdings)
    for h in holdings:
        h["weight"] = h["market_value"] / total_value if total_value else None

    total_gain = total_value - total_cost
    summary = {
        "count": len(holdings),
        "total_cost": total_cost,
        "total_value": total_value,
        "total_gain": total_gain,
        "total_return": total_gain / total_cost if total_cost else None,
        "winners": sum(1 for h in holdings if h["gain"] > 0),
        "losers": sum(1 for h in holdings if h["gain"] < 0),
    }
    return holdings, summary


def sort_holdings(holdings, sort_by="value", descending=True):
    key = SORT_KEYS.get(sort_by, "market_value")
    present = [h for h in holdings if h[key] is not None]
    missing = [h for h in holdings if h[key] is None]
    def sort_value(h):
        value = h[key]
        return value.lower() if isinstance(value, str) else value  # "apple" and "Apple" sort together
    return sorted(present, key=sort_value, reverse=descending) + missing

def big_movers(holdings, threshold_pct):
    limit = threshold_pct / 100
    return [h for h in holdings if h["weekly_pct"] is not None and abs(h["weekly_pct"]) >= limit]