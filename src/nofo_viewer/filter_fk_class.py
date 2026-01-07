from __future__ import annotations

from typing import Any

from flask import Blueprint

bp = Blueprint("filter_fk_class", __name__)


def _to_float(value: Any) -> float | None:
    """
    Accepts:
      - float/int
      - numeric strings
      - dicts like {"readability": 39.2, ...}
    Returns float or None if not parseable.
    """
    if value is None:
        return None

    if isinstance(value, (int, float)):
        return float(value)

    if isinstance(value, str):
        try:
            return float(value.strip())
        except ValueError:
            return None

    if isinstance(value, dict):
        # If they accidentally pass the full score dict
        if "readability" in value:
            try:
                return float(value["readability"])
            except (TypeError, ValueError):
                return None

    return None


@bp.app_template_filter("get_fk_class")
def get_fk_class(value: Any) -> str:
    """
    Map FK 'readability' score -> CSS class.

    Your thresholds:
      - > 50                 => fk--good
      - 50 down to > 30      => fk--college
      - 30 down to > 10      => fk--graduate
      - 10 down to >= 0      => fk--professional
      - < 0                  => fk--super-professional
    """
    score = _to_float(value)
    if score is None:
        return ""  # or "fk--unknown"

    if score > 50:
        return "fk--good"
    if score > 30:
        return "fk--college"
    if score > 10:
        return "fk--graduate"
    if score >= 0:
        return "fk--professional"
    return "fk--super-professional"
