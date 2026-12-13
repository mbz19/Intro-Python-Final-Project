# conftest.py
# Its presence in the project root lets pytest import `app` and `web_app` from the test/ folder.
# The fixtures below make up holdings for the tests, so no real stocks are written into them.

import random

import pytest


@pytest.fixture
def stocks():
    """Made-up holdings in the sheet's column order: Name, Symbol, Qty, Cost/share, Cost, Price,
    Mkt value, Total % change, Weekly % change, Gain, P/E."""
    letters = "DBFACE"  # out of order, so the sorting tests have something to sort
    rng = random.Random(1)  # a fixed seed gives the same numbers on every run
    quantities = rng.sample(range(1, 50), len(letters))
    costs = rng.sample(range(20, 200), len(letters))
    prices = rng.sample(range(20, 200), len(letters))
    weekly_moves = rng.sample(range(-10, 11), len(letters))
    pe_ratios = rng.sample(range(5, 60), len(letters))

    rows = []
    for i, letter in enumerate(letters):
        exchange = "NYSE" if i % 2 else "NASDAQ"
        cost = quantities[i] * costs[i]
        value = quantities[i] * prices[i]
        rows.append([
            f"Company {i + 1}", f"{exchange}:TEST{letter}", quantities[i], costs[i], cost, prices[i],
            value, (value - cost) / cost, weekly_moves[i] / 100, value - cost, pe_ratios[i],
        ])
    rows[2][1] += ".B"             # a share class, like the .B in NYSE:XYZ.B
    rows[3][10] = "Not Available"  # what the sheet shows when a stock has no P/E
    return rows


@pytest.fixture
def sheet_rows(stocks):
    """The holdings plus the rows in the sheet that aren't holdings."""
    return stocks + [[], ["Total", "", "", "", sum(row[4] for row in stocks)]]