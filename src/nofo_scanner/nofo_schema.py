from __future__ import annotations

from typing import Any, Optional


def validate_nofo_minimal(payload: Any) -> Optional[str]:
    if not isinstance(payload, dict):
        return "Root must be an object."

    for key in ["title", "number", "sections"]:
        if key not in payload:
            return f"Missing required field: {key}"

    if not isinstance(payload["sections"], list):
        return "sections must be an array."

    # Spot-check section/subsection structure
    for i, section in enumerate(payload["sections"]):
        if not isinstance(section, dict):
            return f"sections[{i}] must be an object."
        if "name" not in section:
            return f"sections[{i}] missing name."
        if "subsections" in section and not isinstance(section["subsections"], list):
            return f"sections[{i}].subsections must be an array."

    return None
