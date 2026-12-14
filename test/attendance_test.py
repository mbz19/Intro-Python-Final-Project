from datetime import date

from app.attendance import (
    meeting_dates, meetings_between, default_end, clean_netid,
    parse_check_ins, build_attendance, below_threshold,
)

ROWS = [
    ["Timestamp", "Are you here?", "What day is today?", "NetID"],
    ["9/30/2026 20:05:00", "Yes", "9/30/2026", "ab123"],                 # counts
    ["9/30/2026 20:10:00", "Yes", "9/30/2026", "CD456@georgetown.edu"],  # counts as cd456
    ["10/7/2026 20:15:00", "Yes", "10/7/2026", "cd456"],                 # counts
    ["10/7/2026 20:16:00", "Yes", "10/7/2026", "cd456"],                 # double submit
    ["10/7/2026 21:30:00", "Yes", "10/7/2026", "ab123"],                 # after 9 pm
    ["10/8/2026 20:15:00", "Yes", "10/8/2026", "ef789"],                 # Thursday
    ["10/7/2026 20:20:00", "Yes", "10/7/2026", ""],                      # no NetID
]
TODAY = date(2026, 10, 7)  # two meetings held: 9/30 and 10/7


def test_meeting_dates():
    dates = meeting_dates()
    assert len(dates) == 12
    assert dates[0] == date(2026, 9, 30)
    assert dates[-1] == date(2026, 12, 16)
    assert all(d.weekday() == 2 for d in dates)  # all Wednesdays


def test_clean_netid():
    assert clean_netid(" MBZ19@georgetown.edu ") == "mbz19"


def test_parse_check_ins():
    parsed = parse_check_ins(ROWS)
    assert parsed["check_ins"] == {
        ("ab123", date(2026, 9, 30)),
        ("cd456", date(2026, 9, 30)),
        ("cd456", date(2026, 10, 7)),
    }
    assert parsed["netids"] == {"ab123", "cd456", "ef789"}
    assert [r["reason"] for r in parsed["rejected"]] == ["Outside 8–9 pm", "Not a meeting day", "No NetID"]


def test_build_attendance():
    data = build_attendance(parse_check_ins(ROWS), today=TODAY)
    assert data["meetings"] == [date(2026, 9, 30), date(2026, 10, 7)]
    members = {m["netid"]: m for m in data["members"]}
    assert members["cd456"]["rate"] == 1.0
    assert members["ab123"]["present"] == [True, False]
    assert members["ab123"]["absences"] == 1
    assert members["ef789"]["rate"] == 0
    assert data["by_meeting"][1]["count"] == 1


def test_below_threshold():
    data = build_attendance(parse_check_ins(ROWS), today=TODAY)
    assert [m["netid"] for m in below_threshold(data["members"], 75)] == ["ef789", "ab123"]



def test_meetings_between_starts_on_first_wednesday():
    assert meetings_between(date(2026, 9, 28), date(2026, 10, 14)) == [
        date(2026, 9, 30), date(2026, 10, 7), date(2026, 10, 14),
    ]

def test_default_end_is_twelve_meetings_later():
    assert default_end(date(2026, 9, 30)) == date(2026, 12, 16)


def test_start_date_limits_the_analysis():
    meetings = meetings_between(date(2026, 10, 7), date(2026, 10, 7))
    data = build_attendance(parse_check_ins(ROWS, meetings), meetings, today=TODAY)
    members = {m["netid"]: m for m in data["members"]}
    assert data["meetings"] == [date(2026, 10, 7)]
    assert members["cd456"]["rate"] == 1.0
    assert members["ab123"]["rate"] == 0     # only made it on 9/30, which is before the start
    assert "ef789" not in members             # only submitted on 10/8, after the end
    assert [r["reason"] for r in data["rejected"]] == ["Outside 8–9 pm", "No NetID"]