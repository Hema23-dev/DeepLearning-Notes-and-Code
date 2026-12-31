"""Application-wide constants for CIFAR-10 Vision."""

from __future__ import annotations

from typing import Final

# Exact class order matching Task1_ANN_Colored_Image.ipynb and model softmax output.
CIFAR10_CLASSES: Final[tuple[str, ...]] = (
    "airplane",
    "automobile",
    "bird",
    "cat",
    "deer",
    "dog",
    "frog",
    "horse",
    "ship",
    "truck",
)

# Display metadata for each CIFAR-10 class (preserves exact index order).
CLASS_META: Final[list[dict[str, str]]] = [
    {"id": "airplane", "label": "Airplane", "icon": "✈️"},
    {"id": "automobile", "label": "Automobile", "icon": "🚗"},
    {"id": "bird", "label": "Bird", "icon": "🐦"},
    {"id": "cat", "label": "Cat", "icon": "🐱"},
    {"id": "deer", "label": "Deer", "icon": "🦌"},
    {"id": "dog", "label": "Dog", "icon": "🐶"},
    {"id": "frog", "label": "Frog", "icon": "🐸"},
    {"id": "horse", "label": "Horse", "icon": "🐴"},
    {"id": "ship", "label": "Ship", "icon": "🚢"},
    {"id": "truck", "label": "Truck", "icon": "🚚"},
]

# Upload constraints.
ALLOWED_EXTENSIONS: Final[frozenset[str]] = frozenset({"png", "jpg", "jpeg", "webp"})
ALLOWED_PILLOW_FORMATS: Final[frozenset[str]] = frozenset({"PNG", "JPEG", "WEBP"})
MAX_IMAGE_SIZE_MB: Final[int] = 5
MAX_IMAGE_SIZE_BYTES: Final[int] = MAX_IMAGE_SIZE_MB * 1024 * 1024

# Model input dimensions matching training.
IMAGE_SIZE: Final[tuple[int, int]] = (32, 32)
IMAGE_CHANNELS: Final[int] = 3
EXPECTED_BATCH_SHAPE: Final[tuple[int, int, int, int]] = (1, 32, 32, 3)

# UI thresholds and benchmark reference from Task1_ANN_Colored_Image.ipynb.
LOW_CONFIDENCE_THRESHOLD: Final[float] = 50.0
MODEL_TEST_ACCURACY: Final[float] = 54.24
