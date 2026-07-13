# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Utility functions for common testing operations."""

from dataclasses import fields
from functools import reduce
import logging
from pathlib import Path
from typing import List

import numpy as np
import numpy.testing as npt

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.sysdata.field import Field
from ansys.zemax.opticstudio.sysdata.wavelength import Wavelength
from ansys.zemax.opticstudio.task import Task
from ansys.zemax.opticstudio.utilities.data import BaseFrozenData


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


def assert_entries_in_data_str(data_str: str, dc_type: type[BaseFrozenData]):
    for f in fields(dc_type):
        formatted_name = dc_type.format_name(f.name)
        if f.name not in dc_type._exclude_from_auto_str:
            assert formatted_name in data_str


def assert_max_at_center(arr: np.ndarray, off: int = 0):
    center = tuple(dim // 2 - off for dim in arr.shape)
    assert np.unravel_index(np.argmax(arr), arr.shape) == center


def assert_no_nan_or_inf(arr: np.ndarray):
    """Check that there are no NaN or infinite values in `arr`."""
    npt.assert_(np.isfinite(arr).all(), "Data array contains NaN or inf values.")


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
    task.reset_settings()

    # ... but import the JSON file so that they should get changed
    # back to the prior setting values.
    task.import_settings(temp_file)
    final_settings = task.settings_view.asdict()

    assert initial_settings == final_settings


def assert_task_output_serialization_correct(task: Task, tpath: Path, **kwargs):
    """Check that serializing the result of `task.run` works correctly."""
    assert task.is_open

    out = task.run(**kwargs)

    out.save(tpath)

    restored_out = zmx.results.load_output(tpath)

    assert restored_out == out


def assert_task_output_generate_plot_image(task: Task, tpath: Path, **kwargs):
    """Check that serializing the result of `task.run` works correctly."""
    assert task.is_open

    out = task.run()

    import matplotlib.pyplot as plt

    backend = plt.get_backend()
    if "tk" in backend.lower():
        import tkinter

        try:
            out.save_plot(tpath, **kwargs)
            assert tpath.is_file()
        except tkinter.TclError:
            # Sometimes tests which use this function fail spuriously with
            # this error, so we just skip in that case.
            pass
    else:
        out.save_plot(tpath, **kwargs)
        assert tpath.is_file()


def assert_task_output_generate_pyvista_plot_image(task: Task, tpath: Path, **kwargs):
    """Check that serializing the result of `task.run` works correctly."""
    assert task.is_open

    out = task.run()
    out.save_pvplot(tpath, **kwargs)
    assert tpath.is_file()


def evaluate_lazy_settings(settings: dict[str], opsys):
    return {
        name: (
            reduce(getattr, value.split(".")[1:], opsys)
            if isinstance(value, str) and value.startswith("opsys.")
            else value
        )
        for name, value in settings.items()
    }


def get_expected_fields(settings: dict[str], opsys: zmx.typing.SeqSystem):
    if sfield := settings.get("field"):
        if sfield == "all":
            return tuple(opsys.system_data.fields)
        elif isinstance(sfield, Field):
            return (sfield,)
        return (opsys.get_field(sfield),)
    return tuple(opsys.system_data.fields)


def get_expected_waves(settings: dict[str], opsys: zmx.typing.SeqSystem | zmx.typing.NscSystem):
    if swave := settings.get("wave"):
        if swave == "all":
            return tuple(opsys.system_data.wavelengths)
        elif isinstance(swave, Wavelength):
            return (swave,)
        return (opsys.get_wavelength(swave),)
    return tuple(opsys.system_data.wavelengths)
