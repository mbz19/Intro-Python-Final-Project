import os
from dotenv import load_dotenv
import gspread
from pandas import DataFrame, concat

load_dotenv()

def get_spreadsheet():
    client = gspread.service_account(filename=os.getenv("GOOGLE_CREDENTIALS_FILE"))
    return client.open_by_key(os.getenv("GOOGLE_SHEET_ID"))

def fetch_members():
    return DataFrame(get_spreadsheet().worksheet("Members").get_all_records())

def fetch_check_ins():
    """Reads every form-response tab and stacks them into one DataFrame."""
    frames = []
    for tab in get_spreadsheet().worksheets():
        if tab.title == "Members":
            continue
        df = DataFrame(tab.get_all_records())
        df["meeting"] = tab.title
        frames.append(df)
    return concat(frames, ignore_index=True)

if __name__ == "__main__":
    print(fetch_members().head())
    print(fetch_check_ins().head())
# app/sheets.py
# The only file that talks to Google. Everything else gets plain lists of rows.

import os
from urllib.parse import quote

import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GOOGLE_SHEETS_API_KEY")
HOLDINGS_SHEET_ID = os.getenv("HOLDINGS_SHEET_ID")
HOLDINGS_GID = os.getenv("HOLDINGS_GID")
ATTENDANCE_SHEET_ID = os.getenv("ATTENDANCE_SHEET_ID")
ATTENDANCE_GID = os.getenv("ATTENDANCE_GID")

BASE_URL = "https://sheets.googleapis.com/v4/spreadsheets"


def _get_json(url, params):
    response = requests.get(url, params=params, timeout=10)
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
    return get_values(HOLDINGS_SHEET_ID, f"'{tab}'!B10:L")


def get_attendance_rows():
    """The whole form-responses tab, header row included."""
    tab = get_tab_name(ATTENDANCE_SHEET_ID, ATTENDANCE_GID)
    return get_values(ATTENDANCE_SHEET_ID, f"'{tab}'!A:Z")


def sheet_url(sheet_id, gid):
    return f"https://docs.google.com/spreadsheets/d/{sheet_id}/edit#gid={gid}"


if __name__ == "__main__":
    for row in get_holdings_rows()[:3]:
        print(row)
    print("---")
    for row in get_attendance_rows()[:3]:
        print(row)
