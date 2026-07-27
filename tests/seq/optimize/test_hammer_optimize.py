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

"""Test hammer optimization of sequential systems."""

import logging
import os

import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import (
    assert_max_log_level,
    evaluate_lazy_settings,
)


def test_verify_hammer_optimize_default_settings(seq_sys_for_optimization, caplog):
    opsys = seq_sys_for_optimization

    with opsys.tools.open_hammer_optimization() as tool:
        assert tool.is_open

        assert tool.algorithm == "damped least squares"
        assert tool.num_cores == 1 or tool.num_cores == os.cpu_count()

    assert not tool.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {"duration": 1},
        {"algorithm": "orthogonal descent", "num_cores": 4, "duration": "2000 ms"},
        {"num_cores": 1, "duration": "0.05 min"},
    ),
)
def test_exec_hammer_optimize(seq_sys_for_optimization, settings, caplog):
    opsys = seq_sys_for_optimization

    settings = evaluate_lazy_settings(settings, opsys=opsys)
    variables = opsys.get_variable_params()
    var_categories = {p.category for p in variables}

    with opsys.temp_params():
        out = opsys.tools.run_hammer_optimization(**settings)

        assert out.metadata.num_variables == len(variables)
        assert out.metadata.final_merit_function < out.metadata.initial_merit_function
        assert out.improvement_factor > 1.0

        assert tuple(out.variables.keys()) == tuple(variables)

        assert pytest.approx(opsys.calculate_merit_function()) == out.metadata.final_merit_function

        var_tables = out.tabulate(show=False)
        assert set(var_tables.keys()) == var_categories

        if timeout := settings.get("duration"):
            qtimeout = zmx.utilities.units.to_quantity(timeout, "s")
            assert 0.9 * qtimeout <= out.metadata.exec_time <= 1.1 * qtimeout

    assert pytest.approx(opsys.calculate_merit_function()) == out.metadata.initial_merit_function

    assert_max_log_level(caplog.records, logging.INFO)

    poss_zda_file = opsys.filepath.with_suffix(".ZDA")
    if poss_zda_file.exists():
        poss_zda_file.unlink()


def test_exec_hammer_optimize_via_opsys(seq_sys_for_optimization, caplog):
    opsys = seq_sys_for_optimization

    variables = opsys.get_variable_params()
    var_categories = {p.category for p in variables}

    with opsys.temp_params():
        out = opsys.hammer(duration="2 s")

        assert out.metadata.num_variables == len(variables)
        assert out.metadata.final_merit_function < out.metadata.initial_merit_function
        assert out.improvement_factor > 1.0

        assert tuple(out.variables.keys()) == tuple(variables)

        assert pytest.approx(opsys.calculate_merit_function()) == out.metadata.final_merit_function

        var_tables = out.tabulate(show=False)
        assert set(var_tables.keys()) == var_categories

    assert pytest.approx(opsys.calculate_merit_function()) == out.metadata.initial_merit_function

    assert_max_log_level(caplog.records, logging.INFO)

    poss_zda_file = opsys.filepath.with_suffix(".ZDA")
    if poss_zda_file.exists():
        poss_zda_file.unlink()
