"""Integration tests for CIFAR-10 Vision Flask routes and API contract."""

from __future__ import annotations

import io
from typing import Any

from app.services.model_service import model_service
from app.utils.constants import CIFAR10_CLASSES, MAX_IMAGE_SIZE_BYTES


def test_index_renders_successfully(client: Any) -> None:
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "CIFAR-10 Vision" in body
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"


def test_health_endpoint(client: Any) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok", "model_loaded": True}


def test_predict_success(client: Any, sample_png_bytes: bytes) -> None:
    resp = client.post(
        "/api/predict",
        data={"image": (io.BytesIO(sample_png_bytes), "test.png")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success"] is True
    assert data["predicted_class"] == "ship"
    assert data["confidence"] == 85.0
    assert isinstance(data["inference_ms"], (int, float))
    assert set(data["probabilities"].keys()) == set(CIFAR10_CLASSES)


def test_predict_missing_file_returns_400(client: Any) -> None:
    resp = client.post("/api/predict", data={}, content_type="multipart/form-data")
    assert resp.status_code == 400
    data = resp.get_json()
    assert data["success"] is False
    assert "error" in data


def test_predict_rejects_non_image_extension_with_415(client: Any) -> None:
    resp = client.post(
        "/api/predict",
        data={"image": (io.BytesIO(b"hello world"), "notes.txt")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 415
    data = resp.get_json()
    assert data["success"] is False


def test_predict_rejects_corrupt_image_with_400(client: Any) -> None:
    resp = client.post(
        "/api/predict",
        data={"image": (io.BytesIO(b"not-really-a-png"), "broken.png")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 400
    data = resp.get_json()
    assert data["success"] is False


def test_predict_rejects_oversized_file_with_413(client: Any) -> None:
    oversized = io.BytesIO(b"\x89PNG" + b"0" * (MAX_IMAGE_SIZE_BYTES + 1024))
    resp = client.post(
        "/api/predict",
        data={"image": (oversized, "huge.png")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 413
    data = resp.get_json()
    assert data["success"] is False


def test_predict_when_model_unloaded_returns_500(client: Any, sample_png_bytes: bytes) -> None:
    model_service.clear_model()
    resp = client.post(
        "/api/predict",
        data={"image": (io.BytesIO(sample_png_bytes), "test.png")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 500
    data = resp.get_json()
    assert data["success"] is False
    assert "cifar10_ann_model.h5" in data["error"]
