"""Singleton Keras model loader and inference service."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from app.utils.constants import CIFAR10_CLASSES, EXPECTED_BATCH_SHAPE
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ModelLoadError(RuntimeError):
    """Raised when the trained Keras model file is missing or cannot be loaded."""


class ModelInferenceError(RuntimeError):
    """Raised when prediction fails at runtime."""


@dataclass(frozen=True)
class PredictionResult:
    """Structured prediction returned by ``ModelService.predict``."""

    predicted_class: str
    confidence: float
    probabilities: dict[str, float]
    inference_ms: float


class ModelService:
    """Thread-safe singleton wrapper around the CIFAR-10 Keras ANN model."""

    def __init__(self) -> None:
        self._model: Any = None
        self._model_path: Path | None = None
        self._lock = threading.Lock()

    @property
    def is_loaded(self) -> bool:
        """Return ``True`` when a model is ready for inference."""
        return self._model is not None

    @property
    def model_path(self) -> Path | None:
        """Return the resolved path of the loaded model, if any."""
        return self._model_path

    def load_model(self, model_path: str | Path) -> None:
        """Load the trained Keras ``.h5`` model once into memory.

        Args:
            model_path: Filesystem path to ``cifar10_ann_model.h5``.

        Raises:
            ModelLoadError: If the file does not exist or fails to deserialize.
        """
        resolved = Path(model_path).expanduser().resolve()

        with self._lock:
            if self._model is not None and self._model_path == resolved:
                return

            if not resolved.is_file():
                raise ModelLoadError(
                    f"Trained model file not found at '{resolved}'. "
                    "Copy your 'cifar10_ann_model.h5' file into 'app/ml_models/' "
                    "or set the MODEL_PATH environment variable."
                )

            try:
                import tensorflow as tf

                logger.info("Loading Keras model from %s", resolved)
                started = time.perf_counter()
                # compile=False skips optimizer deserialization while keeping exact inference weights.
                loaded = tf.keras.models.load_model(str(resolved), compile=False)
                # Warm up the graph once with a dummy batch so the first user request is fast.
                dummy = np.zeros(EXPECTED_BATCH_SHAPE, dtype=np.float32)
                loaded.predict(dummy, verbose=0)
                elapsed_ms = (time.perf_counter() - started) * 1000.0
            except Exception as exc:
                raise ModelLoadError(
                    f"Failed to load Keras model from '{resolved}': {exc}"
                ) from exc

            self._model = loaded
            self._model_path = resolved
            logger.info("Model loaded and warmed up in %.1f ms", elapsed_ms)

    def set_model_for_testing(self, model: Any, model_path: Path | None = None) -> None:
        """Inject a lightweight stub model for unit tests."""
        with self._lock:
            self._model = model
            self._model_path = model_path

    def clear_model(self) -> None:
        """Release the loaded model reference (primarily for tests)."""
        with self._lock:
            self._model = None
            self._model_path = None

    def predict(self, image_batch: np.ndarray) -> PredictionResult:
        """Run inference on a single preprocessed image tensor.

        Args:
            image_batch: Float32 NumPy array of shape ``(1, 32, 32, 3)``.

        Returns:
            ``PredictionResult`` containing top class, confidence %, all 10 class
            probabilities (as percentages), and inference latency in milliseconds.

        Raises:
            ModelLoadError: If no model is currently loaded.
            ModelInferenceError: If the tensor shape is invalid or prediction errors out.
        """
        if self._model is None:
            raise ModelLoadError(
                "Prediction model is not loaded. Place 'cifar10_ann_model.h5' in "
                "'app/ml_models/' and restart the server."
            )

        if image_batch.shape != EXPECTED_BATCH_SHAPE:
            raise ModelInferenceError(
                f"Expected input shape {EXPECTED_BATCH_SHAPE}, got {image_batch.shape}."
            )

        try:
            started = time.perf_counter()
            raw_predictions = self._model.predict(image_batch, verbose=0)
            inference_ms = (time.perf_counter() - started) * 1000.0

            probs = np.asarray(raw_predictions[0], dtype=np.float64)
            if probs.shape != (len(CIFAR10_CLASSES),):
                raise ValueError(
                    f"Model returned {probs.shape[0] if probs.ndim else 0} outputs; "
                    f"expected {len(CIFAR10_CLASSES)}."
                )

            # Ensure probabilities stay finite and non-negative.
            if not np.all(np.isfinite(probs)):
                raise ValueError("Model returned non-finite probability values.")

            top_index = int(np.argmax(probs))
            predicted_class = CIFAR10_CLASSES[top_index]
            confidence = round(float(probs[top_index]) * 100.0, 2)

            probabilities: dict[str, float] = {
                class_name: round(float(probs[idx]) * 100.0, 2)
                for idx, class_name in enumerate(CIFAR10_CLASSES)
            }
        except ModelLoadError:
            raise
        except Exception as exc:
            logger.exception("Model inference failed")
            raise ModelInferenceError("Unable to classify this image right now.") from exc

        logger.info(
            "Prediction complete: class=%s confidence=%.2f%% inference_ms=%.1f",
            predicted_class,
            confidence,
            inference_ms,
        )

        return PredictionResult(
            predicted_class=predicted_class,
            confidence=confidence,
            probabilities=probabilities,
            inference_ms=round(inference_ms, 2),
        )


# Module-level singleton shared across blueprints.
model_service = ModelService()
