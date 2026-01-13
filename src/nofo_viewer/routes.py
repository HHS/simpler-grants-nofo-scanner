from __future__ import annotations

import json
import uuid
from typing import Any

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
    _NOFO_CACHE[token] = payload  # <-- stored with TTL

    return redirect(url_for("routes.nofo_view", token=token))


@bp.get("/nofo/<token>")
def nofo_view(token: str):
    nofo = _NOFO_CACHE.get(token)
    if not nofo:
        flash("That NOFO link has expired (or was never uploaded).")
        return redirect(url_for("routes.index"))

    sections = sorted(nofo.get("sections", []), key=lambda s: s.get("order", 0))
    for s in sections:
        s["subsections"] = sorted(
            s.get("subsections", []), key=lambda ss: ss.get("order", 0)
        )

    return render_template("nofo.html", nofo=nofo, sections=sections)
