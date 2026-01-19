from functools import wraps

from flask import request


def ajax_only(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if request.headers.get("X-Requested-With") != "XMLHttpRequest":
            return "This endpoint is for Ajax requests only.", 400
        return fn(*args, **kwargs)

    return wrapper
