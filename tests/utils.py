"""Utility functions for common testing operations."""

import logging
from typing import List


def assert_max_log_level(logs: List[logging.LogRecord], level: int | str):
    """Check that all entries in `logs` have a level less than or equal to `level`."""
    if isinstance(level, str):
        level = getattr(logging, level)

    for rec in logs:
        assert rec.levelno <= level
