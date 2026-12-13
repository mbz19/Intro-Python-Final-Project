# web_app/routes/attendance_routes.py

from flask import Blueprint, render_template, request, flash

from app.sheets import get_attendance_rows
from app.attendance import parse_check_ins, build_attendance, below_threshold
from web_app.routes.admin_routes import admin_required

attendance_routes = Blueprint("attendance_routes", __name__)


@attendance_routes.route("/attendance")
@admin_required
def attendance():
    below = request.args.get("below", type=float)  # ?below=75 → members under 75%

    try:
        data = build_attendance(parse_check_ins(get_attendance_rows()))
    except Exception as err:
        flash(f"Couldn't load attendance: {err}", "danger")
        data = build_attendance(parse_check_ins([]))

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
    )