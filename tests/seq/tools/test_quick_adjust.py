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

"""Test sequential quick adjust tool."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.parameter.radius import RadiusOfCurvParameter
from ansys.zemax.opticstudio.parameter.thickness import ThicknessParameter

from ...utils import assert_max_log_level, evaluate_lazy_settings


def test_verify_quick_adjust_default_settings(seq_sys_for_tools, caplog):
    opsys = seq_sys_for_tools

    with opsys.tools.open_quick_adjust() as qa:
        assert qa.is_open

        orig_param = qa.parameter
        assert isinstance(qa.parameter, (RadiusOfCurvParameter, ThicknessParameter))
        assert qa.criterion == "spot"
        assert qa.evaluation_surface == opsys.image_surface

        qa.parameter = opsys.front_surface.radius
        qa.criterion = "angular"
        qa.evaluation_surface = opsys.stop_surface

        qa.reset_settings()

        assert qa.parameter == orig_param
        assert qa.criterion == "spot"
        assert qa.evaluation_surface == opsys.image_surface

    assert not qa.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"parameter": "opsys.last_surface.thickness", "criterion": "yspot"},
        {"parameter": "opsys.front_surface.thickness"},
        {"criterion": "xspot", "parameter": "opsys.last_surface.radius"},
    ),
)
def test_exec_quick_adjust(seq_sys_for_tools, settings, caplog):
    opsys = seq_sys_for_tools

    settings = evaluate_lazy_settings(settings, opsys=opsys)
    param = settings.get("parameter", opsys.front_surface.radius)
    opt_value = param.value

    with param.temp_value(1.2, fractional=True):
        out = opsys.tools.run_quick_adjust(**settings)

        assert out.metadata.criterion == settings.get("criterion", "spot")

        assert abs(out.metadata.initial_value.m - 1.2 * opt_value.m) < 1e-12
        assert abs(out.metadata.final_value.m - param.value.m) < 1e-13
        assert abs(out.metadata.final_value.m - opt_value.m) / opt_value.m < 5e-4

        # Execution time should be well under 50 ms for this tool
        assert out.metadata.exec_time < zmx.Quantity("50ms")

    assert abs(param.value.m - opt_value.m) < 1e-13

    assert_max_log_level(caplog.records, logging.INFO)
