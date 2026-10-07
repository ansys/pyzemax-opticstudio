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

"""Test updating optical systems and retrieving their current status."""

import pytest


@pytest.mark.parametrize(
    "sample",
    [
        ("Sequential/Objectives/Doublet.zmx", "seq"),
        ("Sequential/Objectives/Even Asphere.zmx", "seq"),
        ("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx", "nsc"),
    ],
)
def test_get_current_system_status(zos_conn, sample, caplog):
    zos = zos_conn

    filepath, mode = sample
    zos.load_sample(filepath)
    opsys = zos.primary_system
    assert opsys.is_seq if mode == "seq" else opsys.is_nsc

    assert opsys.check_current_status() is None
    assert f"System '{opsys.name}' has no current warning or error" in caplog.text


@pytest.mark.parametrize(
    "sample",
    [
        ("Sequential/Objectives/Doublet.zmx", "seq"),
        ("Sequential/Objectives/Even Asphere.zmx", "seq"),
        ("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx", "nsc"),
    ],
)
def test_update_system_get_status(zos_conn, sample, caplog):
    zos = zos_conn

    filepath, mode = sample
    zos.load_sample(filepath)
    opsys = zos.primary_system
    assert opsys.is_seq if mode == "seq" else opsys.is_nsc

    assert opsys.update() is None
    assert f"System '{opsys.name}' updated successfully" in caplog.text
