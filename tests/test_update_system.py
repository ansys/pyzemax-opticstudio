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
