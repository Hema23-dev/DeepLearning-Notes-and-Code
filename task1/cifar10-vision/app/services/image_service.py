"""In-memory image validation and preprocessing service."""

from __future__ import annotations

import io
from typing import TYPE_CHECKING

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.utils.constants import (
    ALLOWED_EXTENSIONS,
    ALLOWED_PILLOW_FORMATS,
    EXPECTED_BATCH_SHAPE,
    IMAGE_SIZE,
    MAX_IMAGE_SIZE_BYTES,
    MAX_IMAGE_SIZE_MB,
)

if TYPE_CHECKING:
    from werkzeug.datastructures import FileStorage


class ImageValidationError(Exception):
    """Raised when an uploaded image fails validation or preprocessing."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_extension(filename: str) -> str:
    """Validate that a filename has a supported image extension.

    Args:
        filename: Original client filename.

    Returns:
        Lowercase extension without the leading dot.

    Raises:
        ImageValidationError: HTTP 400 if filename is blank, or 415 if unsupported.
    """
    cleaned = (filename or "").strip()
    if not cleaned:
        raise ImageValidationError("Please choose an image file before predicting.", status_code=400)

    if "." not in cleaned:
        raise ImageValidationError(
            "Unsupported file type. Please upload a PNG, JPG, JPEG, or WebP image.",
            status_code=415,
        )

    extension = cleaned.rsplit(".", 1)[1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        allowed_list = ", ".join(sorted(ext.upper() for ext in ALLOWED_EXTENSIONS))
        raise ImageValidationError(
            f"Unsupported file type '.{extension}'. Allowed formats: {allowed_list}.",
            status_code=415,
        )

    return extension


def preprocess_bytes(raw_bytes: bytes) -> np.ndarray:
    """Validate raw image bytes and convert them into model input tensor shape.

    Preprocessing matches training: open with Pillow, convert to RGB, resize to
    32x32, cast to float32, scale by 1/255.0, and add a batch dimension so the
    output shape is ``(1, 32, 32, 3)``.

    Args:
        raw_bytes: Image bytes read into memory.

    Returns:
        Float32 NumPy array of shape ``(1, 32, 32, 3)`` with values in ``[0.0, 1.0]``.

    Raises:
        ImageValidationError: On empty payload, oversized payload, unsupported format,
            or corrupt/unreadable image data.
    """
    if not raw_bytes:
        raise ImageValidationError("The uploaded file is empty. Please select a valid image.", status_code=400)

    if len(raw_bytes) > MAX_IMAGE_SIZE_BYTES:
        raise ImageValidationError(
            f"File is too large. Maximum allowed size is {MAX_IMAGE_SIZE_MB} MB.",
            status_code=413,
        )

    # First pass: verify image integrity without decoding the entire pixel buffer.
    try:
        with Image.open(io.BytesIO(raw_bytes)) as probe:
            img_format = (probe.format or "").upper()
            if img_format not in ALLOWED_PILLOW_FORMATS:
                allowed_list = ", ".join(sorted(ALLOWED_PILLOW_FORMATS))
                raise ImageValidationError(
                    f"Unsupported image content ({img_format or 'unknown'}). Allowed formats: {allowed_list}.",
                    status_code=415,
                )
            probe.verify()
    except ImageValidationError:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        raise ImageValidationError(
            "We couldn't read that image. It may be corrupt or not a real image file.",
            status_code=400,
        ) from exc

    # Second pass: decode, normalize orientation, convert to RGB, resize, and scale.
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img = ImageOps.exif_transpose(img)
            img = img.convert("RGB")
            img = img.resize(IMAGE_SIZE, resample=Image.Resampling.BILINEAR)
            array = np.asarray(img, dtype=np.float32) / 255.0
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError(
            "Failed to process the image. Please try another PNG, JPG, JPEG, or WebP file.",
            status_code=400,
        ) from exc

    batch = np.expand_dims(array, axis=0).astype(np.float32, copy=False)
    if batch.shape != EXPECTED_BATCH_SHAPE:
        raise ImageValidationError("Unexpected image tensor dimensions after preprocessing.", status_code=400)

    return batch


def preprocess_image(file_storage: FileStorage | None) -> np.ndarray:
    """Validate and preprocess a Flask ``FileStorage`` upload entirely in memory.

    Args:
        file_storage: Uploaded file object from ``request.files.get("image")``.

    Returns:
        Float32 NumPy array of shape ``(1, 32, 32, 3)``.

    Raises:
        ImageValidationError: If validation or decoding fails.
    """
    if file_storage is None:
        raise ImageValidationError("No image file was provided. Please select an image first.", status_code=400)

    validate_extension(file_storage.filename or "")

    # Read up to MAX + 1 bytes so oversized streams are rejected immediately in memory.
    raw_bytes = file_storage.stream.read(MAX_IMAGE_SIZE_BYTES + 1)
    if len(raw_bytes) > MAX_IMAGE_SIZE_BYTES:
        raise ImageValidationError(
            f"File is too large. Maximum allowed size is {MAX_IMAGE_SIZE_MB} MB.",
            status_code=413,
        )

    return preprocess_bytes(raw_bytes)
