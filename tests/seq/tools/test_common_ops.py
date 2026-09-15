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

"""Test common tool operations."""

import logging

import pytest

from ...utils import (
    assert_export_import_task_settings_json,
    assert_max_log_level,
    evaluate_lazy_settings,
)


@pytest.mark.parametrize(
    "tool_name_settings",
    (
        (
            "quick_focus",
            {
                "criterion": "wavefront",
                "use_centroid": True,
            },
        ),
    ),
)
def test_tool_export_import_settings_json(seq_sys_for_tools, tool_name_settings, tmp_path, caplog):
    opsys = seq_sys_for_tools

    name, settings = tool_name_settings
    settings = evaluate_lazy_settings(settings, opsys=opsys)

    with getattr(opsys.tools, f"open_{name}")() as an:
        assert_export_import_task_settings_json(an, tmp_path, **settings)

    assert_max_log_level(caplog.records, logging.INFO)
