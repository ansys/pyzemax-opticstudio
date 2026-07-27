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

"""Test global optimization of sequential systems."""

import logging
import os

import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import (
    assert_count_log_level,
    assert_max_log_level,
    evaluate_lazy_settings,
)


def test_verify_global_optimize_default_settings(seq_sys_for_optimization, caplog):
    opsys = seq_sys_for_optimization

    with opsys.tools.open_global_optimization() as tool:
        assert tool.is_open

        assert tool.algorithm == "damped least squares"
        assert tool.num_cores == 1 or tool.num_cores == os.cpu_count()
        assert tool.num_designs == 10
        if zmx.get_zos().version >= zmx.versioning.AZOSVersion("27R1"):
            assert tool.filtering == "medium"
        else:
            from ansys.zemax.opticstudio.task import UnsupportedAttributeError

            with pytest.raises(UnsupportedAttributeError):
                _ = tool.filtering

    assert not tool.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {"duration": 3, "load_best_design": False},
        {"algorithm": "orthogonal descent", "duration": "8 s", "num_designs": 20},
    ),
)
def test_exec_global_optimize(seq_sys_for_optimization, settings, caplog):
    opsys = seq_sys_for_optimization

    settings = evaluate_lazy_settings(settings, opsys=opsys)
    variables = opsys.get_variable_params()

    orig_filepath = opsys.filepath
    initial_merit_function = opsys.calculate_merit_function()

    out = opsys.tools.run_global_optimization(**settings)

    assert out.metadata.num_variables == len(variables)
    assert tuple(out.variables.keys()) == tuple(variables)

    assert len(out) == settings.get("num_designs", 10)

    if settings.get("load_best_design", True):
        assert opsys.filepath != orig_filepath
        new_merit_function = opsys.calculate_merit_function()
        assert new_merit_function < initial_merit_function
        assert pytest.approx(new_merit_function) == out.merit_of_design(1)
    else:
        assert opsys.filepath == orig_filepath
        assert pytest.approx(opsys.calculate_merit_function()) == initial_merit_function

    assert out.process(3).tabulate(show=False).row_count == 3

    if timeout := settings.get("duration"):
        qtimeout = zmx.utilities.units.to_quantity(timeout, "s")
        assert 0.9 * qtimeout <= out.metadata.exec_time <= 1.1 * qtimeout

    if zmx.get_zos().version >= zmx.versioning.AZOSVersion("27R1"):
        assert_max_log_level(caplog.records, logging.INFO)
    else:
        assert_max_log_level(caplog.records, logging.ERROR)
        assert_count_log_level(caplog.records, logging.ERROR, 2)

    if settings.get("load_best_design", True):
        zmx.get_zos().load(orig_filepath, opsys=opsys)

    for design_file in out.design_paths:
        if design_file.exists():
            design_file.unlink()

    poss_zda_file = opsys.filepath.with_suffix(".ZDA")
    if poss_zda_file.exists():
        poss_zda_file.unlink()


def test_exec_global_optimize_via_opsys(seq_sys_for_optimization, caplog):
    opsys = seq_sys_for_optimization

    variables = opsys.get_variable_params()

    orig_filepath = opsys.filepath
    initial_merit_function = opsys.calculate_merit_function()

    out = opsys.global_search(duration="0.05 min", show_designs_summary=3)

    assert out.metadata.num_variables == len(variables)
    assert tuple(out.variables.keys()) == tuple(variables)

    new_merit_function = opsys.calculate_merit_function()
    assert new_merit_function < initial_merit_function
    assert pytest.approx(new_merit_function) == out.merit_of_design(1)

    if zmx.get_zos().version >= zmx.versioning.AZOSVersion("27R1"):
        assert_max_log_level(caplog.records, logging.INFO)
    else:
        assert_max_log_level(caplog.records, logging.ERROR)
        assert_count_log_level(caplog.records, logging.ERROR, 2)

    zmx.get_zos().load(orig_filepath, opsys=opsys)

    for design_file in out.design_paths:
        if design_file.exists():
            design_file.unlink()

    poss_zda_file = opsys.filepath.with_suffix(".ZDA")
    if poss_zda_file.exists():
        poss_zda_file.unlink()
