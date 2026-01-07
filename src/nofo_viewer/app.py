from __future__ import annotations

from flask import Flask

from .routes import bp as routes_bp
from .filter_markdown import markdownify
from .filter_fkscore import fk_score, fk_stats


def create_app() -> Flask:
    app = Flask(__name__)

    # Needed for flash() messages. In prod, set via env var.
    app.config["SECRET_KEY"] = "dev-secret-change-me"

    app.register_blueprint(routes_bp)
    # Jinja filter: {{ text|safe_markdown }}
    app.jinja_env.filters["safe_markdown"] = markdownify

    # Jinja filter: {{ text|fkstats("num_words") }}
    app.jinja_env.filters["fkstats"] = fk_stats
    app.jinja_env.filters["fkscore"] = fk_score

    return app


def main() -> None:
    app = create_app()
    app.run(host="127.0.0.1", port=8001, debug=True)
