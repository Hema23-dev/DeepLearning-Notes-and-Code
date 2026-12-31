"""Unit tests for in-memory image validation and preprocessing."""

from __future__ import annotations

import io

import numpy as np
import pytest
from PIL import Image

from app.services.image_service import ImageValidationError, preprocess_bytes, validate_extension
from app.utils.constants import EXPECTED_BATCH_SHAPE, MAX_IMAGE_SIZE_BYTES


def test_preprocess_valid_rgb_png(sample_png_bytes: bytes) -> None:
    batch = preprocess_bytes(sample_png_bytes)
    assert batch.shape == EXPECTED_BATCH_SHAPE
    assert batch.dtype == np.float32
    assert float(batch.min()) >= 0.0
    assert float(batch.max()) <= 1.0


def test_preprocess_converts_rgba_and_grayscale_to_rgb(sample_rgba_png_bytes: bytes) -> None:
    rgba_batch = preprocess_bytes(sample_rgba_png_bytes)
    assert rgba_batch.shape == EXPECTED_BATCH_SHAPE

    gray_buf = io.BytesIO()
    Image.new("L", (50, 50), color=128).save(gray_buf, format="JPEG")
    gray_batch = preprocess_bytes(gray_buf.getvalue())
    assert gray_batch.shape == EXPECTED_BATCH_SHAPE
    assert np.isclose(float(gray_batch.mean()), 128.0 / 255.0, atol=0.02)


def test_preprocess_accepts_webp() -> None:
    buf = io.BytesIO()
    Image.new("RGB", (40, 40), color=(245, 194, 107)).save(buf, format="WEBP")
    batch = preprocess_bytes(buf.getvalue())
    assert batch.shape == EXPECTED_BATCH_SHAPE
    assert batch.dtype == np.float32


def test_preprocess_rejects_empty_bytes() -> None:
    with pytest.raises(ImageValidationError) as exc_info:
        preprocess_bytes(b"")
    assert exc_info.value.status_code == 400


def test_preprocess_rejects_corrupt_bytes() -> None:
    with pytest.raises(ImageValidationError) as exc_info:
        preprocess_bytes(b"this-is-not-a-valid-image-file")
    assert exc_info.value.status_code == 400


def test_preprocess_rejects_unsupported_gif_content() -> None:
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), color=(0, 0, 0)).save(buf, format="GIF")
    with pytest.raises(ImageValidationError) as exc_info:
        preprocess_bytes(buf.getvalue())
    assert exc_info.value.status_code == 415


def test_preprocess_rejects_oversized_payload() -> None:
    oversized = b"x" * (MAX_IMAGE_SIZE_BYTES + 1)
    with pytest.raises(ImageValidationError) as exc_info:
        preprocess_bytes(oversized)
    assert exc_info.value.status_code == 413


@pytest.mark.parametrize("filename,expected", [("cat.PNG", "png"), ("car.jpg", "jpg"), ("dog.jpeg", "jpeg"), ("ship.webp", "webp")])
def test_validate_extension_allowed(filename: str, expected: str) -> None:
    assert validate_extension(filename) == expected


@pytest.mark.parametrize("filename", ["notes.txt", "archive.zip", "anim.gif", "noext"])
def test_validate_extension_disallowed(filename: str) -> None:
    with pytest.raises(ImageValidationError) as exc_info:
        validate_extension(filename)
    assert exc_info.value.status_code == 415
