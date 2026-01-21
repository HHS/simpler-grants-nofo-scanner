from __future__ import annotations

from flask import Flask

from .fk_class_filters import bp as fk_class_bp
from .fkscore_filters import bp as fkscore_bp
from .markdown_filters import bp as markdown_bp
from .nofo_text_filters import bp as nofo_text_bp


def register_filters(app: Flask) -> None:
    # {{ markdown_text | markdown }} -> to HTML
    # {{ markdown_text | plaintext }} -> to plaintext
    app.register_blueprint(markdown_bp)
    # {{ text | fkscore("readability") | get_fk_class }}
    app.register_blueprint(fk_class_bp)
    # {{ text|fkstats("num_words") }}
    app.register_blueprint(fkscore_bp)
    # {{ nofo | all_text | fkstats('num_words') }} -> all text word count
    # {{ nofo | body_text | fkscore('readability') }} -> body text fk score
    app.register_blueprint(nofo_text_bp)
