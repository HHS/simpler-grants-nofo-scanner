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


EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
URL_RE = re.compile(r"\bhttps?://\S+|\bwww\.\S+\b", re.I)
PHONE_RE = re.compile(
    r"""
    (?<!\w)                 # not preceded by a word char
    (?:\+?1[\s.\-]*)?       # optional +1 / 1 with any separators
    \(?\d{3}\)?             # area code with optional parens
    [\s.\-]*                # optional separator(s)
    \d{3}                   # prefix
    [\s.\-]*                # optional separator(s)
    \d{4}                   # line number
    (?!\w)                  # not followed by a word char
    """,
    re.VERBOSE,
)
CFR_RE = re.compile(r"\b\d+\s*CFR\b[^.]*", re.I)


def normalize_noise_tokens(text: str) -> str:
    text = EMAIL_RE.sub(" email ", text)
    text = URL_RE.sub(" url ", text)
    text = PHONE_RE.sub(" phone ", text)
    text = CFR_RE.sub(" citation ", text)
    return text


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


def _normalize_linebreaks_as_sentences(soup: BeautifulSoup) -> None:
    # 1) Turn explicit <br> into sentence boundaries
    for br in soup.find_all("br"):
        br.replace_with(". ")


def _normalize_paragraph_sentence_endings(soup: BeautifulSoup) -> None:
    """Mutates soup. Ensures paragraph text ends with sentence punctuation."""
    for p in soup.find_all("p"):
        t = p.get_text(" ", strip=True)
        if not t:
            p.decompose()
            continue
        p.clear()
        p.append(_ensure_sentence_ending(t))


def _normalize_list_sentence_endings(soup: BeautifulSoup, min_words: int = 3) -> None:
    """Mutates soup. Adds sentence endings to list items unless they're very short."""
    for li in soup.find_all("li"):
        t = li.get_text(" ", strip=True)
        if not t:
            li.decompose()
            continue

        if _word_count(t) >= min_words:
            t = _ensure_sentence_ending(t)

        li.clear()
        li.append(t)


def _normalize_table_sentence_endings(
    soup: BeautifulSoup, short_cell_max_words: int = 10
) -> None:
    for tr in soup.find_all("tr"):
        texts = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
        texts = [t for t in texts if t]  # drop empty cells
        if not texts:
            continue

        all_short = all(_word_count(t) <= short_cell_max_words for t in texts)

        if all_short:
            row = ", ".join(texts)
        else:
            row = " ".join(_ensure_sentence_ending(t) for t in texts)

        tr.clear()
        tr.append(_ensure_sentence_ending(row))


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

    _normalize_linebreaks_as_sentences(soup)
    _normalize_list_sentence_endings(soup, min_words=3)
    _normalize_paragraph_sentence_endings(soup)
    _normalize_table_sentence_endings(soup, short_cell_max_words=10)

    plain = soup.get_text(separator=" ")
    plain = re.sub(r"\s+", " ", plain).strip()
    plain = normalize_noise_tokens(plain)

    return plain
