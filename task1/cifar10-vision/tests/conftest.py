"""Shared pytest fixtures for CIFAR-10 Vision."""

from __future__ import annotations

import io
from typing import Any

import numpy as np
import pytest
from PIL import Image

from app import create_app
from app.services.model_service import model_service


class StubModel:
    """Lightweight deterministic model stub returning a valid 10-class softmax vector."""

    def predict(self, batch: np.ndarray, verbose: int = 0) -> np.ndarray:
        assert batch.shape == (1, 32, 32, 3)
        # Produce deterministic probabilities summing to 1.0 with index 8 ("ship") highest.
        probs = np.array(
            [[0.02, 0.03, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.85, 0.04]],
            dtype=np.float32,
        )
        return probs


@pytest.fixture()
def app():
    """Create a Flask test app without requiring the real .h5 model file."""
    application = create_app("testing", load_model_on_startup=False)
    model_service.set_model_for_testing(StubModel())
    yield application
    model_service.clear_model()


@pytest.fixture()
def client(app: Any):
    """Return a Flask test client."""
    return app.test_client()


@pytest.fixture()
def sample_png_bytes() -> bytes:
    """Generate a valid in-memory RGB PNG image."""
    buf = io.BytesIO()
    Image.new("RGB", (64, 48), color=(34, 211, 238)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture()
def sample_rgba_png_bytes() -> bytes:
    """Generate a valid in-memory RGBA PNG image to verify RGB conversion."""
    buf = io.BytesIO()
    Image.new("RGBA", (80, 80), color=(124, 58, 237, 180)).save(buf, format="PNG")
    return buf.getvalue()
