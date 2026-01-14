from __future__ import annotations

from typing import Any

from flask import Blueprint

from ..nofo_utils import nofo_all_text, nofo_body_text, nofo_heading_text

bp = Blueprint("nofo_filters", __name__)


def _nofo_text(nofo: Any, fn) -> str:
    if not isinstance(nofo, dict):
        return ""
    return fn(nofo)


def heading_text(nofo: Any) -> str:
    return _nofo_text(nofo, nofo_heading_text)


@bp.app_template_filter("body_text")
def body_text(nofo: Any) -> str:
    return _nofo_text(nofo, nofo_body_text)


@bp.app_template_filter("all_text")
def all_text(nofo: Any) -> str:
    return _nofo_text(nofo, nofo_all_text)
