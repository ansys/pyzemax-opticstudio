# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tests for the Export to Speos Whitebox tool."""

import inspect
import logging
from pathlib import Path

import pytest

from ansys.zemax.opticstudio.enums.tools import ToolType
from ansys.zemax.opticstudio.tools.export_to_speos_whitebox import ExportToSpeosWhiteboxTool

from ..utils import assert_max_log_level


def _open_or_skip(opsys):
    try:
        return opsys.tools.open_export_to_speos_whitebox()
    except Exception as ex:
        pytest.skip(reason=f"Export to Speos Whitebox tool is unavailable in this environment: {ex}")


def _run_or_skip(opsys, **kwargs):
    try:
        return opsys.tools.run_export_to_speos_whitebox(**kwargs)
    except Exception as ex:
        pytest.skip(reason=f"Export to Speos Whitebox execution unavailable in this environment: {ex}")


def test_open_and_close(sys_for_tools, caplog):
    opsys = sys_for_tools

    with _open_or_skip(opsys) as tool:
        assert tool.is_open
        assert isinstance(tool, ExportToSpeosWhiteboxTool)

    assert not tool.is_open
    assert_max_log_level(caplog.records, logging.INFO)


def test_open_generic_redirects_to_export_tool(sys_for_tools, caplog):
    opsys = sys_for_tools

    with opsys.tools.open(ToolType.ExportToSpeosWhitebox) as tool:
        assert isinstance(tool, ExportToSpeosWhiteboxTool)

    assert_max_log_level(caplog.records, logging.WARNING)


def test_run_export_to_speos_whitebox_writes_file(sys_for_tools, tmp_path, caplog):
    opsys = sys_for_tools

    outfile = tmp_path / f"export_whitebox_{'nsc' if opsys.is_nsc else 'seq'}"

    out = _run_or_skip(
        opsys,
        output_file=outfile,
    )

    expected_file = Path(outfile).resolve()
    assert out.metadata.output_file.parent == expected_file.parent
    assert out.metadata.output_file.name.startswith(expected_file.stem)
    assert out.metadata.output_file.is_file()
    assert out.metadata.output_file_size.to("byte").m > 0
    assert out.delete_output_file() is True

    assert_max_log_level(caplog.records, logging.WARNING)


def test_run_export_to_speos_whitebox_defaults_are_sensible(sys_for_tools):
    params = inspect.signature(sys_for_tools.tools.run_export_to_speos_whitebox).parameters

    assert params["output_file"].default == "default"
    assert params["show_progress"].default is False
