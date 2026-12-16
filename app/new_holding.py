# app/new_holding.py
# Turns the board's "add a holding" form into a row for the holdings sheet. No Google calls here:
# app/sheets.py does the writing.

from app.portfolio import to_number, to_limit, yahoo_ticker

FIRST_ROW = 10  # holdings start on row 10 of the sheet

# the sector tabs in GCI Positions (Live)
SECTORS = {
    "HC": "Healthcare",
    "E&R": "Economics and Risk",
    "IND": "Industrials",
    "TMT": "Technology, Media, and Telecom",
    "PNR": "Power & Natural Resources",
    "C&R": "Consumer & Retail",
    "FIG": "Financial Institutions Group",
}


def read_form(form):
    """Checks the add-a-holding form. Returns (holding, errors); errors is empty when it's fine."""
    holding = {
        "symbol": form.get("symbol", "").strip().upper(),
        "name": form.get("name", "").strip(),
        "qty": to_number(form.get("qty", "")),
        "cost_per_share": to_number(form.get("cost_per_share", "")),
        "sell_below": to_limit(form.get("sell_below", "")),
        "sell_above": to_limit(form.get("sell_above", "")),
        "sector": form.get("sector", ""),
    }

    errors = []
    if not holding["symbol"]:
        errors.append("Enter a symbol, like NASDAQ:NVDA.")
    elif not all(ch.isalnum() or ch in ".:-" for ch in holding["symbol"]):
        errors.append("A symbol can only have letters, numbers, dots, dashes and one colon, like NYSE:BRK.B.")
    if holding["name"][:1] in ("=", "+", "-", "@"):
        errors.append("The company name can't start with =, +, - or @ (the sheet would read it as a formula).")
    if holding["qty"] is None or holding["qty"] <= 0:
        errors.append("Shares must be a number above 0.")
    if holding["cost_per_share"] is None or holding["cost_per_share"] <= 0:
        errors.append("Cost per share must be a number above 0.")
    if holding["sector"] and holding["sector"] not in SECTORS:
        errors.append("Pick a sector from the list.")
    return holding, errors


def insert_row_number(symbols, new_symbol):
    """The sheet row for a new holding: in A-Z order among the stocks at the top of the list.

    symbols is column C from row 10 down. Inserting inside the list, not under it, keeps the
    sheet's own totals (like =SUM(H10:H62)) counting the new row.
    Raises ValueError if the stock is already in the portfolio.
    """
    new_ticker = yahoo_ticker(new_symbol)
    if new_ticker in [yahoo_ticker(str(symbol)) for symbol in symbols]:
        raise ValueError(f"{new_ticker} is already in the portfolio. Change its row in the sheet instead.")

    previous = ""
    for i, symbol in enumerate(symbols):
        ticker = yahoo_ticker(str(symbol))
        # stop at a blank row, where the A-Z stocks end (the ETFs under them start over at GLD),
        # or at the first ticker that comes after the new one
        if not ticker or ticker < previous or ticker > new_ticker:
            return FIRST_ROW + i
        previous = ticker
    return FIRST_ROW + len(symbols)


def blank_if_none(value):
    return "" if value is None else value


def sheet_row(n, holding):
    """Cells A to O for row n, with the same formulas as the rows already in the sheet."""
    week_ago_price = f'INDEX(GOOGLEFINANCE(C{n},"price",TODAY()-7),2,2)'
    return [
        "",                                                                           # A: empty
        holding["name"] or f'=IFERROR(GOOGLEFINANCE(C{n},"name"),"Not Available")',   # B: company name
        holding["symbol"],                                                            # C: symbol
        holding["qty"],                                                               # D: qty
        holding["cost_per_share"],                                                    # E: cost/share
        f"=D{n}*E{n}",                                                                # F: cost
        f'=IFERROR(GOOGLEFINANCE(C{n},"price"),"Not Available")',                     # G: price
        f"=G{n}*D{n}",                                                                # H: market value
        f"=G{n}/E{n}-1",                                                              # I: total % change
        f'=IFERROR((G{n}-{week_ago_price})/{week_ago_price},"Not Available")',        # J: weekly % change
        f"=H{n}-F{n}",                                                                # K: gain
        f'=IFERROR(GOOGLEFINANCE(C{n},"pe"),"Not Available")',                        # L: P/E
        blank_if_none(holding["sell_below"]),                                         # M: sell below (%)
        blank_if_none(holding["sell_above"]),                                         # N: sell above (%)
        holding["sector"],                                                            # O: sector
    ]
