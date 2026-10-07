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
