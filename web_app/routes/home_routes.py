# web_app/routes/home_routes.py

from datetime import date

from flask import Blueprint, render_template, flash, request, redirect, url_for, Response

from app.sheets import get_holdings_rows
from app.portfolio import build_portfolio, sort_holdings, to_number
from app.suggestions import (
    sell_suggestions, sell_alerts, suggestions_csv, DEFAULT_LOSS_PCT, DEFAULT_GAIN_PCT,
)

home_routes = Blueprint("home_routes", __name__)


def read_number(name, default):
    """Missing from the URL -> default. Left blank or not a number -> None (rule off)."""
    text = request.args.get(name)
    if text is None:
        return default
    number = to_number(text)
    return number if number is not None and number >= 0 else None


def read_settings():
    return {
        "loss": read_number("loss", DEFAULT_LOSS_PCT),
        "gain": read_number("gain", DEFAULT_GAIN_PCT),
        "cash": read_number("cash", None),
    }


@home_routes.route("/")
@home_routes.route("/dashboard")
def dashboard():
    try:
        holdings, summary = build_portfolio(get_holdings_rows())
    except Exception as err:
        flash(f"Couldn't load holdings: {err}", "danger")
        holdings, summary = build_portfolio([])

    settings = read_settings()
    sales, sell_summary = sell_suggestions(holdings, settings["loss"], settings["gain"], settings["cash"])

    by_gain = sort_holdings(holdings, "gain", descending=True)
    return render_template(
        "home.html",
        summary=summary,
        alerts=sell_alerts(holdings),
        top_gainers=[h for h in by_gain if h["gain"] > 0][:5],
        top_losers=[h for h in reversed(by_gain) if h["gain"] < 0][:5],
        settings=settings,
        sales=sales,
        sell_summary=sell_summary,
    )


@home_routes.route("/dashboard/sell-list.csv")
def sell_list_csv():
    try:
        holdings, _ = build_portfolio(get_holdings_rows())
    except Exception as err:
        flash(f"Couldn't load holdings: {err}", "danger")
        return redirect(url_for("home_routes.dashboard", **request.args))

    settings = read_settings()
    sales, _ = sell_suggestions(holdings, settings["loss"], settings["gain"], settings["cash"])
    filename = f"gci-sell-list-{date.today().isoformat()}.csv"
    return Response(
        suggestions_csv(sales),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )