"""Logging configuration for CIFAR-10 Vision."""

from __future__ import annotations

import logging
import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from flask import Flask

LOG_FORMAT = "[%(asctime)s] %(levelname)s %(name)s: %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def configure_logging(app: Flask) -> None:
    """Configure structured console logging on the Flask application.

    Args:
        app: The Flask application instance.
    """
    level_name = str(app.config.get("LOG_LEVEL", "INFO")).upper()
    level = getattr(logging, level_name, logging.INFO)

    formatter = logging.Formatter(fmt=LOG_FORMAT, datefmt=DATE_FORMAT)

    handler = logging.StreamHandler(stream=sys.stdout)
    handler.setLevel(level)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger("cifar10_vision")
    root_logger.setLevel(level)
    if not root_logger.handlers:
        root_logger.addHandler(handler)
    root_logger.propagate = False

    app.logger.setLevel(level)


def get_logger(name: str) -> logging.Logger:
    """Return a namespaced logger under the ``cifar10_vision`` hierarchy.

    Args:
        name: Usually ``__name__`` of the calling module.

    Returns:
        Configured ``logging.Logger`` instance.
    """
    short_name = name if name.startswith("cifar10_vision") else f"cifar10_vision.{name}"
    return logging.getLogger(short_name)
