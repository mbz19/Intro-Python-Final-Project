# web_app/routes/admin_routes.py

import hmac
import os
from functools import wraps

from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from app.new_holding import read_form, SECTORS
from app.sheets import (
    add_holding, sheet_url, CREDENTIALS_FILE,
    HOLDINGS_SHEET_ID, HOLDINGS_GID, ATTENDANCE_SHEET_ID, ATTENDANCE_GID,
)

admin_routes = Blueprint("admin_routes", __name__)


def admin_required(view):
    """Put @admin_required under a route to make it board-only."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Board members only. Enter the admin key.", "warning")
            return redirect(url_for("admin_routes.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


@admin_routes.route("/admin/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        entered = request.form.get("admin_key", "")
        admin_key = os.getenv("ADMIN_KEY", "")
        if admin_key and hmac.compare_digest(entered.encode(), admin_key.encode()):
            session["is_admin"] = True
            flash("Signed in as board.", "success")
            next_page = request.args.get("next", "")
            if next_page.startswith("/") and not next_page.startswith("//"):
                return redirect(next_page)
            return redirect(url_for("admin_routes.admin_home"))
        flash("Wrong admin key.", "danger")
    return render_template("admin_login.html")


@admin_routes.route("/admin/logout")
def logout():
    session.pop("is_admin", None)
    flash("Signed out.", "info")
    return redirect(url_for("home_routes.dashboard"))


@admin_routes.route("/admin")
@admin_required
def admin_home():
    return render_template(
        "admin.html",
        holdings_sheet_url=sheet_url(HOLDINGS_SHEET_ID, HOLDINGS_GID),
        attendance_sheet_url=sheet_url(ATTENDANCE_SHEET_ID, ATTENDANCE_GID),
    )


@admin_routes.route("/admin/holdings/new", methods=["GET", "POST"])
@admin_required
def new_holding():
    """Form for adding a stock to the holdings sheet, with its sell limits and sector."""
    if request.method == "POST":
        holding, errors = read_form(request.form)
        if not errors:
            try:
                row_number = add_holding(holding)
                flash(f"Added {holding['symbol']} to row {row_number} of the holdings sheet.", "success")
                return redirect(url_for("holdings_routes.holdings_list"))
            except FileNotFoundError:
                errors.append(f"Adding holdings needs the service account key file ({CREDENTIALS_FILE}). "
                              "See step 6 of the README setup.")
            except Exception as err:
                errors.append(f"Couldn't add {holding['symbol']}: {err}")
        for error in errors:
            flash(error, "danger")
    return render_template("add_holding.html", form=request.form, sectors=SECTORS)