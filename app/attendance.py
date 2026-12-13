from pandas import crosstab

def clean_netids(series):
    return series.astype(str).str.strip().str.lower()   # " ABC12 " -> "abc12"

def attendance_table(check_ins, members):
    """One row per member, one column per meeting (1 = present), plus a rate column."""
    df = check_ins.copy()
    df["netid"] = clean_netids(df["NetID"])
    df = df.drop_duplicates(subset=["netid", "meeting"])     # people who submit twice
    grid = crosstab(df["netid"], df["meeting"])
    roster = clean_netids(members["NetID"]).tolist()
    grid = grid.reindex(roster, fill_value=0)                # members who never came still show up
    grid["rate"] = grid.mean(axis=1) * 100
    return grid


from datetime import date, datetime, time, timedelta

FIRST_MEETING = date(2026, 9, 30)   # first Wednesday meeting of the semester
MEETING_COUNT = 12                  # one meeting a week
WINDOW_START = time(20, 0)          # 8:00 pm
WINDOW_END = time(21, 0)            # 9:00 pm


def meeting_dates(first=FIRST_MEETING, count=MEETING_COUNT):
    return [first + timedelta(weeks=i) for i in range(count)]


def clean_netid(value):
    return str(value).split("@")[0].strip().lower()


def parse_timestamp(value):
    try:
        return datetime.strptime(str(value).strip(), "%m/%d/%Y %H:%M:%S")
    except ValueError:
        return None


def _column(header, *words):
    for i, title in enumerate(header):
        if any(word in str(title).lower() for word in words):
            return i
    raise ValueError(f"No column matching {words} in {header}")


def parse_check_ins(rows, meetings=None):
    meetings = set(meetings or meeting_dates())
    parsed = {"check_ins": set(), "netids": set(), "rejected": []}
    if not rows:
        return parsed

    header, data = rows[0], rows[1:]
    time_col = _column(header, "timestamp")
    netid_col = _column(header, "netid")

    for row in data:
        row = list(row) + [""] * (len(header) - len(row))
        netid = clean_netid(row[netid_col])
        submitted = parse_timestamp(row[time_col])

        if not netid:
            reason = "No NetID"
        elif submitted is None:
            reason = "Unreadable timestamp"
        elif submitted.date() not in meetings:
            reason = "Not a meeting day"
        elif not WINDOW_START <= submitted.time() <= WINDOW_END:
            reason = "Outside 8–9 pm"
        else:
            parsed["check_ins"].add((netid, submitted.date()))
            parsed["netids"].add(netid)
            continue

        if netid:
            parsed["netids"].add(netid)
        parsed["rejected"].append({
            "netid": netid or "N/A",
            "timestamp": str(row[time_col]),
            "reason": reason,
        })
    return parsed


def build_attendance(parsed, meetings=None, today=None):
    today = today or date.today()
    held = [m for m in (meetings or meeting_dates()) if m <= today]
    check_ins = parsed["check_ins"]

    members = []
    for netid in sorted(parsed["netids"]):
        present = [(netid, m) in check_ins for m in held]  # one True/False per meeting
        attended = sum(present)
        members.append({
            "netid": netid,
            "attended": attended,
            "absences": len(held) - attended,
            "total": len(held),
            "rate": attended / len(held) if held else 0,
            "present": present,
        })

    by_meeting = []
    for m in held:
        here = sorted(netid for netid, day in check_ins if day == m)
        by_meeting.append({"date": m, "count": len(here), "netids": here})

    return {
        "meetings": held,
        "members": members,
        "by_meeting": by_meeting,
        "rejected": parsed["rejected"],
    }


def below_threshold(members, threshold_pct):
    limit = threshold_pct / 100
    return sorted((m for m in members if m["rate"] < limit), key=lambda m: m["rate"])
