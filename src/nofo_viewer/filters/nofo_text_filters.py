from __future__ import annotations

from typing import Any

from flask import Blueprint

from ..nofo_utils import (
    all_text_from_section,
    all_text_from_sections,
    body_text_from_section,
    body_text_from_sections,
    heading_text_from_section,
    heading_text_from_sections,
)

bp = Blueprint("nofo_filters", __name__)


def _text(value: Any, dict_fn, list_fn) -> str:
    if isinstance(value, dict):
        return dict_fn(value)
    if isinstance(value, list):
        return list_fn(value)
    return ""


@bp.app_template_filter("body_text")
def body_text(value: Any) -> str:
    return _text(value, body_text_from_section, body_text_from_sections)


@bp.app_template_filter("heading_text")
def heading_text(value: Any) -> str:
    return _text(value, heading_text_from_section, heading_text_from_sections)


@bp.app_template_filter("all_text")
def all_text(value: Any) -> str:
    return _text(value, all_text_from_section, all_text_from_sections)
