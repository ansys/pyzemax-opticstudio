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

"""Test Longitudinal Aberration analyses."""

import logging

import numpy as np

import ansys.zemax.opticstudio as zmx

from ...utils import assert_max_log_level, assert_no_nan_or_inf, get_expected_waves


def test_verify_longitudinal_aberration_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_longitudinal_aberration() as an:
        assert an.is_open

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_longitudinal_aberration(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    out = opsys.analyses.run_longitudinal_aberration()

    assert out.units_x.dimensionless
    assert out.units_y == opsys.lens_units

    expect_waves = get_expected_waves({}, opsys=opsys)

    x = out.x
    yq = out.y
    assert yq.units == out.units_y
    y = yq.m
    assert len(y.dtype.names) == len(expect_waves)

    for wave in expect_waves:
        assert out.has_wave_data(wave)

        data = out.get(wave)
        assert isinstance(data, zmx.Quantity)
        assert isinstance(data.m, np.ndarray)
        assert data.units == out.units_y
        assert data.m.shape == x.shape
        assert_no_nan_or_inf(data.m)

    assert_max_log_level(caplog.records, logging.INFO)
