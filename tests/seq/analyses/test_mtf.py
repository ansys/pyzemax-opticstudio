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

"""Test MTF analyses."""

import logging

import numpy as np
from numpy.testing import assert_array_almost_equal, assert_array_equal
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.sysdata.field import Field
from ansys.zemax.opticstudio.utilities.misc import batched

from ...utils import (
    assert_max_log_level,
    assert_no_nan_or_inf,
    evaluate_lazy_settings,
    get_expected_fields,
)


def test_verify_fft_mtf_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_fft_mtf() as an:
        assert an.is_open

        assert an.surf is opsys.image_surface
        assert an.field == "all"
        assert an.wave == "all"
        assert an.mtf_type == "modulation"
        assert an.sampling == "64x64"
        assert not an.show_diff_lim
        assert not an.use_pol
        assert an.max_freq.m == 0

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"field": "opsys.system_data.fields.maximum_mag", "mtf_type": "square", "use_pol": True},
        {"wave": "opsys.primary_wavelength", "max_freq": 300, "sampling": "512x512"},
        {"field": 1, "show_diff_lim": True, "mtf_type": "phase", "surf": "opsys.stop_surface"},
        {"mtf_type": "real", "show_diff_lim": True},
        {"wave": "opsys.system_data.wavelengths.minimum", "field": 2, "use_pol": True},
    ),
)
def test_exec_fft_mtf(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_fft_mtf(**settings)

    assert out.is_polychromatic == (settings.get("wave", "all") == "all")
    assert out.metadata.mtf_type == settings.get("mtf_type", "modulation")
    assert out.has_diff_lim_data == settings.get("show_diff_lim", False)
    assert out.units_x == opsys.system_data.units.mtf_units
    if settings.get("mtf_type", "modulation") == "phase":
        assert out.units_y == zmx.Unit("degrees")
    else:
        assert out.units_y.dimensionless

    expect_fields = get_expected_fields(settings, opsys=opsys)
    if settings.get("show_diff_lim", False):
        expect_fields = ("diff_lim",) + expect_fields

    yq = out.y
    assert yq.units == out.units_y
    y = yq.m

    assert len(y.dtype.names) == 2 * len(expect_fields)  # tan, sag for each field
    tan_data = out.tan.m
    sag_data = out.sag.m
    if len(expect_fields) == 1:  # only one field; so tan, sag will be non-structured arrays
        assert tan_data.dtype.names is None
        assert sag_data.dtype.names is None
    else:
        assert len(tan_data.dtype.names) == len(expect_fields)
        assert len(sag_data.dtype.names) == len(expect_fields)

    for field, (tan_name, sag_name) in zip(expect_fields, batched(y.dtype.names, 2)):
        if isinstance(field, Field):
            fld_name = field.name

            assert out.has_field_data(field)
            assert out.has_field_data(fld_name)
        else:
            fld_name = field

        assert tan_name == f"{fld_name}_tan"
        assert sag_name == f"{fld_name}_sag"

        fdata = out.get(field)
        assert isinstance(fdata.m, np.ndarray) and len(fdata.m) == 2
        ftan, fsag = fdata.m
        assert_array_equal(ftan, y[f"{fld_name}_tan"])
        assert_array_equal(fsag, y[f"{fld_name}_sag"])

        if len(expect_fields) == 1:
            assert_array_equal(tan_data, ftan)
            assert_array_equal(sag_data, fsag)
        else:
            assert_array_equal(tan_data[fld_name], ftan)
            assert_array_equal(sag_data[fld_name], fsag)

        assert_no_nan_or_inf(ftan)
        assert_no_nan_or_inf(fsag)

    # Symmetric system so on-axis field should give equal results in tan, sag planes
    if out.has_field_data(1):
        onax_tan, onax_sag = out[opsys.get_field(1)].m
        assert_array_almost_equal(onax_tan, onax_sag, decimal=10)

    if not settings.get("show_diff_lim", False):
        with pytest.raises(KeyError, match="does not contain diffraction limited"):
            out["diff_lim"]

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_fft_through_focus_mtf_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_fft_tfm() as an:
        assert an.is_open

        assert an.field == "all"
        assert an.wave == "all"

        ## Currently, the data returned via API is 5~9.
        assert an.mtf_type == "modulation"

        assert an.sampling == "64x64"
        assert not an.use_pol
        assert an.freq.m == 0

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"field": "opsys.system_data.fields.maximum_mag", "mtf_type": "square", "use_pol": True},
        {"wave": "opsys.primary_wavelength", "freq": 50, "sampling": "512x512"},
        {"field": 1, "delta_focus": 0.2, "mtf_type": "phase"},
        {"mtf_type": "real", "delta_focus": 0.05},
        {"wave": "opsys.system_data.wavelengths.minimum", "field": 2, "use_pol": True},
    ),
)
def test_exec_fft_tfm(seq_sys_for_slow_analyses, settings, caplog):
    opsys = seq_sys_for_slow_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    try:
        out = opsys.analyses.run_fft_tfm(**settings)
    except RuntimeError as e:
        assert "No data series found in the results." == str(e)
        return

    assert out.is_polychromatic == (settings.get("wave", "all") == "all")
    assert out.metadata.mtf_type == settings.get("mtf_type", "modulation")
    assert out.units_x == opsys.system_data.units.lens_units
    if settings.get("mtf_type", "modulation") == "phase":
        assert out.units_y == zmx.Unit("degrees")
    else:
        assert out.units_y.dimensionless

    expect_fields = get_expected_fields(settings, opsys=opsys)

    yq = out.y
    assert yq.units == out.units_y
    y = yq.m

    assert len(y.dtype.names) == 2 * len(expect_fields)  # tan, sag for each field
    tan_data = out.tan.m
    sag_data = out.sag.m
    if len(expect_fields) == 1:  # only one field; so tan, sag will be non-structured arrays
        assert tan_data.dtype.names is None
        assert sag_data.dtype.names is None
    else:
        assert len(tan_data.dtype.names) == len(expect_fields)
        assert len(sag_data.dtype.names) == len(expect_fields)

    for (tan_name, sag_name), field in zip(batched(y.dtype.names, 2), expect_fields):
        if isinstance(field, Field):
            fld_name = field.name

            assert out.has_field_data(field)
            assert out.has_field_data(fld_name)
        else:
            fld_name = field

        assert tan_name == f"{fld_name}_tan"
        assert sag_name == f"{fld_name}_sag"

        fdata = out.get(field)
        assert isinstance(fdata.m, np.ndarray) and len(fdata.m) == 2
        ftan, fsag = fdata.m
        assert_array_equal(ftan, y[f"{fld_name}_tan"])
        assert_array_equal(fsag, y[f"{fld_name}_sag"])

        if len(expect_fields) == 1:
            assert_array_equal(tan_data, ftan)
            assert_array_equal(sag_data, fsag)
        else:
            assert_array_equal(tan_data[fld_name], ftan)
            assert_array_equal(sag_data[fld_name], fsag)

        assert_no_nan_or_inf(ftan)
        assert_no_nan_or_inf(fsag)

    # Symmetric system so on-axis field should give equal results in tan, sag planes
    if out.has_field_data(1):
        onax_tan, onax_sag = out[opsys.get_field(1)].m
        assert_array_almost_equal(onax_tan, onax_sag, decimal=10)

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_fft_mtf_vs_field_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_fft_mtf_vs_field() as an:
        assert an.is_open
        assert an.wave == "all"
        assert an.scan_type == "+y"
        assert an.sampling == "64x64"
        assert an.remove_vignetting
        assert not an.use_pol
        assert an.freq_1.m == 10.0
        assert an.freq_2.m == 20.0
        assert an.freq_3.m == 30.0
        assert an.freq_4.m == 40.0
        assert an.freq_5.m == 50.0
        assert an.freq_6.m == 60.0
        assert an.field_density == 10

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"use_pol": True, "freq_1": 25, "freq_4": 75, "freq_5": 0},
        {
            "wave": "opsys.primary_wavelength",
            "freq_1": 50,
            "freq_2": 50,
            "freq_3": 70.1,
            "sampling": "512x512",
        },
        {"freq_1": 20, "remove_vignetting": False, "field_density": 15},
        {"field_density": 15, "scan_type": "+azimuth", "freq_2": 30, "freq_5": 90},
        {
            "freq_6": 30,
            "wave": "opsys.system_data.wavelengths.minimum",
            "use_pol": True,
            "scan_type": "+x",
        },
    ),
)
def test_exec_fft_mtf_vs_field(seq_sys_for_slow_analyses, settings, caplog):
    opsys = seq_sys_for_slow_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    try:
        out = opsys.analyses.run_fft_mtf_vs_field(**settings)
    except ValueError as e:
        assert "At least one of freq_1 to freq_6 must be non-zero." == str(e)
        return

    assert out.is_polychromatic == (settings.get("wave", "all") == "all")
    assert out.units_x.dimensionless
    assert out.units_y.dimensionless

    expect_freqs = []
    freqs = out.metadata.freqs
    for i in freqs:
        if freqs[i].m != 0:
            expect_freqs.append(i)

    yq = out.y
    assert yq.units == out.units_y
    y = yq.m

    assert len(y.dtype.names) == 2 * len(expect_freqs)  # tan, sag for each freq
    tan_data = out.tan.m
    sag_data = out.sag.m

    if len(expect_freqs) == 1:  # only one field; so tan, sag will be non-structured arrays
        assert tan_data.dtype.names is None
        assert sag_data.dtype.names is None
    else:
        assert len(tan_data.dtype.names) == len(expect_freqs)
        assert len(sag_data.dtype.names) == len(expect_freqs)

    p_iter = iter(y.dtype.names)
    for freq_name, (tan_name, sag_name) in zip(expect_freqs, zip(p_iter, p_iter)):
        assert tan_name == f"{freq_name}_tan"
        assert sag_name == f"{freq_name}_sag"

        fdata = out.get(freq_name)
        assert isinstance(fdata.m, np.ndarray) and len(fdata.m) == 2
        ftan, fsag = fdata.m
        assert_array_equal(ftan, y[f"{freq_name}_tan"])
        assert_array_equal(fsag, y[f"{freq_name}_sag"])

        if len(expect_freqs) == 1:
            assert_array_equal(tan_data, ftan)
            assert_array_equal(sag_data, fsag)
        else:
            assert_array_equal(tan_data[freq_name], ftan)
            assert_array_equal(sag_data[freq_name], fsag)

        assert_no_nan_or_inf(ftan)
        assert_no_nan_or_inf(fsag)

    assert_max_log_level(caplog.records, logging.INFO)


def test_fft_mtf_vs_field_normalizes_negative_scan_axis(seq_sys_for_slow_analyses):
    opsys = seq_sys_for_slow_analyses

    if zmx.get_zos().version <= zmx.versioning.AZOSVersion("26R1.01"):
        pytest.skip("Skipping test for ZOS version <= 26R1.01 due to bug in underlying analysis")

    out = opsys.analyses.run_fft_mtf_vs_field(scan_type="-y", freq_1=20)
    fields = tuple(opsys.system_data.fields)

    expected_max_field_r = max(np.hypot(field.x.value.m, field.y.value.m) for field in fields)

    assert out.metadata.max_field_r.m == pytest.approx(expected_max_field_r)

    if out.metadata.field_normalization_type == "radial":
        expected_x = out._x.m * out.metadata.max_field_r.m
    else:
        expected_x = out._x.m * out.metadata.max_field_y.m

    assert_array_almost_equal(out.x.m, -expected_x)


def test_verify_geometric_mtf_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_geometric_mtf() as an:
        assert an.is_open

        assert an.field == "all"
        assert an.wave == "all"
        assert an.sampling == "64x64"
        assert an.multiply_by_diff_lim
        assert not an.use_pol
        assert not an.scatter_rays
        assert an.max_freq.m == 0

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"field": "opsys.system_data.fields.minimum_x", "use_pol": True},
        {"wave": "opsys.primary_wavelength", "max_freq": 300, "sampling": "512x512"},
        {"field": 1, "multiply_by_diff_lim": True},
        {"wave": "opsys.system_data.wavelengths.maximum", "field": 2, "scatter_rays": True},
    ),
)
def test_exec_geometric_mtf(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_geometric_mtf(**settings)

    assert out.is_polychromatic == (settings.get("wave", "all") == "all")
    assert out.units_x == opsys.system_data.units.mtf_units
    assert out.units_y.dimensionless

    expect_fields = get_expected_fields(settings, opsys=opsys)

    yq = out.y
    assert yq.units == out.units_y
    y = yq.m

    assert len(y.dtype.names) == 2 * len(expect_fields)  # tan, sag for each field
    tan_data = out.tan.m
    sag_data = out.sag.m
    if len(expect_fields) == 1:  # only one field; so tan, sag will be non-structured arrays
        assert tan_data.dtype.names is None
        assert sag_data.dtype.names is None
    else:
        assert len(tan_data.dtype.names) == len(expect_fields)
        assert len(sag_data.dtype.names) == len(expect_fields)

    for (tan_name, sag_name), field in zip(batched(y.dtype.names, 2), expect_fields):
        assert tan_name == f"{field.name}_tan"
        assert sag_name == f"{field.name}_sag"

        assert out.has_field_data(field)
        assert out.has_field_data(field.name)

        fdata = out.get(field)
        assert isinstance(fdata.m, np.ndarray) and len(fdata.m) == 2
        ftan, fsag = fdata.m
        assert_array_equal(ftan, y[f"{field.name}_tan"])
        assert_array_equal(fsag, y[f"{field.name}_sag"])

        if len(expect_fields) == 1:
            assert_array_equal(tan_data, ftan)
            assert_array_equal(sag_data, fsag)
        else:
            assert_array_equal(tan_data[field.name], ftan)
            assert_array_equal(sag_data[field.name], fsag)

        assert_no_nan_or_inf(ftan)
        assert_no_nan_or_inf(fsag)

    # Symmetric system so on-axis field should give equal results in tan, sag planes
    if out.has_field_data(1):
        onax_tan, onax_sag = out[opsys.get_field(1)].m
        assert_array_almost_equal(onax_tan, onax_sag, decimal=10)

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_geometric_tfm_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_geometric_tfm() as an:
        assert an.is_open

        assert an.field == "all"
        assert an.wave == "all"
        assert an.sampling == "64x64"
        assert an.multiply_by_diff_lim
        assert not an.use_pol
        assert not an.scatter_rays
        assert an.freq.m == 0
        assert an.delta_focus.m == 0.1
        assert an.num_of_steps == 5

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"field": "opsys.system_data.fields.minimum_x", "use_pol": True},
        {"wave": "opsys.primary_wavelength", "freq": 0, "sampling": "512x512"},
        {"field": 1, "multiply_by_diff_lim": False},
        {"wave": "opsys.system_data.wavelengths.maximum", "field": 2, "scatter_rays": True},
    ),
)
def test_exec_geometry_tfm(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    try:
        out = opsys.analyses.run_geometric_tfm(**settings)
    except RuntimeError as e:
        assert "No data series found in the results." == str(e)
        return

    assert out.is_polychromatic == (settings.get("wave", "all") == "all")
    assert out.units_x == opsys.system_data.units.lens_units
    assert out.metadata.mult_by_diff_lim == settings.get("multiply_by_diff_lim", True)
    assert out.metadata.scattered_rays == settings.get("scatter_rays", False)
    assert out.units_y.dimensionless

    expect_fields = get_expected_fields(settings, opsys=opsys)

    yq = out.y
    assert yq.units == out.units_y
    y = yq.m

    assert len(y.dtype.names) == 2 * len(expect_fields)  # tan, sag for each field
    tan_data = out.tan.m
    sag_data = out.sag.m
    if len(expect_fields) == 1:  # only one field; so tan, sag will be non-structured arrays
        assert tan_data.dtype.names is None
        assert sag_data.dtype.names is None
    else:
        assert len(tan_data.dtype.names) == len(expect_fields)
        assert len(sag_data.dtype.names) == len(expect_fields)

    for (tan_name, sag_name), field in zip(batched(y.dtype.names, 2), expect_fields):
        if isinstance(field, Field):
            fld_name = field.name

            assert out.has_field_data(field)
            assert out.has_field_data(fld_name)
        else:
            fld_name = field

        assert tan_name == f"{fld_name}_tan"
        assert sag_name == f"{fld_name}_sag"

        fdata = out.get(field)
        assert isinstance(fdata.m, np.ndarray) and len(fdata.m) == 2
        ftan, fsag = fdata.m
        assert_array_equal(ftan, y[f"{fld_name}_tan"])
        assert_array_equal(fsag, y[f"{fld_name}_sag"])

        if len(expect_fields) == 1:
            assert_array_equal(tan_data, ftan)
            assert_array_equal(sag_data, fsag)
        else:
            assert_array_equal(tan_data[fld_name], ftan)
            assert_array_equal(sag_data[fld_name], fsag)

        assert_no_nan_or_inf(ftan)
        assert_no_nan_or_inf(fsag)

    # Symmetric system so on-axis field should give equal results in tan, sag planes
    if out.has_field_data(1):
        onax_tan, onax_sag = out[opsys.get_field(1)].m
        assert_array_almost_equal(onax_tan, onax_sag, decimal=10)

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_geometric_mtf_vs_field_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_geometric_mtf_vs_field() as an:
        assert an.is_open
        assert an.wave == "all"
        assert an.scan_type == "+y"
        assert an.sampling == "64x64"
        assert an.remove_vignetting
        assert not an.use_pol
        assert an.freq_1.m == 10.0
        assert an.freq_2.m == 20.0
        assert an.freq_3.m == 30.0
        assert an.freq_4.m == 40.0
        assert an.freq_5.m == 50.0
        assert an.freq_6.m == 60.0
        assert an.field_density == 10

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"use_pol": True, "freq_1": 25, "freq_4": 75, "freq_5": 0},
        {
            "wave": "opsys.primary_wavelength",
            "freq_1": 50,
            "freq_2": 50,
            "freq_3": 70.1,
            "sampling": "512x512",
        },
        {"freq_1": 20, "remove_vignetting": False, "field_density": 15},
        {"field_density": 15, "scan_type": "+azimuth", "freq_2": 30, "freq_5": 90},
        {
            "freq_6": 30,
            "wave": "opsys.system_data.wavelengths.minimum",
            "use_pol": True,
            "scan_type": "+x",
        },
    ),
)
def test_exec_geometric_mtf_vs_field(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    try:
        out = opsys.analyses.run_geometric_mtf_vs_field(**settings)
    except ValueError as e:
        assert "At least one of freq_1 to freq_6 must be non-zero." == str(e)
        return

    assert out.is_polychromatic == (settings.get("wave", "all") == "all")
    assert out.units_x.dimensionless
    assert out.units_y.dimensionless

    expect_freqs = []
    freqs = out.metadata.freqs
    for i in freqs:
        if freqs[i].m != 0:
            expect_freqs.append(i)

    yq = out.y
    assert yq.units == out.units_y
    y = yq.m

    assert len(y.dtype.names) == 2 * len(expect_freqs)  # tan, sag for each freq
    tan_data = out.tan.m
    sag_data = out.sag.m

    if len(expect_freqs) == 1:  # only one field; so tan, sag will be non-structured arrays
        assert tan_data.dtype.names is None
        assert sag_data.dtype.names is None
    else:
        assert len(tan_data.dtype.names) == len(expect_freqs)
        assert len(sag_data.dtype.names) == len(expect_freqs)

    p_iter = iter(y.dtype.names)
    for freq_name, (tan_name, sag_name) in zip(expect_freqs, zip(p_iter, p_iter)):
        assert tan_name == f"{freq_name}_tan"
        assert sag_name == f"{freq_name}_sag"

        fdata = out.get(freq_name)
        assert isinstance(fdata.m, np.ndarray) and len(fdata.m) == 2
        ftan, fsag = fdata.m
        assert_array_equal(ftan, y[f"{freq_name}_tan"])
        assert_array_equal(fsag, y[f"{freq_name}_sag"])

        if len(expect_freqs) == 1:
            assert_array_equal(tan_data, ftan)
            assert_array_equal(sag_data, fsag)
        else:
            assert_array_equal(tan_data[freq_name], ftan)
            assert_array_equal(sag_data[freq_name], fsag)

        assert_no_nan_or_inf(ftan)
        assert_no_nan_or_inf(fsag)

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_huygens_mtf_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_huygens_mtf() as an:
        assert an.is_open

        assert an.field == "all"
        assert an.wave == "all"
        assert an.image_sampling == "32x32"
        assert an.pupil_sampling == "32x32"
        assert an.image_delta.m == 0
        assert not an.use_pol
        assert an.max_freq.m == 0

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"field": "opsys.system_data.fields.maximum_y", "use_pol": True},
        {"wave": 1, "max_freq": 300, "image_sampling": "256x256", "pupil_sampling": "64x64"},
        {"field": 2, "image_delta": 0.1},
        {"wave": "opsys.system_data.wavelengths.maximum", "field": 2},
    ),
)
def test_exec_huygens_mtf(seq_sys_for_slow_analyses, settings, caplog):
    opsys = seq_sys_for_slow_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_huygens_mtf(**settings)

    assert out.is_polychromatic == (settings.get("wave", "all") == "all")
    assert out.units_x == opsys.system_data.units.mtf_units
    assert out.units_y.dimensionless

    expect_fields = get_expected_fields(settings, opsys=opsys)

    yq = out.y
    assert yq.units == out.units_y
    y = yq.m

    assert len(y.dtype.names) == 2 * len(expect_fields)  # tan, sag for each field
    tan_data = out.tan.m
    sag_data = out.sag.m
    if len(expect_fields) == 1:  # only one field; so tan, sag will be non-structured arrays
        assert tan_data.dtype.names is None
        assert sag_data.dtype.names is None
    else:
        assert len(tan_data.dtype.names) == len(expect_fields)
        assert len(sag_data.dtype.names) == len(expect_fields)

    for (tan_name, sag_name), field in zip(batched(y.dtype.names, 2), expect_fields):
        assert tan_name == f"{field.name}_tan"
        assert sag_name == f"{field.name}_sag"

        assert out.has_field_data(field)
        assert out.has_field_data(field.name)

        fdata = out.get(field)
        assert isinstance(fdata.m, np.ndarray) and len(fdata.m) == 2
        ftan, fsag = fdata.m
        assert_array_equal(ftan, y[f"{field.name}_tan"])
        assert_array_equal(fsag, y[f"{field.name}_sag"])

        if len(expect_fields) == 1:
            assert_array_equal(tan_data, ftan)
            assert_array_equal(sag_data, fsag)
        else:
            assert_array_equal(tan_data[field.name], ftan)
            assert_array_equal(sag_data[field.name], fsag)

        assert_no_nan_or_inf(ftan)
        assert_no_nan_or_inf(fsag)

    # Symmetric system so on-axis field should give equal results in tan, sag planes...
    if out.has_field_data(1):
        onax_tan, onax_sag = out[opsys.get_field(1)].m
        x = out.x.m
        # ... but only trial this up to max_freq of 400 cycles/mm as diff. mtf "rings" above this
        mask = x < 400
        assert_array_almost_equal(onax_tan[mask], onax_sag[mask], decimal=10)

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_huygens_through_focus_mtf_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_huygens_tfm() as an:
        assert an.is_open

        assert an.field == "all"
        assert an.wave == "all"

        ## Currently, the data returned via API is 5~9.

        assert an.pupil_sampling == "64x64"
        assert an.image_sampling == "32x32"
        assert not an.use_pol
        assert an.freq.m == 20
        assert an.delta_focus.m == 0.1

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"field": "opsys.system_data.fields.maximum_y", "use_pol": True},
        {"wave": 1, "freq": 30, "image_sampling": "256x256", "pupil_sampling": "64x64"},
        {"field": 2, "image_delta": 0.1},
        {"wave": "opsys.system_data.wavelengths.maximum", "field": 2},
    ),
)
def test_exec_huygens_tfm(seq_sys_for_slow_analyses, settings, caplog):
    opsys = seq_sys_for_slow_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    try:
        out = opsys.analyses.run_huygens_tfm(**settings)
    except RuntimeError as e:
        assert "No data series found in the results." == str(e)
        return

    assert out.is_polychromatic == (settings.get("wave", "all") == "all")
    assert out.units_x == opsys.system_data.units.lens_units
    assert out.units_y.dimensionless

    expect_fields = get_expected_fields(settings, opsys=opsys)

    yq = out.y
    assert yq.units == out.units_y
    y = yq.m

    assert len(y.dtype.names) == 2 * len(expect_fields)  # tan, sag for each field
    tan_data = out.tan.m
    sag_data = out.sag.m
    if len(expect_fields) == 1:  # only one field; so tan, sag will be non-structured arrays
        assert tan_data.dtype.names is None
        assert sag_data.dtype.names is None
    else:
        assert len(tan_data.dtype.names) == len(expect_fields)
        assert len(sag_data.dtype.names) == len(expect_fields)

    for (tan_name, sag_name), field in zip(batched(y.dtype.names, 2), expect_fields):
        if isinstance(field, Field):
            fld_name = field.name

            assert out.has_field_data(field)
            assert out.has_field_data(fld_name)
        else:
            fld_name = field

        assert tan_name == f"{fld_name}_tan"
        assert sag_name == f"{fld_name}_sag"

        fdata = out.get(field)
        assert isinstance(fdata.m, np.ndarray) and len(fdata.m) == 2
        ftan, fsag = fdata.m
        assert_array_equal(ftan, y[f"{fld_name}_tan"])
        assert_array_equal(fsag, y[f"{fld_name}_sag"])

        if len(expect_fields) == 1:
            assert_array_equal(tan_data, ftan)
            assert_array_equal(sag_data, fsag)
        else:
            assert_array_equal(tan_data[fld_name], ftan)
            assert_array_equal(sag_data[fld_name], fsag)

        assert_no_nan_or_inf(ftan)
        assert_no_nan_or_inf(fsag)

    # Symmetric system so on-axis field should give equal results in tan, sag planes
    if out.has_field_data(1):
        onax_tan, onax_sag = out[opsys.get_field(1)].m
        assert_array_almost_equal(onax_tan, onax_sag, decimal=10)

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_huygens_mtf_vs_field_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_huygens_mtf_vs_field() as an:
        assert an.is_open
        assert an.wave == "all"
        assert an.scan_type == "+y"
        assert an.sampling == "64x64"
        assert an.remove_vignetting
        assert not an.use_pol
        assert an.freq_1.m == 10.0
        assert an.freq_2.m == 20.0
        assert an.freq_3.m == 30.0
        assert an.freq_4.m == 40.0
        assert an.freq_5.m == 50.0
        assert an.freq_6.m == 60.0
        assert an.field_density == 10
        assert an.image_delta == 0.0

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"use_pol": True, "freq_1": 25, "freq_4": 75, "freq_5": 0},
        {
            "wave": "opsys.primary_wavelength",
            "freq_1": 50,
            "freq_2": 60,
            "freq_3": 70.1,
            "sampling": "128x128",
        },
        {"freq_1": 20, "remove_vignetting": False, "field_density": 12, "image_delta": 0.5, "scan_type": "+azimuth"},
        {
            "freq_6": 30,
            "wave": "opsys.system_data.wavelengths.minimum",
            "use_pol": True,
            "scan_type": "+x",
        },
    ),
)
def test_exec_huygens_mtf_vs_field(seq_sys_for_slow_analyses, settings, caplog):
    opsys = seq_sys_for_slow_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    try:
        out = opsys.analyses.run_huygens_mtf_vs_field(**settings)
    except ValueError as e:
        assert "At least one of freq_1 to freq_6 must be non-zero." == str(e)
        return

    assert out.is_polychromatic == (settings.get("wave", "all") == "all")
    assert out.units_x.dimensionless
    assert out.units_y.dimensionless

    expect_freqs = []
    freqs = out.metadata.freqs
    for i in freqs:
        if freqs[i].m != 0:
            expect_freqs.append(i)

    yq = out.y
    assert yq.units == out.units_y
    y = yq.m

    assert len(y.dtype.names) == 2 * len(expect_freqs)  # tan, sag for each freq
    tan_data = out.tan.m
    sag_data = out.sag.m

    if len(expect_freqs) == 1:  # only one field; so tan, sag will be non-structured arrays
        assert tan_data.dtype.names is None
        assert sag_data.dtype.names is None
    else:
        assert len(tan_data.dtype.names) == len(expect_freqs)
        assert len(sag_data.dtype.names) == len(expect_freqs)

    p_iter = iter(y.dtype.names)
    for freq_name, (tan_name, sag_name) in zip(expect_freqs, zip(p_iter, p_iter)):
        assert tan_name == f"{freq_name}_tan"
        assert sag_name == f"{freq_name}_sag"

        fdata = out.get(freq_name)
        assert isinstance(fdata.m, np.ndarray) and len(fdata.m) == 2
        ftan, fsag = fdata.m
        assert_array_equal(ftan, y[f"{freq_name}_tan"])
        assert_array_equal(fsag, y[f"{freq_name}_sag"])

        if len(expect_freqs) == 1:
            assert_array_equal(tan_data, ftan)
            assert_array_equal(sag_data, fsag)
        else:
            assert_array_equal(tan_data[freq_name], ftan)
            assert_array_equal(sag_data[freq_name], fsag)

        assert_no_nan_or_inf(ftan)
        assert_no_nan_or_inf(fsag)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize("mtf_analysis", ("fft", "geometric", "huygens"))
def test_exec_mtf_spline_output(seq_sys_for_analyses, mtf_analysis, caplog):
    opsys = seq_sys_for_analyses

    out = getattr(opsys.analyses, f"run_{mtf_analysis}_mtf")()
    x = out.x

    for field in opsys.system_data.fields:
        y = out[field]
        y_spl = out.make_spline(field)

        y_spl_test = y_spl(x.m)

        # Check that spline evaluates to same as data at reference points
        assert_array_almost_equal(y_spl_test, y.m)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize("tfm_analysis", ("fft", "geometric", "huygens"))
def test_exec_tfm_spline_output(seq_sys_for_analyses, tfm_analysis, caplog):
    opsys = seq_sys_for_analyses

    try:
        out = getattr(opsys.analyses, f"run_{tfm_analysis}_tfm")()
    except RuntimeError as e:
        assert "No data series found in the results." == str(e)
        return

    x = out.x

    for field in opsys.system_data.fields:
        y = out[field]
        y_spl = out.make_spline(field)

        y_spl_test = y_spl(x.m)

        # Check that spline evaluates to same as data at reference points
        assert_array_almost_equal(y_spl_test, y.m)

    assert_max_log_level(caplog.records, logging.INFO)
