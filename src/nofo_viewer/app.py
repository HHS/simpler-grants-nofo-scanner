from __future__ import annotations

from flask import Flask

from .routes import bp as routes_bp
from .filter_markdown import bp as filters_markdown_bp
from .filter_fkscore import fk_score, fk_stats
from .filter_fk_class import bp as fk_class_filters_bp


def create_app() -> Flask:
    app = Flask(__name__)

    # Needed for flash() messages. In prod, set via env var.
    app.config["SECRET_KEY"] = "dev-secret-change-me"

    app.register_blueprint(routes_bp)
    app.register_blueprint(filters_markdown_bp)
    app.register_blueprint(fk_class_filters_bp)

    # Jinja filter: {{ text|fkstats("num_words") }}
    app.jinja_env.filters["fkstats"] = fk_stats
    app.jinja_env.filters["fkscore"] = fk_score

    return app


def main() -> None:
    app = create_app()
    app.run(host="127.0.0.1", port=8001, debug=True)
