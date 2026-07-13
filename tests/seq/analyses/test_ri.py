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
