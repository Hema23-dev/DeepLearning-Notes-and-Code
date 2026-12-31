"""Environment-aware Flask configuration classes."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Final

from app.utils.constants import MAX_IMAGE_SIZE_BYTES

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover - dotenv is installed via requirements.txt
    pass

BASE_DIR: Final[Path] = Path(__file__).resolve().parent.parent
DEFAULT_MODEL_PATH: Final[Path] = BASE_DIR / "app" / "ml_models" / "cifar10_ann_model.h5"


def _as_bool(value: str | None, default: bool = False) -> bool:
    """Convert an environment variable string into a boolean."""
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class BaseConfig:
    """Shared base configuration."""

    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dev-insecure-change-me-in-production")
    FLASK_ENV: str = os.environ.get("FLASK_ENV", "development").lower()
    DEBUG: bool = False
    TESTING: bool = False

    MAX_CONTENT_LENGTH: int = MAX_IMAGE_SIZE_BYTES
    MODEL_PATH: Path = Path(os.environ.get("MODEL_PATH", str(DEFAULT_MODEL_PATH))).expanduser()
    LOG_LEVEL: str = os.environ.get("LOG_LEVEL", "INFO")

    # When True, app startup raises if the model file cannot be loaded.
    REQUIRE_MODEL_ON_STARTUP: bool = _as_bool(os.environ.get("REQUIRE_MODEL_ON_STARTUP"), default=False)

    # Cookie hardening defaults.
    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = "Lax"
    JSON_SORT_KEYS: bool = False


class DevelopmentConfig(BaseConfig):
    """Local development configuration."""

    FLASK_ENV: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = os.environ.get("LOG_LEVEL", "DEBUG")
    REQUIRE_MODEL_ON_STARTUP: bool = _as_bool(os.environ.get("REQUIRE_MODEL_ON_STARTUP"), default=False)


class ProductionConfig(BaseConfig):
    """Production configuration with debug disabled and stricter startup checks."""

    FLASK_ENV: str = "production"
    DEBUG: bool = False
    SESSION_COOKIE_SECURE: bool = True
    LOG_LEVEL: str = os.environ.get("LOG_LEVEL", "INFO")
    REQUIRE_MODEL_ON_STARTUP: bool = _as_bool(os.environ.get("REQUIRE_MODEL_ON_STARTUP"), default=True)


class TestingConfig(BaseConfig):
    """Pytest configuration."""

    FLASK_ENV: str = "testing"
    DEBUG: bool = False
    TESTING: bool = True
    LOG_LEVEL: str = "WARNING"
    REQUIRE_MODEL_ON_STARTUP: bool = False


CONFIG_MAP: Final[dict[str, type[BaseConfig]]] = {
    "development": DevelopmentConfig,
    "dev": DevelopmentConfig,
    "production": ProductionConfig,
    "prod": ProductionConfig,
    "testing": TestingConfig,
    "test": TestingConfig,
}


def get_config(config_name: str | None = None) -> type[BaseConfig]:
    """Resolve a configuration class from an explicit name or ``FLASK_ENV``.

    Args:
        config_name: Optional environment key (``development``, ``production``, ``testing``).

    Returns:
        Matching configuration class.
    """
    env_key = (config_name or os.environ.get("FLASK_ENV") or "development").strip().lower()
    return CONFIG_MAP.get(env_key, DevelopmentConfig)
