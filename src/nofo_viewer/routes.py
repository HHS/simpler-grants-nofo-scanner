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

from .markdown_utils import markdown_to_html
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


PRESET_PROMPTS: dict[str, dict[str, str]] = {
    "analyze_complexity": {
        "label": "Analyze what makes this section complex",
        "prompt": (
            "Analyze why this text has the reading level that it does. "
            "Use plainlanguage.gov principles. Respond in 300 words or less."
        ),
    },
    "plain_language_alternatives": {
        "label": "Suggest plain language alternatives for this section",
        "prompt": (
            "Suggest 'simpler' alternative phrases for this text. "
            "Add 2-3 explanatory bullet points describing significant changes. "
            "Respond in 500 words or less."
        ),
    },
    "custom": {
        "label": "Enter a custom prompt",
        "prompt": "",
    },
}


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
        preset_prompts=PRESET_PROMPTS,
        default_prompt_key="analyze_complexity",
    )


@bp.post("/nofo/<token>/subsection/<subsection_html_id>/query")
def subsection_query(token: str, subsection_html_id: str):
    if request.headers.get("X-Requested-With") != "XMLHttpRequest":
        return "This endpoint is for Ajax requests only.", 400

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

    fkscore = (request.form.get("fkscore") or "").strip()
    reading_level = (request.form.get("reading_level") or "").strip()

    prompt_key = (request.form.get("prompt_key") or "").strip() or "analyze_complexity"
    prompt_text = (request.form.get("prompt") or "").strip()

    # If user didn’t send prompt text (e.g., textarea disabled), fall back to preset
    preset = PRESET_PROMPTS.get(prompt_key) or PRESET_PROMPTS["analyze_complexity"]
    if not prompt_text:
        prompt_text = (preset.get("prompt") or "").strip()

    if not prompt_text:
        return "Missing prompt", 400

    final_prompt = f"""
Here is a segment of text that has a Flesch-Kincaid score of {fkscore}
with a reading level of {reading_level}.

This text is for a Notice of Opportunity document that will be posted on Grants.gov.

TEXT:
{body}

INSTRUCTION:
{prompt_text}

Return your answer in Markdown: use headings (no h1s or h2s) and bullet points.
""".strip()

    def stream():
        with openai_client.responses.stream(
            model="gpt-5-mini",
            input=final_prompt,
        ) as response:
            for event in response:
                if event.type == "response.output_text.delta":
                    yield event.delta
            yield "\n"

    return Response(stream_with_context(stream()), mimetype="text/plain")


@bp.post("/render-markdown")
def render_markdown():
    """
    Takes { markdown: "..." } and returns rendered HTML.
    Use this after streaming completes.
    """
    data = request.get_json(silent=True) or {}
    md_text = (data.get("markdown") or "").strip()
    if not md_text:
        return "", 400

    html = markdown_to_html(md_text)
    return Response(str(html), mimetype="text/html")
