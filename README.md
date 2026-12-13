# Intro-Python-Final-Project

# GCI Dashboard

[![Python application](https://github.com/mbz19/Intro-Python-Final-Project/actions/workflows/python-app.yml/badge.svg)](https://github.com/mbz19/Intro-Python-Final-Project/actions/workflows/python-app.yml)

A Flask web app for **Georgetown Collegiate Investors (GCI)**. It brings the club's portfolio and attendance, which live in separate Google Sheets, into one place:

1. **Portfolio dashboard:** total value, cost basis, gain/loss and portfolio return, plus the top gainers and losers.
2. **Holdings list:** every stock with its price, gain/loss, weekly move, portfolio weight, P/E and a link to its Yahoo Finance news page. You can sort by any column and filter to big weekly movers.
3. **Attendance sheet (board only):** attendance by member and by meeting, attendance rate, a below-threshold filter, and a list of check-ins that didn't count.

The app reads Google Sheets live on every page load. Any edit to the sheets shows up the next time someone opens or refreshes a page, and nobody has to re-enter data.

---

## Project structure

```
├── app/                      # plain Python logic (no Flask)
│   ├── sheets.py             # the only file that calls the Google Sheets API
│   ├── portfolio.py          # gain/loss, return, weights, sorting, Yahoo links
│   └── attendance.py         # meeting schedule, check-in rules, attendance rates
├── web_app/
│   ├── __init__.py           # create_app(): registers blueprints and template filters
│   ├── routes/               # one blueprint per page
│   │   ├── home_routes.py        # /            portfolio dashboard
│   │   ├── holdings_routes.py    # /holdings    holdings list
│   │   ├── attendance_routes.py  # /attendance  attendance (admin only)
│   │   └── admin_routes.py       # /admin       board sign-in and links to the sheets
│   └── templates/            # Jinja + Bootstrap 5 pages
├── test/                     # pytest tests (fake data, never call Google)
├── conftest.py               # lets pytest import app/ and web_app/
├── requirements.txt
└── .github/workflows/python-app.yml   # GitHub Actions: lint and test on every push
```

---

## Setup

### 1. Clone and install

```bash
git clone https://github.com/mbz19/Intro-Python-Final-Project.git
cd Intro-Python-Final-Project
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Get a Google Sheets API key

1. In the [Google Cloud Console](https://console.cloud.google.com/), create a project and enable the **Google Sheets API**.
2. Go to **APIs & Services → Credentials → Create credentials → API key**.
3. Restrict the key to the **Google Sheets API** only.

### 3. Share the sheets

An API key can only read sheets shared as **Anyone with the link → Viewer**. Turn that on for both the holdings sheet and the attendance responses sheet.

### 4. Create a `.env` file in the project root

```
GOOGLE_SHEETS_API_KEY=your-api-key
HOLDINGS_SHEET_ID=the-id-from-the-holdings-sheet-url
HOLDINGS_GID=the-gid-from-the-holdings-sheet-url
ATTENDANCE_SHEET_ID=the-id-from-the-attendance-sheet-url
ATTENDANCE_GID=the-gid-from-the-attendance-sheet-url
ADMIN_KEY=a-password-for-board-members
SECRET_KEY=any-long-random-string
```

The sheet ID and gid both come from the sheet's URL:
`https://docs.google.com/spreadsheets/d/`**`SHEET_ID`**`/edit#gid=`**`GID`**

`.env` is in `.gitignore`. **Never commit it.**

### 5. Check the connection

```bash
python -m app.sheets
```

This prints the first few rows of each sheet. If you get an error, check the key, the sheet IDs and the sharing settings.

---

## Running the app

```bash
flask --app web_app run --debug
```

Open http://127.0.0.1:5000.

| Page | URL | Who can see it |
|---|---|---|
| Portfolio dashboard | `/` | Everyone |
| Holdings | `/holdings` | Everyone |
| Attendance | `/attendance` | Board (admin key) |
| Admin | `/admin` | Board (admin key) |

---

## How the data is read

### Holdings sheet
- Reads the portfolio tab from **row 10 down, columns B to L**: Company Name, Symbol, Qty, Cost/share, Cost, Price, Mkt value, Total % Change, Weekly % Change, Gain, P/E.
- Skips blank rows and total rows.
- Recalculates cost, market value, gain and return from **Qty, Cost/share and Price**.
- Turns symbols into Yahoo tickers, for example `NASDAQ:AAPL → AAPL` and `NYSE:BRK.B → BRK-B`.

### Attendance (Google Form responses)
A check-in **counts** only when all of these are true:
- It has a NetID. Anything after `@` is dropped, so `abc12@georgetown.edu` counts as `abc12`.
- It was submitted on a **meeting Wednesday**. There are 12 weekly meetings starting **9/30/2026**.
- It was submitted between **8:00 and 9:00 pm**.

Double submissions count once. Attendance rates use only the meetings held so far. Submissions that don't count are listed on the attendance page with the reason.

To change the schedule, edit the constants at the top of `app/attendance.py`:

```python
FIRST_MEETING = date(2026, 9, 30)
MEETING_COUNT = 12
WINDOW_START = time(20, 0)
WINDOW_END = time(21, 0)
```

Form timestamps use the spreadsheet's time zone. Set it to Eastern under **File → Settings** in the responses sheet.

---

## Testing

```bash
python -m pytest
```

The tests use fake rows and stub out the Google calls, so they need no API key or internet. They cover:
- the portfolio calculations: parsing, totals, weights, sorting and big movers
- the attendance rules: meeting dates, the 8–9 pm window, duplicates and rates
- the Flask app: every page loads, the admin lock works and a wrong key is rejected

**GitHub Actions** runs flake8 and pytest on every push and pull request to `main`. The badge at the top of this README shows the latest result.

---

## Known limitations

- **Board edits:** An API key can only *read* sheets, so board members edit holdings in the Google Sheet. The Admin page links to it. Editing from the app would need a Google service account.
- **Never-checked-in members:** Members who never submitted the form don't appear in attendance. A roster tab would fix this.
- **Price delay:** Prices come from `GOOGLEFINANCE` in the sheet and may be delayed up to 20 minutes.

## Out of scope (this version)

- Sector breakdowns (the HC, E&R, IND, TMT, PNR, C&R and FIG tabs)
- Multi-year performance history and alumni attendance
- Sending emails or notifications
- Any automatic action on low attendance (that stays with the board)

---

## Authors

Julian and Merik, Intro to Python final project