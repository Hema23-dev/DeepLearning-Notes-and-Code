"""Prediction API blueprint."""

from __future__ import annotations

from flask import Blueprint, Response, jsonify, request
from werkzeug.exceptions import HTTPException

from app.services.image_service import ImageValidationError, preprocess_image
from app.services.model_service import ModelInferenceError, ModelLoadError, model_service
from app.utils.logger import get_logger

api_bp = Blueprint("api", __name__, url_prefix="/api")
logger = get_logger(__name__)


@api_bp.post("/predict")
def predict() -> tuple[Response, int]:
    """Classify an uploaded image across the 10 CIFAR-10 categories.

    Expects a ``multipart/form-data`` request with field name ``image``.
    Images are processed solely in memory and immediately discarded.
    """
    try:
        image_batch = preprocess_image(request.files.get("image"))
        result = model_service.predict(image_batch)
    except ImageValidationError as exc:
        logger.warning("Rejected upload (%d): %s", exc.status_code, exc.message)
        return jsonify({"success": False, "error": exc.message}), exc.status_code
    except ModelLoadError as exc:
        logger.error("Prediction requested without loaded model: %s", exc)
        return (
            jsonify(
                {
                    "success": False,
                    "error": (
                        "Model is not loaded yet. Place 'cifar10_ann_model.h5' in "
                        "'app/ml_models/' and restart the server."
                    ),
                }
            ),
            500,
        )
    except HTTPException:
        # Let Flask's registered error handlers return proper 413/4xx JSON responses.
        raise
    except ModelInferenceError as exc:
        return jsonify({"success": False, "error": str(exc)}), 500
    except Exception:
        logger.exception("Unexpected error during /api/predict")
        return jsonify({"success": False, "error": "An unexpected error occurred while predicting."}), 500

    return (
        jsonify(
            {
                "success": True,
                "predicted_class": result.predicted_class,
                "confidence": result.confidence,
                "probabilities": result.probabilities,
                "inference_ms": result.inference_ms,
            }
        ),
        200,
    )
