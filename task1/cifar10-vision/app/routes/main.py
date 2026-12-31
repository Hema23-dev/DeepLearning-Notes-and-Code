"""Main page and health-check routes."""

from __future__ import annotations

from flask import Blueprint, Response, jsonify, render_template

from app.services.model_service import model_service
from app.utils.constants import (
    CLASS_META,
    LOW_CONFIDENCE_THRESHOLD,
    MAX_IMAGE_SIZE_MB,
    MODEL_TEST_ACCURACY,
)

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def index() -> str:
    """Render the CIFAR-10 Vision single-page interface."""
    return render_template(
        "index.html",
        classes=CLASS_META,
        max_size_mb=MAX_IMAGE_SIZE_MB,
        low_confidence_threshold=LOW_CONFIDENCE_THRESHOLD,
        model_loaded=model_service.is_loaded,
        model_test_accuracy=MODEL_TEST_ACCURACY,
    )


@main_bp.get("/health")
def health() -> tuple[Response, int]:
    """Return service liveness and model readiness status."""
    return jsonify({"status": "ok", "model_loaded": model_service.is_loaded}), 200
