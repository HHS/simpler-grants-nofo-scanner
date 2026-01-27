from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
import warnings

from typing import Any
from urllib.parse import urlparse
from uuid import UUID

with warnings.catch_warnings():
    warnings.filterwarnings(
        "ignore",
        category=SyntaxWarning,
        message=r".*invalid escape sequence.*",
    )
    from fkscore import fkscore


from .markdown_utils import markdown_to_plaintext


def normalize_nofo(nofo: dict[str, Any]) -> dict[str, Any]:
    """
    Return a normalized copy of a NOFO dict.
    Invariants:
      - sections sorted by `order` (missing => 0)
      - subsections sorted by `order` (missing => 0)
      - each section/subsection is copied so callers can’t mutate cache accidentally
      - remove first subsection of first section if named "Basic information"
    """
    normalized: dict[str, Any] = dict(nofo)

    raw_sections = nofo.get("sections") or []
    normalized_sections: list[dict[str, Any]] = []

    for section in sorted(raw_sections, key=lambda s: (s.get("order") or 0)):
        section_copy = dict(section)

        raw_subsections = section.get("subsections") or []
        section_copy["subsections"] = [
            dict(ss)
            for ss in sorted(raw_subsections, key=lambda ss: (ss.get("order") or 0))
        ]

        normalized_sections.append(section_copy)

    # --- Drop "Basic information" subsection if it appears first-------------------------------
    if normalized_sections:
        first_section = normalized_sections[0]
        subsections = first_section.get("subsections") or []

        if subsections:
            first_subsection_name = (subsections[0].get("name") or "").strip().lower()
            if first_subsection_name == "basic information":
                first_section["subsections"] = subsections[1:]

    normalized["sections"] = normalized_sections
    return normalized


CHAR_PATTERN = re.compile(r"[^\w]", re.UNICODE)


def get_total_characters(text: Any) -> int:
    """
    Count total characters, excluding whitespace and punctuation.
    Includes letters, numbers, and underscores (via \\w).
    """
    if not text:
        return 0

    # Remove everything except "word characters"
    cleaned = CHAR_PATTERN.sub("", text)
    return len(cleaned)


def body_text_from_sections(sections: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for section in sections or []:
        for subsection in section.get("subsections") or []:
            body_md = (subsection.get("body") or "").strip()
            if body_md:
                parts.append(markdown_to_plaintext(body_md))
    return "\n\n".join(parts).strip()


def heading_text_from_sections(sections: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for section in sections or []:
        section_name = (section.get("name") or "").strip()
        if section_name:
            parts.append(section_name)

        for subsection in section.get("subsections") or []:
            sub_name = (subsection.get("name") or "").strip()
            if sub_name:
                parts.append(sub_name)
    return "\n".join(parts).strip()


def all_text_from_sections(sections: list[dict[str, Any]]) -> str:
    bodies = body_text_from_sections(sections)
    headings = heading_text_from_sections(sections)

    if bodies and headings:
        return f"{bodies}\n\n{headings}".strip()
    return (bodies or headings).strip()


def body_text_from_section(section: dict[str, Any]) -> str:
    return body_text_from_sections([section])


def heading_text_from_section(section: dict[str, Any]) -> str:
    return heading_text_from_sections([section])


def all_text_from_section(section: dict[str, Any]) -> str:
    return all_text_from_sections([section])


def body_text_from_subsection(subsection: dict[str, Any]) -> str:
    body_md = (subsection.get("body") or "").strip()
    return markdown_to_plaintext(body_md).strip() if body_md else ""


def heading_text_from_subsection(subsection: dict[str, Any]) -> str:
    return (subsection.get("name") or "").strip()


def all_text_from_subsection(subsection: dict[str, Any]) -> str:
    body = body_text_from_subsection(subsection)
    heading = heading_text_from_subsection(subsection)

    if body and heading:
        return f"{body}\n\n{heading}".strip()
    return (body or heading).strip()


def get_section_step_name(value: Any) -> str:
    if not isinstance(value, str):
        return ""

    value = value.strip()
    if ":" in value:
        return value.split(":", 1)[0].strip()

    return value


def _as_uuid_str(value: str) -> str | None:
    """
    Return canonical UUID string if `value` is a valid UUID, else None.
    Uses Python's uuid library (no regex).
    """
    try:
        return str(UUID(value))
    except (ValueError, AttributeError, TypeError):
        return None


def extract_nofo_uuid(value: str) -> str:
    """
    Extract the NOFO UUID from:
      - a raw UUID string, or
      - a URL containing '/nofos/<uuid>'.

    Rules:
      - Only the UUID immediately following the 'nofos' path segment counts.
    """
    raw = (value or "").strip()
    if not raw:
        raise ValueError("Empty input")

    # Case 1: raw UUID
    if u := _as_uuid_str(raw):
        return u

    parsed = urlparse(raw)
    path = (parsed.path or "").strip()
    segments = [s for s in path.split("/") if s]

    # Find "/nofos/<uuid>"
    for i in range(len(segments) - 1):
        if segments[i] == "nofos":
            if u := _as_uuid_str(segments[i + 1]):
                return u
            break

    raise ValueError(
        "No NOFO UUID found (expected a UUID or a URL containing '/nofos/<uuid>')."
    )


def fetch_nofo_from_api(nofo_uuid: str, api_bearer_token: str) -> dict[str, Any]:
    if not api_bearer_token:
        raise RuntimeError("Missing NOFOS_API_BEARER_TOKEN")

    url = "https://nofos.simpler.grants.gov/api/nofos/{}".format(nofo_uuid)

    req = urllib.request.Request(
        url,
        headers={
            "Authorization": "Bearer {}".format(api_bearer_token),
            "Accept": "application/json",
        },
        method="GET",
    )

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = resp.read()
    except urllib.error.HTTPError as e:
        # Let caller decide UX; we just surface status codes cleanly
        if e.code == 404:
            raise FileNotFoundError("NOFO not found") from e
        raise RuntimeError(f"NOFO API error: {e.code}") from e
    except urllib.error.URLError as e:
        raise RuntimeError("NOFO API unreachable") from e

    try:
        return json.loads(data)
    except Exception as e:
        raise RuntimeError("NOFO API returned invalid JSON") from e


def add_fkscore_to_subsections(nofo: dict[str, Any]) -> None:
    """
    Mutate a NOFO dict in-place by computing FK score data once per subsection.

    Adds:
        subsection["fkscore"] -> fkscore result object
    """
    for section in nofo.get("sections", []):
        for subsection in section.get("subsections", []):
            body = subsection.get("body")
            if not body:
                continue

            plaintext_body = markdown_to_plaintext(body)
            subsection["fkscore"] = fkscore(plaintext_body)


def group_subsections_by_fk_readability(nofo: dict) -> dict:
    """
    Flatten all subsections in a NOFO, compute FK readability,
    and group them into FK buckets.
    """
    reading_ease_groups = [
        {
            "key": "professional",
            "label": "Professional",
            "description": "Extremely difficult to read",
            "range": "< 10",
            "min_score": None,
            "max_score": 10,
            "subsections": [],
        },
        {
            "key": "graduate",
            "label": "College graduate",
            "description": "Very difficult to read",
            "range": "10–29",
            "min_score": 10,
            "max_score": 30,
            "subsections": [],
        },
        {
            "key": "college",
            "label": "College",
            "description": "Difficult to read",
            "range": "30–49",
            "min_score": 30,
            "max_score": 50,
            "subsections": [],
        },
        {
            "key": "high_school",
            "label": "High school",
            "description": "Easier to read",
            "range": "50+",
            "min_score": 50,
            "max_score": None,
            "subsections": [],
        },
    ]

    for section in nofo.get("sections", []):
        for subsection in section.get("subsections", []):
            body = subsection.get("body")
            if not body:
                continue

            text = markdown_to_plaintext(body)
            readability = fkscore(text).score["readability"]

            item = {
                "readability": readability,
                "section_name": section.get("name"),
                "name": subsection.get("name") or f"(#{subsection.get('order')})",
                "order": subsection.get("order"),
                "html_id": subsection.get("html_id"),
                "body": subsection.get("body"),
            }

            for group in reading_ease_groups:
                min_ok = group["min_score"] is None or readability >= group["min_score"]
                max_ok = group["max_score"] is None or readability < group["max_score"]

                if min_ok and max_ok:
                    group["subsections"].append(item)
                    break

    # Sort hardest → easiest inside each bucket
    for group in reading_ease_groups:
        group["subsections"].sort(key=lambda x: x["readability"])

    return reading_ease_groups
