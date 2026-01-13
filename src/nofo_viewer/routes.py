from __future__ import annotations

import json
import uuid
from typing import Any
from fkscore import fkscore

from cachetools import TTLCache
from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from .nofo_schema import validate_nofo_minimal
from .markdown_utils import markdown_to_plaintext

bp = Blueprint("routes", __name__)

# token -> nofo dict, auto-expires after ttl seconds
_NOFO_CACHE: TTLCache[str, dict[str, Any]] = TTLCache(
    maxsize=500,  # cap memory growth
    ttl=60 * 60 * 24,  # links can live for 24 hours
)


@bp.get("/")
def index():
    return render_template("index.html")


@bp.post("/lookup")
def lookup():
    nofo_number = (request.form.get("nofo_number") or "").strip()
    if not nofo_number:
        flash("Enter a NOFO number.")
        return redirect(url_for("routes.index"))

    # Stub for now
    flash(f"Lookup by number is not implemented yet (you entered: {nofo_number}).")
    return redirect(url_for("routes.index"))


@bp.post("/upload")
def upload():
    file = request.files.get("nofo_json")
    if not file or file.filename == "":
        flash("Please choose a JSON file to upload.")
        return redirect(url_for("routes.index"))

    try:
        payload = json.load(file.stream)
    except Exception:
        flash("That file wasn’t valid JSON.")
        return redirect(url_for("routes.index"))

    error = validate_nofo_minimal(payload)
    if error:
        flash(f"Invalid NOFO JSON: {error}")
        return redirect(url_for("routes.index"))

    token = uuid.uuid4().hex
    _NOFO_CACHE[token] = payload

    return redirect(url_for("routes.nofo_view", token=token))


@bp.get("/nofo/<token>")
def nofo_view(token: str):
    nofo = _NOFO_CACHE.get(token)
    if not nofo:
        flash("That NOFO link has expired (or was never uploaded).")
        return redirect(url_for("routes.index"))

    # Sort to be safe
    sections = sorted(nofo.get("sections", []), key=lambda s: s.get("order", 0))
    for s in sections:
        s["subsections"] = sorted(
            s.get("subsections", []), key=lambda ss: ss.get("order", 0)
        )

    # --- Build two big strings ---
    body_parts: list[str] = []
    name_parts: list[str] = []

    for section in sections:
        section_name = (section.get("name") or "").strip()
        if section_name:
            name_parts.append(section_name)

        for subsection in section.get("subsections", []):
            sub_name = (subsection.get("name") or "").strip()
            if sub_name:
                name_parts.append(sub_name)

            body_md = subsection.get("body") or ""
            if body_md:
                body_parts.append(markdown_to_plaintext(body_md))

    names_text = "\n".join(name_parts).strip()
    bodies_text = "\n\n".join(body_parts).strip()

    # --- 1) Total words: names + bodies ---
    if names_text or bodies_text:
        fk_body_names = fkscore(bodies_text + names_text)
        total_words = getattr(fk_body_names, "stats", {}) or {}
        total_words = total_words.get("num_words", 0)

    # --- 2) Overall FK score: bodies only ---
    overall_fk = {}
    overall_fk_stats = {}

    if bodies_text:
        fk_body = fkscore(bodies_text)
        overall_fk = getattr(fk_body, "score", {}) or {}
        overall_fk_stats = getattr(fk_body, "stats", {}) or {}

    totals = {
        "words": total_words,
        "fk_score": overall_fk,  # dict: readability/read_grade/calc_grade
        "fk_stats": overall_fk_stats,  # dict: num_words/num_sentences/num_syllables
    }

    return render_template("nofo.html", nofo=nofo, sections=sections, totals=totals)
