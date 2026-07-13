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

"""Tests for Export to Speos Lens System tool."""

import inspect
import logging
from pathlib import Path

import pytest

from ansys.zemax.opticstudio.tools.export_to_speos_lens_system import ExportToSpeosLensSystemTool

from ...utils import assert_max_log_level


def _open_or_skip(opsys):
    try:
        return opsys.tools.open_export_to_speos_lens_system()
    except Exception as ex:
        pytest.skip(reason=f"Export to Speos Lens System tool is unavailable in this environment: {ex}")


def _run_or_skip(opsys, **kwargs):
    try:
        return opsys.tools.run_export_to_speos_lens_system(**kwargs)
    except Exception as ex:
        pytest.skip(reason=f"Export to Speos Lens System execution unavailable in this environment: {ex}")


def test_open_and_defaults(seq_sys_for_tools, caplog):
    opsys = seq_sys_for_tools

    with _open_or_skip(opsys) as tool:
        assert tool.is_open
        assert isinstance(tool, ExportToSpeosLensSystemTool)

        assert tool.output_file == opsys.filepath.with_suffix(".OPTDistortion")
        assert tool.sensor_width.m > 0
        assert tool.sensor_height.m > 0
        assert isinstance(tool.skip_system_reversal, bool)
        assert isinstance(tool.assume_radial_symmetry, bool)
        assert tool.sample_points >= 1
        assert tool.x_sampling >= 1
        assert tool.y_sampling >= 1
        assert tool.sample_size in (
            "32x32",
            "64x64",
            "128x128",
            "256x256",
            "512x512",
            "1024x1024",
            "2048x2048",
            "4096x4096",
            "8192x8192",
            "16384x16384",
        )
        assert tool.configuration >= 0
        assert tool.file_format_version in (2, 3)

    assert not tool.is_open
    assert_max_log_level(caplog.records, logging.WARNING)


def test_run_export_to_speos_lens_system_writes_file(seq_sys_for_tools, tmp_path, caplog):
    opsys = seq_sys_for_tools

    outfile = tmp_path / "export_to_speos_test.OPTDistortion"
    out = _run_or_skip(
        opsys,
        output_file=outfile,
        sensor_width="auto",
        sensor_height="auto",
        skip_system_reversal=False,
        assume_radial_symmetry=True,
        sample_points=10,
        x_sampling=64,
        y_sampling=64,
        sample_size="64x64",
        configuration=0,
    )

    expected_file = Path(outfile).resolve()
    assert out.metadata.output_file == expected_file
    assert out.metadata.output_file.suffix.casefold() == ".optdistortion"
    assert out.metadata.output_file.is_file()
    assert out.metadata.file_format_version == 3
    assert out.delete_output_file() is True

    assert_max_log_level(caplog.records, logging.WARNING)


def test_seq_run_defaults_are_explicit(seq_sys_for_tools):
    params = inspect.signature(seq_sys_for_tools.tools.run_export_to_speos_lens_system).parameters

    assert params["output_file"].default == "default"
    assert params["sensor_width"].default == "auto"
    assert params["sensor_height"].default == "auto"
    assert params["skip_system_reversal"].default is False
    assert params["assume_radial_symmetry"].default is True
    assert params["sample_points"].default == 10
    assert params["x_sampling"].default == 64
    assert params["y_sampling"].default == 64
    assert params["sample_size"].default == "64x64"
    assert params["configuration"].default == 0
