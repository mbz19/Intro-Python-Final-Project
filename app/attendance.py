# app/attendance.py

from datetime import date, datetime, time, timedelta

FIRST_MEETING = date(2026, 9, 30)   # default start date: first Wednesday meeting of the semester
MEETING_COUNT = 12                  # default length: 12 weekly meetings
MEETING_WEEKDAY = 2                 # Monday is 0, so Wednesday (when we meet) is 2
WINDOW_START = time(20, 0)          # 8:00 pm, start of meetings
WINDOW_END = time(21, 0)            # 9:00 pm, end of meetings


def meeting_dates(first=FIRST_MEETING, count=MEETING_COUNT):
    return [first + timedelta(weeks=i) for i in range(count)]


def default_end(start):
    """With no end date picked, analyze one semester (12 meetings) from the start date."""
    return start + timedelta(weeks=MEETING_COUNT - 1)


def meetings_between(start, end):
    """Every meeting day (Wednesday) from start to end, both included."""
    first = start + timedelta(days=(MEETING_WEEKDAY - start.weekday()) % 7)
    meetings = []
    while first <= end:
        meetings.append(first)
        first += timedelta(weeks=1)
    return meetings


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
    """Submissions outside the first-to-last meeting dates are skipped, not listed as rejected."""
    meetings = set(meeting_dates() if meetings is None else meetings)
    parsed = {"check_ins": set(), "netids": set(), "rejected": []}
    if not rows or not meetings:
        return parsed

    first, last = min(meetings), max(meetings)
    header, data = rows[0], rows[1:]
    time_col = _column(header, "timestamp")
    netid_col = _column(header, "netid")

    for row in data:
        row = list(row) + [""] * (len(header) - len(row))
        netid = clean_netid(row[netid_col])
        submitted = parse_timestamp(row[time_col])

        if submitted is not None and not first <= submitted.date() <= last:
            continue  # continues if outside the dates being analyzed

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
    held = [m for m in (meeting_dates() if meetings is None else meetings) if m <= today]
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