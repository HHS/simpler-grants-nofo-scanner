from __future__ import annotations

from typing import Any

from flask import Blueprint

from ..nofo_utils import (
    all_text_from_section,
    all_text_from_sections,
    all_text_from_subsection,
    body_text_from_section,
    body_text_from_sections,
    body_text_from_subsection,
    get_section_step_name as _get_section_step_name,
    heading_text_from_section,
    heading_text_from_sections,
    heading_text_from_subsection,
)

bp = Blueprint("nofo_filters", __name__)


def _is_section_dict(value: dict[str, Any]) -> bool:
    # your normalized section objects have "subsections"
    return isinstance(value.get("subsections"), list)


def _text(value: Any, section_fn, sections_fn, subsection_fn) -> str:
    if isinstance(value, dict):
        if _is_section_dict(value):
            return section_fn(value)
        return subsection_fn(value)
    if isinstance(value, list):
        return sections_fn(value)
    return ""


@bp.app_template_filter("body_text")
def body_text(value: Any) -> str:
    return _text(
        value,
        body_text_from_section,
        body_text_from_sections,
        body_text_from_subsection,
    )


@bp.app_template_filter("heading_text")
def heading_text(value: Any) -> str:
    return _text(
        value,
        heading_text_from_section,
        heading_text_from_sections,
        heading_text_from_subsection,
    )


@bp.app_template_filter("all_text")
def all_text(value: Any) -> str:
    return _text(
        value, all_text_from_section, all_text_from_sections, all_text_from_subsection
    )


@bp.app_template_filter("get_section_step_name")
def get_section_step_name(value: Any) -> str:
    return _get_section_step_name(value)
