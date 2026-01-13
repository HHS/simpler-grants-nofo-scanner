from __future__ import annotations

import os
from flask import Flask

from .routes import bp as routes_bp
from .filters import register_filters


def create_app() -> Flask:
    app = Flask(__name__)

    # Needed for flash() messages. In prod, set via env var.
    app.config["SECRET_KEY"] = "dev-secret-change-me"

    app.register_blueprint(routes_bp)
    register_filters(app)

    return app


def main() -> None:
    # dev convenience only (Cloud Run will use gunicorn)
    port = int(os.environ.get("PORT", "8001"))
    app = create_app()
    app.run(host="0.0.0.0", port=port, debug=False)
