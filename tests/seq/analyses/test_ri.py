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

"""Test Relative Illumination analyses."""

import logging

import numpy as np
import pytest

from ...utils import (
    assert_max_log_level,
    assert_no_nan_or_inf,
    evaluate_lazy_settings,
)


def test_verify_relative_illumination_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_relative_illumination() as an:
        assert an.is_open

        assert an.wave == opsys.primary_wavelength
        assert an.scan_type == "+y"
        assert an.ray_density == 10
        assert an.field_density == 20
        assert not an.used_pol
        assert an.remove_vignetting

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"scan_type": "+x"},
        {"scan_type": "-y"},
        {"scan_type": "-x"},
        {"wave": "primary", "ray_density": 20},
        {"wave": 1, "field_density": 50, "used_pol": True},
        {"remove_vignetting": False},
        {"scan_type": "+x", "ray_density": 30, "field_density": 40},
    ),
)
def test_exec_relative_illumination(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_relative_illumination(**settings)

    assert out.units_x == opsys.fields.units
    assert out.units_y.dimensionless

    x = out.x
    y = out.y

    assert x.units == out.units_x
    assert y.units == out.units_y
    assert isinstance(x.m, np.ndarray)
    assert isinstance(y.m, np.ndarray)
    assert x.m.shape == y.m.shape
    assert len(x.m) > 0

    assert_no_nan_or_inf(x.m)
    assert_no_nan_or_inf(y["ri"].m)
    assert_no_nan_or_inf(y["effective_fnum"].m)

    # Relative illumination values should be in [0, 1]
    assert np.all(y["ri"].m >= 0.0)
    assert np.all(y["ri"].m <= 1.0 + 1e-6)

    # Check metadata reflects the settings passed in
    if settings.get("wave") is None or settings.get("wave") == "primary":
        expected_wave = opsys.primary_wavelength.getdata()
    else:
        expected_wave = opsys.get_wavelength(settings["wave"]).getdata()

    assert out.metadata.wave == expected_wave
    assert out.metadata.scan_type == settings.get("scan_type", "+y")
    assert out.metadata.ray_density == settings.get("ray_density", 10)
    assert out.metadata.field_density == settings.get("field_density", 20)
    assert out.metadata.used_pol == settings.get("used_pol", False)
    assert out.metadata.remove_vignetting == settings.get("remove_vignetting", True)

    assert_max_log_level(caplog.records, logging.INFO)
