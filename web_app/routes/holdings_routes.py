# web_app/routes/holdings_routes.py

from flask import Blueprint, render_template, request, flash

from app.sheets import get_holdings_rows
from app.portfolio import build_portfolio, sort_holdings, big_movers

holdings_routes = Blueprint("holdings_routes", __name__)


@holdings_routes.route("/holdings")
def holdings_list():
    sort_by = request.args.get("sort", "value")
    order = request.args.get("order", "desc")
    movers = request.args.get("movers", type=float)  # ?movers=5 → weekly move of ±5% or more

    try:
        holdings, summary = build_portfolio(get_holdings_rows())
    except Exception as err:
        flash(f"Couldn't load holdings: {err}", "danger")
        holdings, summary = build_portfolio([])

    if movers is not None:
        holdings = big_movers(holdings, movers)
    holdings = sort_holdings(holdings, sort_by, descending=(order == "desc"))

    return render_template(
        "holdings.html",
        holdings=holdings,
        summary=summary,
        sort_by=sort_by,
        order=order,
        movers=movers,
    )