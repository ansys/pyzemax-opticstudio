"""Utility functions for common testing operations."""

import logging
from pathlib import Path
from typing import List

import numpy as np
import numpy.testing as npt

from ansys.zemax.opticstudio.task import Task


def assert_max_log_level(logs: List[logging.LogRecord], level: int | str):
    """Check that all entries in `logs` have a level less than or equal to `level`."""
    if isinstance(level, str):
        level = getattr(logging, level)

    for rec in logs:
        assert rec.levelno <= level


def assert_count_log_level(logs: List[logging.LogRecord], level: int | str, expect_count: int):
    """Check that there are exactly `expect_count` entries in `logs` with `level`."""
    if isinstance(level, str):
        level = getattr(logging, level)

    assert sum(rec.levelno == level for rec in logs) == expect_count


def assert_max_at_center(arr: np.ndarray, off: int = 0):
    center = tuple(dim // 2 - off for dim in arr.shape)
    assert np.unravel_index(np.argmax(arr), arr.shape) == center


def assert_no_nan_or_inf(arr: np.ndarray):
    """Check that there are no NaN or infinite values in `arr`."""
    npt.assert_(np.isfinite(arr).all(), "Data array contains NaN or inf values.")


def assert_equal_task_settings(a: dict[str], b: dict[str]):
    """Check that two dictionaries of settings, from a Task.settings_view, are equal."""
    assert len(a) == len(b)

    for (ka, va), (kb, vb) in zip(a.items(), b.items()):
        assert ka == kb

        assert type(va) == type(vb)
        # If it's a "system component" type object compare name and underlying editor row number
        if (
            hasattr(va, "name")
            and hasattr(va, "number")
            and hasattr(vb, "name")
            and hasattr(vb, "number")
        ):
            assert va.name == vb.name
            assert va.number == vb.number
        # otherwise just compare objects directly
        else:
            assert va == vb


def assert_export_import_task_settings_json(task: Task, tpath: Path, **kwargs):
    """Check that exporting task settings, resetting, then re-importing works as expected."""
    temp_file = tpath / "temp_settings.json"

    assert task.is_open

    # Change a bunch of settings and store in dict format...
    initial_settings = task.settings(**kwargs).asdict()

    # ... then export these to a JSON file.
    task.export_settings(temp_file)
    assert temp_file.is_file()

    # Now reset the settings...
    task.settings_view.reset()

    # ... but import the JSON file so that they should get changed
    # back to the prior setting values.
    task.import_settings(temp_file)
    final_settings = task.settings_view.asdict()

    assert_equal_task_settings(initial_settings, final_settings)
