from __future__ import annotations

from flask import Blueprint

from ..markdown_utils import markdown_to_html, markdown_to_plaintext

bp = Blueprint("filters", __name__)


@bp.app_template_filter("markdown")
def markdown_filter(value: str):
    return markdown_to_html(value)


@bp.app_template_filter("plaintext")
def plaintext_filter(value: str):
    return markdown_to_plaintext(value)
