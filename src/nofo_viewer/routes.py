from __future__ import annotations

import json
import os
import uuid
from typing import Any

from cachetools import TTLCache
from dotenv import load_dotenv
from flask import (
    Blueprint,
    Response,
    flash,
    redirect,
    render_template,
    request,
    stream_with_context,
    url_for,
)
from openai import OpenAI

from .nofo_schema import validate_nofo_minimal
from .nofo_utils import normalize_nofo

load_dotenv()

bp = Blueprint("routes", __name__)
openai_client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))


# token -> nofo dict, auto-expires after ttl seconds
_NOFO_CACHE: TTLCache[str, dict[str, Any]] = TTLCache(
    maxsize=500,  # cap memory growth
    ttl=60 * 60 * 24,  # links can live for 24 hours
)


def _get_nofo_or_redirect(token: str):
    nofo = _NOFO_CACHE.get(token)
    if not nofo:
        flash("That NOFO link has expired (or was never uploaded).")
        return None, redirect(url_for("routes.index"))
    return nofo, None


def _find_subsection(nofo: dict[str, Any], subsection_html_id: str):
    """
    Returns (section, subsection) if found, else None.
    """
    for section in nofo.get("sections", []) or []:
        for subsection in section.get("subsections", []) or []:
            if (subsection.get("html_id") or "") == subsection_html_id:
                return section, subsection
    return None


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
    _NOFO_CACHE[token] = normalize_nofo(payload)

    return redirect(url_for("routes.nofo_view", token=token))


@bp.get("/nofo/<token>")
def nofo_view(token: str):
    nofo, resp = _get_nofo_or_redirect(token)
    if resp:
        return resp

    return render_template(
        "nofo.html",
        token=token,
        nofo=nofo,
        sections=nofo.get("sections", []),
    )


@bp.get("/nofo/<token>/subsection/<subsection_html_id>")
def subsection_view(token: str, subsection_html_id: str):
    nofo, resp = _get_nofo_or_redirect(token)
    if resp:
        return resp

    found = _find_subsection(nofo, subsection_html_id)
    if not found:
        flash("That subsection was not found in this NOFO.")
        return redirect(url_for("routes.nofo_view", token=token))

    section, subsection = found

    return render_template(
        "subsection.html",
        token=token,
        nofo=nofo,
        section=section,
        subsection=subsection,
    )


@bp.post("/nofo/<token>/subsection/<subsection_html_id>/ask")
def subsection_ask(token: str, subsection_html_id: str):
    nofo, resp = _get_nofo_or_redirect(token)
    if resp:
        return resp

    question = (request.form.get("question") or "").strip()
    if not question:
        flash("Type something to ask.")
        return redirect(
            url_for(
                "routes.subsection_view",
                token=token,
                subsection_html_id=subsection_html_id,
            )
        )

    # Stub for now
    flash(f"Ask is not implemented yet. You asked: {question}")
    return redirect(
        url_for(
            "routes.subsection_view", token=token, subsection_html_id=subsection_html_id
        )
    )


@bp.post("/nofo/<token>/subsection/<subsection_html_id>/analyze")
def analyze_subsection(token: str, subsection_html_id: str):
    nofo = _NOFO_CACHE.get(token)
    if not nofo:
        return "Expired NOFO", 404

    found = _find_subsection(nofo, subsection_html_id)
    if not found:
        return "Subsection not found", 404

    _, subsection = found

    body = (subsection.get("body") or "").strip()
    if not body:
        return "No body text", 400

    fkscore = request.form.get("fkscore")
    reading_level = request.form.get("reading_level")

    prompt = f"""
Here is a segment of text that has a Flesch-Kincaid score of {fkscore}
with a reading level of {reading_level}.

This text is for a Notice of Opportunity document that will be posted on Grants.gov.

Analyze why this text has the reading level that it does and propose two concrete
ways to simplify it, while preserving current meaning. Use plainlanguage.gov
principles where possible.

TEXT:
{body}
""".strip()

    def stream():
        with openai_client.responses.stream(
            model="gpt-5-mini",
            input=prompt,
        ) as response:
            for event in response:
                if event.type == "response.output_text.delta":
                    yield event.delta
            yield "\n"

    return Response(stream_with_context(stream()), mimetype="text/plain")
