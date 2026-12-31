"""Flask application factory for CIFAR-10 Vision."""

from __future__ import annotations

from flask import Flask, Response, jsonify, request
from werkzeug.exceptions import RequestEntityTooLarge

from app.config import get_config
from app.routes import api_bp, main_bp
from app.services.model_service import ModelLoadError, model_service
from app.utils.constants import MAX_IMAGE_SIZE_MB
from app.utils.logger import configure_logging, get_logger

logger = get_logger(__name__)


def _register_security_headers(app: Flask) -> None:
    """Attach standard security headers to every HTTP response."""

    @app.after_request
    def apply_headers(response: Response) -> Response:
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "img-src 'self' data: blob:; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "script-src 'self'; "
            "connect-src 'self'; "
            "frame-ancestors 'none'; "
            "base-uri 'self';"
        )
        return response


def _register_error_handlers(app: Flask) -> None:
    """Return consistent JSON errors for API failures and oversized uploads."""

    @app.errorhandler(RequestEntityTooLarge)
    def handle_file_too_large(_error: RequestEntityTooLarge) -> tuple[Response, int]:
        return (
            jsonify(
                {
                    "success": False,
                    "error": f"File is too large. Maximum allowed size is {MAX_IMAGE_SIZE_MB} MB.",
                }
            ),
            413,
        )

    @app.errorhandler(404)
    def handle_not_found(_error: Exception) -> tuple[Response, int] | tuple[str, int]:
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": "API endpoint not found."}), 404
        return "Page not found.", 404

    @app.errorhandler(405)
    def handle_method_not_allowed(_error: Exception) -> tuple[Response, int]:
        return jsonify({"success": False, "error": "HTTP method not allowed."}), 405

    @app.errorhandler(500)
    def handle_server_error(_error: Exception) -> tuple[Response, int]:
        logger.exception("Unhandled server error")
        return jsonify({"success": False, "error": "Internal server error. Please try again."}), 500


def create_app(
    config_name: str | None = None,
    *,
    load_model_on_startup: bool | None = None,
) -> Flask:
    """Create and configure the CIFAR-10 Vision Flask application.

    Args:
        config_name: Optional environment key (``development``, ``production``, ``testing``).
        load_model_on_startup: Override whether to load the Keras model during factory setup.

    Returns:
        Configured ``Flask`` application instance.
    """
    app = Flask(__name__, template_folder="templates", static_folder="static")
    config_cls = get_config(config_name)
    app.config.from_object(config_cls)

    configure_logging(app)

    if app.config.get("FLASK_ENV") == "production" and app.config.get("SECRET_KEY") == "dev-insecure-change-me-in-production":
        logger.warning("SECRET_KEY is using the default dev placeholder; set SECRET_KEY in your environment.")

    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp)
    _register_security_headers(app)
    _register_error_handlers(app)

    should_load = (not app.config.get("TESTING", False)) if load_model_on_startup is None else load_model_on_startup
    if should_load:
        model_path = app.config["MODEL_PATH"]
        try:
            model_service.load_model(model_path)
        except ModelLoadError as exc:
            logger.error("STARTUP ERROR: %s", exc)
            if app.config.get("REQUIRE_MODEL_ON_STARTUP", False):
                raise

    return app
