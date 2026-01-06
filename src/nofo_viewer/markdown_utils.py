from __future__ import annotations

import re
from typing import Iterable

import bleach
import markdown as md
from markupsafe import Markup


ALLOWED_TAGS: list[str] = [
    "a",
    "abbr",
    "b",
    "blockquote",
    "br",
    "cite",
    "code",
    "command",
    "dd",
    "del",
    "div",
    "dl",
    "dt",
    "em",
    "fieldset",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "h7",
    "hr",
    "i",
    # "iframe",
    "img",
    "input",
    "ins",
    "kbd",
    "label",
    "legend",
    "li",
    "mark",
    "ol",
    "optgroup",
    "option",
    "p",
    "pre",
    "small",
    "span",
    "strong",
    "sub",
    "sup",
    "table",
    "tbody",
    "td",
    "tfoot",
    "th",
    "thead",
    "tr",
    "u",
    "ul",
]

ALLOWED_ATTRIBUTES: dict[str, list[str]] = {
    "a": ["href", "title", "rel", "target"],
    "*": [
        "aria-level",
        "class",
        "height",
        "id",
        "name",
        "role",
        "src",
        "tabindex",
        "title",
        "width",
    ],
    "th": ["colspan", "rowspan"],
    "td": ["colspan", "rowspan"],
}

ALLOWED_SCHEMES: list[str] = ["http", "https", "mailto"]

MARKDOWN_EXTENSIONS: list[str] = [
    "extra",
    "sane_lists",
    "smarty",
    "nl2br",
]

MARKDOWN_EXTENSION_CONFIGS: dict = {}


def _sanitize_markdown_links(markdown_text: str) -> str:
    """
    Optional: keep this if you want to prevent funky/unsupported URL schemes.
    This pattern is loosely inspired by similar logic you pasted.
    """
    schemes = "|".join(ALLOWED_SCHEMES)
    pattern = rf"\[([^\]]+)\]\(((?!({schemes}):)[^)]+)\)"
    return re.sub(pattern, r"[\1](\2)", markdown_text, flags=re.IGNORECASE)


def markdownify(markdown_text: str) -> Markup:
    if not markdown_text:
        return Markup("")

    markdown_text = _sanitize_markdown_links(markdown_text)

    html = md.markdown(
        markdown_text,
        extensions=MARKDOWN_EXTENSIONS,
        extension_configs=MARKDOWN_EXTENSION_CONFIGS,
        output_format="html",
    )

    cleaned = bleach.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        protocols=ALLOWED_SCHEMES,
        strip=True,
    )

    # Also convert plain URLs to links if you want:
    # cleaned = bleach.linkify(cleaned, callbacks=[...])

    return Markup(cleaned)
