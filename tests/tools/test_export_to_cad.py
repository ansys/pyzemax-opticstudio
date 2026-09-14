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

"""Tests for the Export CAD tool."""

import inspect
import logging
from pathlib import Path

import pytest

from ansys.zemax.opticstudio.enums.tools import ToolType
from ansys.zemax.opticstudio.tools.export_to_cad import ExportToCADTool

from ..utils import assert_max_log_level


def _open_or_skip(opsys):
    try:
        return opsys.tools.open_export_to_cad()
    except Exception as ex:
        pytest.skip(reason=f"Export CAD tool is unavailable in this environment: {ex}")


def _run_or_skip(opsys, **kwargs):
    try:
        return opsys.tools.run_export_to_cad(**kwargs)
    except Exception as ex:
        pytest.skip(reason=f"Export CAD execution unavailable in this environment: {ex}")


def test_open_and_close(sys_for_tools, caplog):
    opsys = sys_for_tools

    with _open_or_skip(opsys) as tool:
        assert tool.is_open
        assert isinstance(tool, ExportToCADTool)

    assert not tool.is_open
    assert_max_log_level(caplog.records, logging.INFO)


def test_open_generic_redirects_to_export_tool(sys_for_tools, caplog):
    opsys = sys_for_tools

    with opsys.tools.open(ToolType.ExportCAD) as tool:
        assert isinstance(tool, ExportToCADTool)

    assert_max_log_level(caplog.records, logging.WARNING)


def test_run_export_to_cad_writes_file(sys_for_tools, tmp_path, caplog):
    opsys = sys_for_tools

    outfile = (tmp_path / f"export_cad_{'nsc' if opsys.is_nsc else 'seq'}").with_suffix(".step")

    out = _run_or_skip(
        opsys,
        output_file=outfile,
        file_type="step",
        configuration_mode="current",
    )

    expected_file = Path(outfile).resolve()
    assert out.metadata.output_file == expected_file
    assert out.metadata.file_type == "step"
    assert out.metadata.configuration_mode == "current"
    assert out.metadata.output_file.is_file()
    assert out.delete_output_file() is True

    assert_max_log_level(caplog.records, logging.WARNING)


def test_component_aliases_and_tolerance_conversion(sys_for_tools):
    opsys = sys_for_tools

    with _open_or_skip(opsys) as tool:
        tool.first_comp = "auto"
        tool.last_comp = "auto"
        tool.tolerance = 1e-4

        if opsys.is_seq:
            assert tool.first_comp.number == 0
            assert tool.last_comp.number == opsys.image_surface.number
            assert tool.first_surface.number == tool.first_comp.number
            assert tool.last_surface.number == tool.last_comp.number
        else:
            assert tool.first_comp >= 1
            assert tool.last_comp >= 1
            assert tool.first_object == int(tool.first_comp)
            assert tool.last_object == int(tool.last_comp)

        assert tool.tolerance.m == pytest.approx(1e-4)


def test_run_export_to_cad_defaults_are_sensible(sys_for_tools):
    params = inspect.signature(sys_for_tools.tools.run_export_to_cad).parameters

    assert params["output_file"].default == "default"
    assert params["file_type"].default == "step"
    assert params["configuration_mode"].default == "current"
    assert params["first_comp"].default == "auto"
    assert params["last_comp"].default == "auto"
    assert params["wavelength"].default == "all"
    assert params["field"].default == "all"
