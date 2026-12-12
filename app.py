"""HolyCrossiansCrave application entry point.

Run locally with:
    python -m flask --app app run --debug --port 5055
or:
    python app.py
"""

from __future__ import annotations

import os
from pathlib import Path

from flask import Flask, g, render_template

from helpers import (
    cart_item_count,
    pending_applicant_count,
    pretty_datetime,
    peso,
    stall_icon,
    status_badge_class,
    status_label,
    unread_notification_count,
    vendor_unread_messages,
)

BASE_DIR = Path(__file__).resolve().parent


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "campus-eats-dev-secret-change-me"),
        DATABASE=os.environ.get(
            "HOLYCROSSIANSCRAVE_DATABASE", str(Path(app.instance_path) / "holycrossianscrave.sqlite")
        ),
        LOW_STOCK_THRESHOLD=5,
        AUTO_INIT=True,
        UPLOAD_FOLDER=os.environ.get(
            "HOLYCROSSIANSCRAVE_UPLOADS", str(Path(app.static_folder) / "uploads")
        ),
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )

    if test_config is not None:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    (Path(app.config["UPLOAD_FOLDER"]) / "stalls").mkdir(parents=True, exist_ok=True)
    (Path(app.config["UPLOAD_FOLDER"]) / "products").mkdir(parents=True, exist_ok=True)

    from db import database_is_initialized, init_app as init_db_app, init_db, seed_database

    init_db_app(app)

    from auth import bp as auth_bp
    from student import bp as student_bp
    from vendor import bp as vendor_bp
    from admin import bp as admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(vendor_bp)
    app.register_blueprint(admin_bp)

    with app.app_context():
        if app.config.get("AUTO_INIT") and not database_is_initialized():
            init_db()
            seed_database()
            app.logger.info("Initialised HolyCrossiansCrave database with demo data.")

    @app.context_processor
    def inject_layout_data():
        user = g.get("user")
        return {
            "unread_count": unread_notification_count() if user else 0,
            "cart_count": cart_item_count(),
            "vendor_unread_messages": (
                vendor_unread_messages()
                if user and user["role"] == "vendor" and user["approval_status"] == "approved"
                else 0
            ),
            "pending_applicant_count": (
                pending_applicant_count() if user and user["role"] == "admin" else 0
            ),
            "app_year": 2026,
        }

    app.jinja_env.filters["peso"] = peso
    app.jinja_env.filters["pretty_datetime"] = pretty_datetime
    app.jinja_env.filters["stall_icon"] = stall_icon
    app.jinja_env.filters["status_label"] = status_label
    app.jinja_env.filters["status_badge_class"] = status_badge_class

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_error):
        return render_template("errors/500.html"), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True, port=5055)
