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
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    stream_with_context,
    url_for,
)
from openai import OpenAI

from .decorators import ajax_only
from .markdown_utils import markdown_to_html
from .nofo_schema import validate_nofo_minimal
from .nofo_utils import (
    add_fkscore_to_subsections,
    extract_nofo_uuid,
    fetch_nofo_from_api,
    group_subsections_by_fk_readability,
    normalize_nofo,
)
from .prompts import (
    DEFAULT_PROMPT_KEY,
    MAX_CUSTOM_PROMPT_CHAR_LENGTH,
    build_final_prompt,
    get_prompt,
    preset_prompts_as_json,
)

# =============================================================================
# App setup
# =============================================================================


load_dotenv()

bp = Blueprint("routes", __name__)
openai_client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
api_bearer_token = os.environ.get("NOFOS_API_BEARER_TOKEN")

# =============================================================================
# Constants / configuration
# =============================================================================

CACHE_MAXSIZE = 500
CACHE_TTL_SECONDS = 60 * 60 * 24
OPENAI_MODEL = "gpt-5.4-mini"

# nofo_uuid -> nofo dict, auto-expires after ttl seconds
_NOFO_CACHE: TTLCache[str, dict[str, Any]] = TTLCache(
    maxsize=CACHE_MAXSIZE,  # cap memory growth
    ttl=CACHE_TTL_SECONDS,  # links can live for 24 hours
)

# =============================================================================
# Helper functions
# =============================================================================


def _find_section_and_subsection(nofo: dict[str, Any], subsection_html_id: str):
    """
    Returns (section, subsection) if found, else None.
    """
    for section in nofo.get("sections", []) or []:
        for subsection in section.get("subsections", []) or []:
            if (subsection.get("html_id") or "") == subsection_html_id:
                return section, subsection
    return None


def _get_nofo_or_redirect(nofo_uuid: str):
    nofo = _NOFO_CACHE.get(nofo_uuid)
    if not nofo:
        flash("That NOFO link has expired (or was never uploaded).")
        return None, redirect(url_for("routes.index"))
    return nofo, None


def _get_subsection_or_redirect(
    nofo: dict[str, Any], nofo_uuid: str, subsection_html_id: str
):
    """
    For HTML routes: return ((section, subsection), None) OR (None, redirect_response)
    so you keep flash+redirect UX.
    """
    found = _find_section_and_subsection(nofo, subsection_html_id)
    if not found:
        flash("That subsection was not found in this NOFO.")
        return None, redirect(url_for("routes.nofo_view", nofo_uuid=nofo_uuid))
    return found, None


def _get_nofo_or_404(nofo_uuid: str) -> dict[str, Any]:
    """
    For API/Ajax routes: return NOFO or raise a 404.
    """
    nofo = _NOFO_CACHE.get(nofo_uuid)
    if not nofo:
        abort(404, description="Expired NOFO")
    return nofo


def _get_subsection_or_404(
    nofo: dict[str, Any], subsection_html_id: str
) -> tuple[dict[str, Any], dict[str, Any]]:
    """
    For API/Ajax routes: return (section, subsection) or raise a 404.
    """
    found = _find_section_and_subsection(nofo, subsection_html_id)
    if not found:
        abort(404, description="Subsection not found")
    return found


# =============================================================================
# Routes (HTML pages)
# =============================================================================


@bp.get("/")
def index():
    return render_template("index.html")


@bp.post("/lookup")
def lookup():
    nofo_id_string = (request.form.get("nofo_id") or "").strip()
    if not nofo_id_string:
        flash("Enter a NOFO URL or UUID.")
        return redirect(url_for("routes.index"))

    try:
        nofo_uuid = extract_nofo_uuid(nofo_id_string)
    except ValueError:
        flash("That doesn’t look like a valid NOFO URL or UUID.")
        return redirect(url_for("routes.index"))

    try:
        payload = fetch_nofo_from_api(nofo_uuid, api_bearer_token)
    except FileNotFoundError:
        flash("NOFO not found (404). Check the URL/UUID and try again.")
        return redirect(url_for("routes.index"))
    except Exception as e:
        # keep the UX friendly but still debuggable in logs
        current_app.logger.exception("NOFO API lookup failed")
        flash("Couldn’t fetch that NOFO right now. Please try again.")
        return redirect(url_for("routes.index"))

    error = validate_nofo_minimal(payload)
    if error:
        flash(f"Invalid NOFO JSON from API: {error}")
        return redirect(url_for("routes.index"))

    normalized_nofo = normalize_nofo(payload)
    nofo_uuid = normalized_nofo["id"]
    _NOFO_CACHE[nofo_uuid] = normalized_nofo

    return redirect(url_for("routes.nofo_view", nofo_uuid=nofo_uuid, lookup=True))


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

    normalized_nofo = normalize_nofo(payload)
    nofo_uuid = normalized_nofo["id"]
    _NOFO_CACHE[nofo_uuid] = normalized_nofo

    return redirect(url_for("routes.nofo_view", nofo_uuid=nofo_uuid))


@bp.get("/nofo/<nofo_uuid>")
def nofo_view(nofo_uuid: str):
    nofo, resp = _get_nofo_or_redirect(nofo_uuid)
    if resp:
        return resp

    is_lookup = (request.args.get("lookup") or "").strip() or None

    # Note: this function mutates the NOFO (adds "fkscore" to subsections)
    add_fkscore_to_subsections(nofo)

    return render_template(
        "nofo.html",
        nofo_uuid=nofo_uuid,
        nofo=nofo,
        sections=nofo.get("sections", []),
        is_lookup=is_lookup,
    )


@bp.get("/nofo/<nofo_uuid>/sorted")
def nofo_sorted_view(nofo_uuid: str):
    nofo, resp = _get_nofo_or_redirect(nofo_uuid)
    if resp:
        return resp

    groups = group_subsections_by_fk_readability(nofo)

    return render_template(
        "nofo_sorted.html",
        nofo=nofo,
        nofo_uuid=nofo_uuid,
        groups=groups,
    )


@bp.get("/nofo/<nofo_uuid>/subsection/<subsection_html_id>")
def subsection_view(nofo_uuid: str, subsection_html_id: str):
    nofo, resp = _get_nofo_or_redirect(nofo_uuid)
    if resp:
        return resp

    found, resp = _get_subsection_or_redirect(nofo, nofo_uuid, subsection_html_id)
    if resp:
        return resp

    section, subsection = found

    back_to = request.args.get("back_to", "nofo_view")

    return render_template(
        "subsection.html",
        nofo_uuid=nofo_uuid,
        nofo=nofo,
        section=section,
        subsection=subsection,
        back_to=back_to,
        preset_prompts=preset_prompts_as_json(),
        default_prompt_key=DEFAULT_PROMPT_KEY,
        max_custom_prompt_char_length=MAX_CUSTOM_PROMPT_CHAR_LENGTH,
    )


# =============================================================================
# Routes (Ajax / API)
# =============================================================================


@bp.post("/nofo/<nofo_uuid>/subsection/<subsection_html_id>/query")
@ajax_only
def subsection_query(nofo_uuid: str, subsection_html_id: str):
    nofo = _get_nofo_or_404(nofo_uuid)
    _, subsection = _get_subsection_or_404(nofo, subsection_html_id)

    body = (subsection.get("body") or "").strip()
    if not body:
        return "No body text", 400

    fkscore = (request.form.get("fkscore") or "").strip()
    reading_level = (request.form.get("reading_level") or "").strip()

    prompt_key = request.form.get("prompt_key")
    prompt_text = request.form.get("prompt")

    _, prompt_text = get_prompt(prompt_key, prompt_text)

    if not prompt_text:
        return "No prompt text", 400

    if len(prompt_text) > MAX_CUSTOM_PROMPT_CHAR_LENGTH:
        return "Custom prompt is too long", 400

    final_prompt = build_final_prompt(
        body=body,
        fkscore=fkscore,
        reading_level=reading_level,
        instruction=prompt_text,
    )

    if current_app.debug:
        current_app.logger.debug(
            "\n" + "=" * 80 + "\nFINAL PROMPT\n" + "=" * 80 + "\n%s\n",
            final_prompt,
        )

    def stream():
        with openai_client.responses.stream(
            model=OPENAI_MODEL, input=final_prompt, reasoning={"effort": "medium"}
        ) as response:
            for event in response:
                if event.type == "response.output_text.delta":
                    yield event.delta
            yield "\n"

    return Response(stream_with_context(stream()), mimetype="text/plain")


@bp.post("/render-markdown")
@ajax_only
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
