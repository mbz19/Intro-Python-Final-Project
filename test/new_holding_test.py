import pytest

from app.new_holding import read_form, insert_row_number, sheet_row
from app.sheets import add_holding

FORM = {
    "symbol": " nasdaq:nvda ",
    "name": "",
    "qty": "5",
    "cost_per_share": "120.50",
    "sell_below": "20",
    "sell_above": "",
    "sector": "TMT",
}

# column C of the sheet from row 10 down: A-Z stocks, then ETFs, then a blank row and the end marker
SYMBOLS = ["NASDAQ:AAPL", "NYSE:CVS", "NASDAQ:META", "NYSE:ZTS", "NYSEARCA:GLD", "", "***END OF FILE***"]


class FakeTab:
    """Stands in for the Google Sheets tab, so the tests never write to the real sheet."""

    def __init__(self, symbols):
        self.column_c = ["", "", "", "", "", "", "", "", "Symbol"] + symbols  # rows 1-9 are the title and header
        self.inserted = []

    def col_values(self, col):
        assert col == 3
        return self.column_c

    def insert_row(self, values, index, value_input_option, inherit_from_before):
        self.inserted.append((index, values, value_input_option))


def test_read_form():
    holding, errors = read_form(FORM)
    assert errors == []
    assert holding["symbol"] == "NASDAQ:NVDA"
    assert holding["qty"] == 5
    assert holding["cost_per_share"] == 120.5
    assert holding["sell_below"] == 20
    assert holding["sell_above"] is None
    assert holding["sector"] == "TMT"


@pytest.mark.parametrize("field, value, message", [
    ("symbol", "", "Enter a symbol"),
    ("symbol", "=IMPORTXML(1)", "A symbol can only have"),
    ("name", "=HYPERLINK(1)", "can't start with ="),
    ("qty", "0", "Shares must be"),
    ("cost_per_share", "abc", "Cost per share must be"),
    ("sector", "XYZ", "Pick a sector"),
])
def test_read_form_errors(field, value, message):
    _, errors = read_form({**FORM, field: value})
    assert len(errors) == 1
    assert message in errors[0]


@pytest.mark.parametrize("symbol, row", [
    ("NASDAQ:AMZN", 11),   # between AAPL (row 10) and CVS (row 11)
    ("NASDAQ:NVDA", 13),   # after META, before ZTS
    ("NYSE:ZZZZ", 14),     # after ZTS, above the ETFs
    ("NASDAQ:AAL", 11),    # before AAPL, but row 10 would fall outside the sheet's totals
])

def test_insert_row_number_keeps_a_to_z(symbol, row):
    assert insert_row_number(SYMBOLS, symbol) == row


def test_insert_row_number_refuses_a_stock_already_held():
    with pytest.raises(ValueError, match="already in the portfolio"):
        insert_row_number(SYMBOLS, "NYSE:META")  # same ticker as NASDAQ:META


def test_sheet_row():
    holding, _ = read_form(FORM)
    cells = sheet_row(42, holding)
    assert len(cells) == 15  # columns A to O
    assert cells[1] == '=IFERROR(GOOGLEFINANCE(C42,"name"),"Not Available")'  # blank name: Google fills it in
    assert cells[2:5] == ["NASDAQ:NVDA", 5, 120.5]
    assert cells[5] == "=D42*E42"
    assert 'GOOGLEFINANCE(C42,"price")' in cells[6]
    assert cells[12:15] == [20, "", "TMT"]  # sell below, sell above (blank), sector


def test_add_holding_inserts_the_row():
    tab = FakeTab(SYMBOLS)
    holding, _ = read_form(FORM)
    assert add_holding(holding, tab) == 13
    index, values, option = tab.inserted[0]
    assert index == 13
    assert values[2] == "NASDAQ:NVDA"
    assert option == "USER_ENTERED"  # so the sheet runs the formulas
