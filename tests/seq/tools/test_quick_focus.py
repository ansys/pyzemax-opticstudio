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

"""Test sequential quick focus tool."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import assert_max_log_level, evaluate_lazy_settings


def test_verify_quick_focus_default_settings(seq_sys_for_tools, caplog):
    opsys = seq_sys_for_tools

    with opsys.tools.open_quick_focus() as qf:
        assert qf.is_open

        assert qf.criterion == "spot"
        assert not qf.use_centroid

        qf.criterion = "yspot"
        qf.use_centroid = True

        qf.reset_settings()

        assert qf.criterion == "spot"
        assert not qf.use_centroid

    assert not qf.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"use_centroid": True},
        {"criterion": "yspot"},
        {"criterion": "xspot", "use_centroid": True},
    ),
)
def test_exec_quick_focus(seq_sys_for_tools, settings, caplog):
    opsys = seq_sys_for_tools
    rear_thickness = opsys.last_surface.thickness
    at_focus_bfl = rear_thickness.value

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    with rear_thickness.temp_value(1.5, fractional=True):
        out = opsys.tools.run_quick_focus(**settings)

        assert out.metadata.criterion == settings.get("criterion", "spot")
        assert out.metadata.use_centroid == settings.get("use_centroid", False)

        assert abs(out.metadata.initial_back_thickness.m - 1.5 * at_focus_bfl.m) < 1e-14
        assert out.metadata.final_back_thickness == rear_thickness.value
        assert abs(out.metadata.final_back_thickness.m - at_focus_bfl.m) / at_focus_bfl.m < 2e-4

        # Execution time should be well under 50 ms for this tool
        assert out.metadata.exec_time < zmx.Quantity("50ms")

    assert rear_thickness.value == at_focus_bfl

    assert_max_log_level(caplog.records, logging.INFO)
