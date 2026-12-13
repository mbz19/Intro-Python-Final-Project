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