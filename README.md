# Intro-Python-Final-Project

# GCI Dashboard

A Flask web app for **Georgetown Collegiate Investors (GCI)**. It brings the club's portfolio and attendance, which live in separate Google Sheets, into one place:

1. **Portfolio dashboard:** total value, cost basis, gain/loss and portfolio return, plus the top gainers and losers, alerts for holdings past their sell limits, and a sell suggestions list you can download as a CSV.
2. **Holdings list:** every stock with its price, gain/loss, weekly move, portfolio weight, P/E and a link to its Yahoo Finance news page. You can sort by any column and filter to big weekly movers.
3. **Attendance sheet (board only):** attendance by member and by meeting, attendance rate, a below-threshold filter, and a list of check-ins that didn't count.
4. **Add a holding (board only):** a form on the Admin page that adds a stock to the holdings sheet, with its sell limits and sector.

The app reads Google Sheets live on every page load. Any edit to the sheets shows up the next time someone opens or refreshes a page, and nobody has to re-enter data.

---

## Project structure

```
├── app/                      # plain Python logic (no Flask)
│   ├── sheets.py             # the only file that calls the Google Sheets API
│   ├── new_holding.py        # checks the add-a-holding form and builds the new sheet row
│   ├── portfolio.py          # gain/loss, return, weights, sorting, Yahoo links
│   ├── suggestions.py        # sell-limit alerts, sell suggestions and the CSV download
│   └── attendance.py         # meeting schedule, check-in rules, attendance rates
├── web_app/
│   ├── __init__.py           # create_app(): registers blueprints and template filters
│   ├── routes/               # one blueprint per page
│   │   ├── home_routes.py        # /            portfolio dashboard
│   │   ├── holdings_routes.py    # /holdings    holdings list
│   │   ├── attendance_routes.py  # /attendance  attendance (admin only)
│   │   └── admin_routes.py       # /admin       board sign-in, links to the sheets, add a holding
│   └── templates/            # Jinja + Bootstrap 5 pages
├── test/                     # pytest tests (fake data, never call Google)
├── conftest.py               # lets pytest import app/ and web_app/
├── requirements.txt
└── .github/workflows/python-app.yml   # GitHub Actions: lint and test on every push
```

---

## Setup

### 1. Clone and install

You will need Anaconda installed to continue.

```bash
git clone https://github.com/mbz19/Intro-Python-Final-Project.git
cd Intro-Python-Final-Project
conda create -n gci-env python=3.11 # Only needs to be done the first time you run the program.
conda activate gci-env
pip install -r requirements.txt
```

Run `conda activate gci-env` again each time you open a new terminal.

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
GOOGLE_CREDENTIALS_FILE=google-credentials.json
```

`GOOGLE_CREDENTIALS_FILE` is only needed for adding holdings (step 6). It defaults to `google-credentials.json`.

The sheet ID and gid both come from the sheet's URL:
`https://docs.google.com/spreadsheets/d/`**`SHEET_ID`**`/edit#gid=`**`GID`**

`.env` is in `.gitignore`. **Never commit it.**

### 5. Check the connection

```bash
python -m app.sheets
```

This prints the first few rows of each sheet. If you get an error, check the key, the sheet IDs and the sharing settings.

### 6. Let the app add holdings (service account)

The API key can only read, so adding a holding from the Admin page uses a **service account**: a Google account for the app itself.

1. In the same Google Cloud project, go to **IAM & Admin → Service Accounts → Create service account**. Give it a name like `gci-dashboard` and skip the optional steps.
2. Open the new account, go to **Keys → Add key → Create new key → JSON**. A `.json` file downloads.
3. Rename it `google-credentials.json` and move it into the project root. It's in `.gitignore`. **Never commit it**: anyone with this file can edit the sheet.
4. Copy the service account's email (it ends in `.iam.gserviceaccount.com`). In the holdings sheet, click **Share** and add that email as an **Editor**.
5. In row 9 of the holdings tab, type the headers `Sell below`, `Sell above` and `Sector` in columns M, N and O.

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
| Add a holding | `/admin/holdings/new` | Board (admin key) |

---

## How the data is read

### Holdings sheet
- Reads the portfolio tab from **row 10 down, columns B to O**: Company Name, Symbol, Qty, Cost/share, Cost, Price, Mkt value, Total % Change, Weekly % Change, Gain, P/E, Sell below, Sell above, Sector.
- The sector (column O) is one of the sector tab codes: HC, E&R, IND, TMT, PNR, C&R or FIG. The Holdings page shows it and can sort by it.
- Skips blank rows and total rows.
- Recalculates cost, market value, gain and return from **Qty, Cost/share and Price**.
- Turns symbols into Yahoo tickers, for example `NASDAQ:AAPL → AAPL` and `NYSE:BRK.B → BRK-B`.

### Sell limits (columns M and N)
When you add a holding to the sheet, you can give it its own sell limits:

| Column | Header | What to type | Meaning |
|---|---|---|---|
| M | Sell below | `20` | Alert once the stock is **down 20% or more** from its cost/share |
| N | Sell above | `50` | Alert once the stock is **up 50% or more** from its cost/share |

- Type plain numbers: `20`, not `20%`. Google Sheets saves `20%` as 0.2, which the app would read as a 0.2% limit. The alert shows the limit it used, so a wrong one is easy to spot.
- Leave a cell blank for no alert on that side.
- Holdings past a limit are listed in a yellow box at the top of the dashboard, with the limit that was crossed.

### Adding a holding (Admin page)
**Add a holding** asks for the symbol (like `NASDAQ:NVDA`), shares, cost per share, the two sell limits and the sector. The app then:
- refuses a stock that's already in the portfolio
- inserts the new row in A–Z order among the stocks, so the sheet's own totals (like `=SUM(H10:H62)`) include it
- writes the same formulas as the other rows: `GOOGLEFINANCE` for the name, price, weekly change and P/E, and the math for cost, value, return and gain

The new holding appears on the dashboard once Google Finance has loaded its price, usually within a few seconds. To change or remove a holding, edit the sheet.

### Sell suggestions (dashboard)
Below the gainers and losers, **Sell if below** and **Sell if above** apply one limit to every holding at once, for trying out "what if" numbers. Add a **Cash needed** amount to get a list that raises it, selling losing stocks first, and **Download CSV** to save the list. These boxes don't change the per-holding limits in the sheet.

### Attendance (Google Form responses)
A check-in **counts** only when all of these are true:
- It has a NetID. Anything after `@` is dropped, so `abc12@georgetown.edu` counts as `abc12`.
- It was submitted on a **meeting Wednesday**. 16 weekly meetings are starting **9/30/2026**.
- It was submitted between **8:00 and 9:00 pm**.

Double submissions count once. Attendance rates use only the meetings held so far. Submissions that don't count are listed on the attendance page with the reason.

To change the schedule, edit the constants at the top of `app/attendance.py`:

```python
FIRST_MEETING = date(2026, 9, 30)
MEETING_COUNT = 16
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
- adding a holding: the form checks, where the new row goes, its formulas, and the Admin page (with a fake sheet, so nothing real is written)
- the Flask app: every page loads, the admin lock works and a wrong key is rejected

**GitHub Actions** runs flake8 and pytest on every push and pull request to `main`. The badge at the top of this README shows the latest result.

---

## Known limitations

- **Board edits:** The app can add holdings, but changing or removing one still happens in the Google Sheet. The Admin page links to it.
- **Sector tabs:** A holding added from the app gets its sector in column O of the portfolio tab, but isn't copied into that sector's tab (HC, TMT, ...), so the Sector Breakdown tab doesn't include it until someone adds it there.
- **Never-checked-in members:** Members who never submitted the form don't appear in attendance. 
- **Price delay:** Prices come from `GOOGLEFINANCE` in the sheet and may be delayed up to 20 minutes.

## Out of scope (this version)

- Sector breakdowns (the HC, E&R, IND, TMT, PNR, C&R and FIG tabs)
- Multi-year performance history and alumni attendance
- Sending emails or notifications
- Any automatic action on low attendance (that stays with the board)

---

## Authors

Julian and Merik, Intro to Python final project
