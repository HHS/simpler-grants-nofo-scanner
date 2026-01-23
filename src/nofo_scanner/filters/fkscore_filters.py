from __future__ import annotations

import warnings
from typing import Any

from flask import Blueprint

from ..nofo_utils import get_total_characters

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


@bp.app_template_filter("fk_words_per_sentence")
def fk_words_per_sentence(text: Any) -> float | None:
    """
    Return average words per sentence, rounded to 1 decimal.
    """
    print("text", text)
    t = "" if not text else text.strip()
    if not t:
        return None

    f = fkscore(t)
    stats = getattr(f, "stats", {}) or {}

    num_words = stats.get("num_words", 0)
    num_sentences = stats.get("num_sentences", 0)

    if not num_sentences:
        return None

    return round(num_words / num_sentences, 1)


@bp.app_template_filter("fk_chars_per_word")
def fk_chars_per_word(text: Any) -> float | None:
    """
    Return average characters per word, rounded to 1 decimal.
    """
    t = "" if not text else text.strip()
    if not t:
        return None

    f = fkscore(t)
    stats = getattr(f, "stats", {}) or {}

    num_words = stats.get("num_words", 0)
    if not num_words:
        return None

    total_chars = get_total_characters(t)

    return round(total_chars / num_words, 1)
