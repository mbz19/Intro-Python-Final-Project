# web_app/routes/attendance_routes.py

from datetime import date

from flask import Blueprint, render_template, request, flash

from app.sheets import get_attendance_rows
from app.attendance import (
    FIRST_MEETING, default_end, meetings_between,
    parse_check_ins, build_attendance, below_threshold,
)
from web_app.routes.admin_routes import admin_required

attendance_routes = Blueprint("attendance_routes", __name__)


def read_date(name, default):
    """Reads ?start=2026-10-07 style dates from the URL, falling back to default."""
    text = request.args.get(name, "").strip()
    if not text:
        return default
    try:
        return date.fromisoformat(text)
    except ValueError:
        flash(f"Could not read the {name} date \"{text}\", so {default:%m/%d/%Y} was used.", "warning")
        return default


@attendance_routes.route("/attendance")
@admin_required
def attendance():
    below = request.args.get("below", type=float)  # ?below=75 → members under 75%
    start = read_date("start", FIRST_MEETING)       # ?start=2026-10-07
    end = read_date("end", default_end(start))      # ?end=2026-12-16
    if end < start:
        flash("The end date was before the start date, so they were swapped.", "warning")
        start, end = end, start

    meetings = meetings_between(start, end)
    try:
        data = build_attendance(parse_check_ins(get_attendance_rows(), meetings), meetings)
    except Exception as err:
        flash(f"Couldn't load attendance: {err}", "danger")
        data = build_attendance(parse_check_ins([], meetings), meetings)

    members = data["members"]
    if below is not None:
        members = below_threshold(members, below)

    return render_template(
        "attendance.html",
        meetings=data["meetings"],
        members=members,
        by_meeting=data["by_meeting"],
        rejected=data["rejected"],
        below=below,
        start=start,
        end=end,
    )