# web_app/__init__.py

import os
from datetime import datetime

from dotenv import load_dotenv
from flask import Flask

from app.portfolio import to_usd, to_pct
from web_app.routes.home_routes import home_routes
from web_app.routes.holdings_routes import holdings_routes
from web_app.routes.attendance_routes import attendance_routes
from web_app.routes.admin_routes import admin_routes

load_dotenv()


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-only-change-me")
    # other websites can't submit the admin forms using a board member's sign-in
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    app.jinja_env.filters["usd"] = to_usd
    app.jinja_env.filters["pct"] = to_pct

    @app.context_processor
    def inject_updated_at():
        return {"updated_at": datetime.now().strftime("%b %d, %Y %I:%M %p")}

    app.register_blueprint(home_routes)
    app.register_blueprint(holdings_routes)
    app.register_blueprint(attendance_routes)
    app.register_blueprint(admin_routes)
    return app