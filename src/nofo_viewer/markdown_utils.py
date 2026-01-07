from __future__ import annotations

import re
from typing import Any

import bleach
import markdown as md
from bs4 import BeautifulSoup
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

MARKDOWN_EXTENSIONS: list[str] = ["extra", "sane_lists", "smarty", "nl2br"]
MARKDOWN_EXTENSION_CONFIGS: dict = {}


def _sanitize_markdown_links(markdown_text: str) -> str:
    schemes = "|".join(ALLOWED_SCHEMES)
    pattern = rf"\[([^\]]+)\]\(((?!({schemes}):)[^)]+)\)"
    return re.sub(pattern, r"[\1](\2)", markdown_text, flags=re.IGNORECASE)


def _render_markdown_to_html(markdown_text: str) -> str:
    markdown_text = _sanitize_markdown_links(markdown_text)
    return md.markdown(
        markdown_text,
        extensions=MARKDOWN_EXTENSIONS,
        extension_configs=MARKDOWN_EXTENSION_CONFIGS,
        output_format="html",
    )


def markdown_to_html(markdown_text: str) -> Markup:
    if not markdown_text:
        return Markup("")

    html = _render_markdown_to_html(markdown_text)

    cleaned = bleach.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        protocols=ALLOWED_SCHEMES,
        strip=True,
    )

    return Markup(cleaned)


def _word_count(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text))


def _ensure_sentence_ending(text: str) -> str:
    if not text:
        return text
    if text.endswith((".", "!", "?", ":")):
        return text
    return text + "."


def markdown_to_plaintext(value: Any) -> str:
    """
    Markdown -> plaintext for FK scoring.

    Heuristic:
    - Add a trailing period to list items unless they are 2 words or fewer.
    """
    if not value:
        return ""

    html = _render_markdown_to_html(str(value))

    # (Optional but consistent) sanitize first, so plaintext matches what you'd render
    html = bleach.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        protocols=ALLOWED_SCHEMES,
        strip=True,
    )

    soup = BeautifulSoup(html, "html.parser")

    # Remove code-like content (often noisy for FK)
    for tag in soup(["script", "style", "code", "pre"]):
        tag.decompose()

    # Normalize list items into sentence-ish text
    for li in soup.find_all("li"):
        li_text = li.get_text(separator=" ", strip=True)
        if _word_count(li_text) > 2:
            li_text = _ensure_sentence_ending(li_text)

        li.clear()
        li.append(li_text)

    # Normalize paragraphs to end with a period
    for p in soup.find_all("p"):
        p_text = p.get_text(separator=" ", strip=True)

        if not p_text:
            p.decompose()
            continue

        p_text = _ensure_sentence_ending(p_text)

        p.clear()
        p.append(p_text)

    plain = soup.get_text(separator=" ")
    plain = re.sub(r"\s+", " ", plain).strip()
    return plain
