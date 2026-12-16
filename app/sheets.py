# app/sheets.py

import os
from urllib.parse import quote

import gspread
import requests
from dotenv import load_dotenv

from app.new_holding import FIRST_ROW, insert_row_number, sheet_row

load_dotenv()

API_KEY = os.getenv("GOOGLE_SHEETS_API_KEY")
HOLDINGS_SHEET_ID = os.getenv("HOLDINGS_SHEET_ID")
HOLDINGS_GID = os.getenv("HOLDINGS_GID")
ATTENDANCE_SHEET_ID = os.getenv("ATTENDANCE_SHEET_ID")
ATTENDANCE_GID = os.getenv("ATTENDANCE_GID")
# the service account's key file; the API key can only read, this can also write
CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "google-credentials.json")

BASE_URL = "https://sheets.googleapis.com/v4/spreadsheets"


def _get_json(url, params):
    try:
        response = requests.get(url, params=params, timeout=10)
    except requests.RequestException:
        # the error text includes the URL, and the URL includes the API key
        raise RuntimeError("Could not reach Google Sheets. Check the internet connection.") from None
    if not response.ok:
        try:
            message = response.json()["error"]["message"]
        except (ValueError, KeyError):
            message = response.reason
        raise RuntimeError(f"Google Sheets error {response.status_code}: {message}")
    return response.json()


def get_tab_name(sheet_id, gid):
    data = _get_json(
        f"{BASE_URL}/{sheet_id}",
        {"key": API_KEY, "fields": "sheets.properties(sheetId,title)"},
    )
    for sheet in data["sheets"]:
        if str(sheet["properties"]["sheetId"]) == str(gid):
            return sheet["properties"]["title"]
    raise RuntimeError(f"No tab with gid {gid} in that spreadsheet")


def get_values(sheet_id, cell_range):
    data = _get_json(
        f"{BASE_URL}/{sheet_id}/values/{quote(cell_range, safe='')}",
        {
            "key": API_KEY,
            "valueRenderOption": "UNFORMATTED_VALUE",    # 1394.72 instead of "$1,394.72"
            "dateTimeRenderOption": "FORMATTED_STRING",  # "11/29/2026" instead of a serial number
        },
    )
    return data.get("values", [])


def get_holdings_rows():
    tab = get_tab_name(HOLDINGS_SHEET_ID, HOLDINGS_GID)
    # B to L: the holding, M and N: its sell limits, O: its sector
    return get_values(HOLDINGS_SHEET_ID, f"'{tab}'!B10:O")


def get_attendance_rows():
    tab = get_tab_name(ATTENDANCE_SHEET_ID, ATTENDANCE_GID)
    return get_values(ATTENDANCE_SHEET_ID, f"'{tab}'!A:Z")


def open_holdings_tab():
    """Opens the holdings tab with the service account, so the app can write to it."""
    client = gspread.service_account(
        filename=CREDENTIALS_FILE,
        scopes=["https://www.googleapis.com/auth/spreadsheets"],  # sheets only, not the rest of Drive
    )
    return client.open_by_key(HOLDINGS_SHEET_ID).get_worksheet_by_id(int(HOLDINGS_GID))


def add_holding(holding, tab=None):
    """Inserts a new holding (from new_holding.read_form) into the sheet. Returns its row number.

    Tests pass in a fake tab, so they never write to the real sheet.
    """
    if tab is None:
        tab = open_holdings_tab()
    symbols = tab.col_values(3)[FIRST_ROW - 1:]  # column C, from row 10 down
    row_number = insert_row_number(symbols, holding["symbol"])
    tab.insert_row(
        sheet_row(row_number, holding),
        index=row_number,
        value_input_option="USER_ENTERED",  # so the formulas work, as if typed into the sheet
        inherit_from_before=True,           # copy the $ and % formatting from the row above
    )
    return row_number


def sheet_url(sheet_id, gid):
    return f"https://docs.google.com/spreadsheets/d/{sheet_id}/edit#gid={gid}"


if __name__ == "__main__":
    for row in get_holdings_rows()[:3]:
        print(row)
    print("---")
    for row in get_attendance_rows()[:3]:
        print(row)