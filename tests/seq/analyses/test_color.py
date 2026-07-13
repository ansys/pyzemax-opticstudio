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

"""Test color analyses."""

import logging

import numpy as np
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.sysdata.wavelength import Wavelength

from ...utils import (
    assert_max_log_level,
    assert_no_nan_or_inf,
    evaluate_lazy_settings,
    get_expected_waves,
)


def test_verify_lateral_color_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_lateral_color() as an:
        assert an.is_open

        assert not an.all_waves
        assert an.use_real_rays
        assert an.include_airy_disk

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"all_waves": True, "use_real_rays": False},
        {"include_airy_disk": False},
        {"all_waves": True, "include_airy_disk": False},
    ),
)
def test_exec_lateral_color(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_lateral_color(**settings)

    assert out.units_x.dimensionless
    assert out.units_y == opsys.lens_units

    x = out.x
    yq = out.y
    assert yq.units == out.units_y
    y = yq.m

    if settings.get("all_waves", False):
        expect_entries = get_expected_waves({}, opsys=opsys)
        if settings.get("include_airy_disk", True):
            expect_entries = expect_entries + ("airy+", "airy-")
    else:
        if settings.get("include_airy_disk", True):
            expect_entries = ("lateral", "airy+", "airy-")
        else:
            expect_entries = None

            assert isinstance(y, np.ndarray)
            assert y.dtype.names is None  # not a structured array in this case
            assert y.shape == x.shape
            assert_no_nan_or_inf(y)

    if expect_entries:
        assert len(y.dtype.names) == len(expect_entries)

        for entry in expect_entries:
            if isinstance(entry, Wavelength):
                assert out.has_wave_data(entry)

            data = out.get(entry)
            assert isinstance(data, zmx.Quantity)
            assert isinstance(data.m, np.ndarray)
            assert data.units == out.units_y
            assert data.m.shape == x.shape
            assert_no_nan_or_inf(data.m)

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_chromatic_focal_shift_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_chromatic_focal_shift() as an:
        assert an.is_open

        assert an.pupil_zone == 0.0

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"pupil_zone": 0.5, "ref_wave": zmx.Quantity(0.5, "um")},
    ),
)
def test_exec_chromatic_focal_shift(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_chromatic_focal_shift(**settings)

    assert out.metadata.pupil_zone == settings.get("pupil_zone", 0.0)
    assert out.metadata.ref_wave.wavelength == settings.get("ref_wave", opsys.primary_wavelength.wavelength.value)

    assert out.units_x == opsys.wavelengths.units
    assert out.units_y == opsys.lens_units

    x = out.x
    y = out.y
    assert y.units == out.units_y
    assert isinstance(y.m, np.ndarray)
    assert y.m.shape == x.shape
    assert_no_nan_or_inf(y.m)

    assert_max_log_level(caplog.records, logging.INFO)
