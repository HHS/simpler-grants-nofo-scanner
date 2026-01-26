from flask import Flask, current_app, render_template
from werkzeug.exceptions import HTTPException


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(HTTPException)
    def handle_http_exception(e: HTTPException):
        return (
            render_template(
                "errors/error.html",
                code=e.code,
                name=e.name,
                description=e.description,
            ),
            e.code,
        )

    @app.errorhandler(Exception)
    def handle_exception(e: Exception):
        if current_app.debug:
            # Let Flask show the full traceback
            raise e
        # Catch-all for non-HTTP exceptions => 500
        return render_template("errors/500.html"), 500
