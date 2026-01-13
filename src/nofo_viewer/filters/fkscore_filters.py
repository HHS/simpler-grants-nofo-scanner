from __future__ import annotations

from typing import Any
import warnings

from flask import Blueprint

bp = Blueprint("fkscore_filters", __name__)

# Silence the specific SyntaxWarning emitted when importing fkscore on newer Python versions.
with warnings.catch_warnings():
    warnings.filterwarnings(
        "ignore",
        category=SyntaxWarning,
        message=r".*invalid escape sequence.*",
    )
    from fkscore import fkscore


@bp.app_template_filter("fkstats")
def fk_stats(text: Any, key: str | None = None) -> Any:
    """
    Return fkscore stats dict, or a single stat by key.
    Keys: num_words, num_syllables, num_sentences
    """
    t = "" if not text else text.strip()
    if not t:
        return None if key else {}

    f = fkscore(t)
    stats = getattr(f, "stats", {}) or {}

    if key:
        return stats.get(key)
    return stats


@bp.app_template_filter("fkscore")
def fk_score(text: Any, key: str | None = None) -> Any:
    """
    Return fkscore score dict, or a single score field by key.
    Keys: readability, read_grade, calc_grade
    """
    t = "" if not text else text.strip()
    if not t:
        return None if key else {}

    f = fkscore(t)
    score = getattr(f, "score", {}) or {}

    if key:
        return score.get(key)
    return score
