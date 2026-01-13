from __future__ import annotations

from flask import Flask

from .markdown_filters import bp as markdown_bp
from .fk_class_filters import bp as fk_class_bp
from .fkscore_filters import fk_score, fk_stats


def register_filters(app: Flask) -> None:
    # Blueprint-based filters
    app.register_blueprint(markdown_bp)
    app.register_blueprint(fk_class_bp)

    # Function-based filters
    # {{ text|fkstats("num_words") }}
    app.jinja_env.filters["fkstats"] = fk_stats
    app.jinja_env.filters["fkscore"] = fk_score
