from __future__ import annotations

import os

from flask import Flask

from .errors import register_error_handlers
from .filters import register_filters
from .routes import bp as routes_bp


def create_app() -> Flask:
    app = Flask(__name__)

    # Needed for flash() messages. In prod, set via env var.
    app.config["SECRET_KEY"] = "dev-secret-change-me"

    app.register_blueprint(routes_bp)
    register_filters(app)
    register_error_handlers(app)

    return app


def _run(debug: bool) -> None:
    port = int(os.environ.get("PORT", "8001"))
    app = create_app()
    app.run(
        host="0.0.0.0",
        port=port,
        debug=debug,
    )


def dev() -> None:
    _run(debug=True)


def start() -> None:
    _run(debug=False)
