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

"""Test local optimization of sequential systems."""

import logging
import os

import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import (
    assert_max_log_level,
    evaluate_lazy_settings,
)


def test_verify_local_optimize_default_settings(seq_sys_for_optimization, caplog):
    opsys = seq_sys_for_optimization

    with opsys.tools.open_local_optimization() as tool:
        assert tool.is_open

        assert tool.algorithm == "damped least squares"
        assert tool.cycles == "auto"
        assert tool.num_cores == 1 or tool.num_cores == os.cpu_count()

    assert not tool.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"algorithm": "orthogonal descent", "cycles": 10, "num_cores": 4},
        {"cycles": "5", "num_cores": 1},
        {"duration": "0.03 min"},
    ),
)
def test_exec_local_optimize(seq_sys_for_optimization, settings, caplog):
    opsys = seq_sys_for_optimization

    settings = evaluate_lazy_settings(settings, opsys=opsys)
    variables = opsys.get_variable_params()
    var_categories = {p.category for p in variables}

    with opsys.temp_params():
        out = opsys.tools.run_local_optimization(**settings)

        assert out.metadata.num_variables == len(variables)
        assert out.metadata.final_merit_function < out.metadata.initial_merit_function
        assert out.improvement_factor > 1.0

        assert tuple(out.variables.keys()) == tuple(variables)

        assert pytest.approx(opsys.calculate_merit_function()) == out.metadata.final_merit_function

        var_tables = out.tabulate(show=False)
        assert set(var_tables.keys()) == var_categories

        if timeout := settings.get("duration"):
            qtimeout = zmx.Quantity(timeout)
            assert 0.9 * qtimeout <= out.metadata.exec_time <= 1.1 * qtimeout

    assert pytest.approx(opsys.calculate_merit_function()) == out.metadata.initial_merit_function

    assert_max_log_level(caplog.records, logging.INFO)

    poss_zda_file = opsys.filepath.with_suffix(".ZDA")
    if poss_zda_file.exists():
        poss_zda_file.unlink()


def test_exec_local_optimize_via_opsys(seq_sys_for_optimization, caplog):
    opsys = seq_sys_for_optimization

    variables = opsys.get_variable_params()
    var_categories = {p.category for p in variables}

    with opsys.temp_params():
        out = opsys.optimize()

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
