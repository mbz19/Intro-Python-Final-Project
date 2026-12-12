# web_app/routes/home_routes.py

from flask import Blueprint, render_template, flash

from app.sheets import get_holdings_rows
from app.portfolio import build_portfolio, sort_holdings

home_routes = Blueprint("home_routes", __name__)


@home_routes.route("/")
@home_routes.route("/dashboard")
def dashboard():
    try:
        holdings, summary = build_portfolio(get_holdings_rows())
    except Exception as err:
        flash(f"Couldn't load holdings: {err}", "danger")
        holdings, summary = build_portfolio([])

    by_gain = sort_holdings(holdings, "gain", descending=True)
    return render_template(
        "home.html",
        summary=summary,
        top_gainers=[h for h in by_gain if h["gain"] > 0][:5],
        top_losers=[h for h in reversed(by_gain) if h["gain"] < 0][:5],
    )