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

"""Test Fan analyses."""

import logging

import numpy as np
from numpy.testing import assert_array_almost_equal, assert_array_equal
import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import (
    assert_max_log_level,
    assert_no_nan_or_inf,
    evaluate_lazy_settings,
    get_expected_fields,
    get_expected_waves,
)


def test_verify_opd_fan_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_opd_fan() as an:
        assert an.is_open

        assert an.surf is opsys.image_surface
        assert an.field == "all"
        assert an.wave == "all"
        assert an.num_rays == 20
        assert an.vignette_pupil
        assert an.check_aper

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"field": "opsys.system_data.fields.maximum_mag", "num_rays": 50},
        {"wave": "opsys.primary_wavelength", "vignette_pupil": False},
        {"field": 1, "wave": 1, "surf": "opsys.stop_surface"},
        {"check_aper": False, "num_rays": 78},
    ),
)
def test_exec_opd_fan(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_opd_fan(**settings)

    assert out.units_x.dimensionless
    assert out.units_y.dimensionless

    expect_fields = get_expected_fields(settings, opsys=opsys)
    expect_waves = get_expected_waves(settings, opsys=opsys)

    x = out.x
    yq = out.y
    assert yq.units == out.units_y
    y = yq.m

    assert len(y.dtype.names) == 2 * len(expect_fields) * len(expect_waves)

    for field in expect_fields:
        for wave in expect_waves:
            assert out.has_field_data(field)
            assert out.has_wave_data(wave)

            data = out.get((field, wave))
            assert isinstance(data, zmx.Quantity)
            assert isinstance(data.m, np.ndarray)
            assert data.m.shape == (2, x.size)
            assert_no_nan_or_inf(data.m)

            tan, sag = data.m
            assert_array_equal(tan, out[f"{field.name}_{wave.name}_tan"].m)
            assert_array_equal(sag, out[f"{field.name}_{wave.name}_sag"].m)

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_pupil_fan_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_pupil_aberration_fan() as an:
        assert an.is_open

        assert an.field == "all"
        assert an.wave == "all"
        assert an.num_rays == 20
        assert an.vignette_pupil
        assert an.check_aper

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_full_field_aberration_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_full_field_aberration() as an:
        assert an.is_open

        assert an.field == opsys.system_data.fields[1]
        assert an.wave == opsys.primary_wavelength
        assert an.field_shape in ("rectangular", "elliptical")
        assert an.x_field_width > 0
        assert an.y_field_width > 0
        assert an.x_field_sampling > 0
        assert an.y_field_sampling > 0
        assert an.pupil_sampling == "32x32"
        assert an.display in ("absolute", "relative", "average")
        assert an.decomposition == "zernike_terms"
        assert an.maximum_term > 0
        assert an.aberration_type in ("defocus", "primary_astigmatism", "primary_coma", "specified_term")
        assert an.aberration_number >= 0

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_full_field_aberration(seq_sys_for_slow_analyses, caplog):
    opsys = seq_sys_for_slow_analyses

    settings = {
        "x_field_sampling": 3,
        "y_field_sampling": 3,
        "pupil_sampling": "32x32",
        "display": "absolute",
        "aberration_number": 5,
    }

    out = opsys.analyses.run_full_field_aberration(**settings)

    assert isinstance(out, zmx.typing.FullFieldAberrationOutput)
    assert out.analysis_type == zmx.AnalysisType.FullFieldAberration
    assert out.z.shape == out.shape
    assert out.nx > 0
    assert out.ny > 0
    assert np.isfinite(out.z).any()
    assert not np.isinf(out.z).any()
    assert out.metadata.aberration_type is None
    assert out.metadata.aberration_number == 5

    generic_out = opsys.analyses.run(zmx.AnalysisType.FullFieldAberration, **settings)
    assert isinstance(generic_out, zmx.typing.FullFieldAberrationOutput)

    assert_max_log_level(caplog.records, logging.WARNING)


@pytest.mark.parametrize("aberration_type", ("primary_astigmatism", "primary_coma"))
def test_exec_full_field_aberration_vector_components(seq_sys_for_slow_analyses, aberration_type, caplog):
    opsys = seq_sys_for_slow_analyses

    out = opsys.analyses.run_full_field_aberration(
        x_field_sampling=3,
        y_field_sampling=3,
        pupil_sampling="32x32",
        display="absolute",
        aberration_type=aberration_type,
    )

    assert isinstance(out, zmx.typing.FullFieldAberrationOutput)
    assert out.components == ("magnitude", "angle")
    assert out.z.shape == out.shape
    assert out.magnitude.shape == out.shape
    assert out.angle.shape == out.shape
    assert out.get("magnitude") is out.magnitude
    assert out.get("angle") is out.angle
    assert set(out.all_z) == {"magnitude", "angle"}
    assert np.isfinite(out.magnitude).any()
    assert np.isfinite(out.angle).any()
    assert not np.isinf(out.magnitude).any()
    assert not np.isinf(out.angle).any()

    assert_max_log_level(caplog.records, logging.WARNING)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"field": "opsys.system_data.fields.maximum_y", "num_rays": 32},
        {"wave": "opsys.primary_wavelength", "vignette_pupil": False},
        {"field": 1, "wave": 1},
        {"check_aper": False, "num_rays": 64},
    ),
)
def test_exec_pupil_fan(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_pupil_aberration_fan(**settings)

    assert out.units_x.dimensionless
    assert out.units_y.dimensionless

    expect_fields = get_expected_fields(settings, opsys=opsys)
    expect_waves = get_expected_waves(settings, opsys=opsys)

    x = out.x
    yq = out.y
    assert yq.units == out.units_y
    y = yq.m

    assert len(y.dtype.names) == 2 * len(expect_fields) * len(expect_waves)

    for field in expect_fields:
        for wave in expect_waves:
            assert out.has_field_data(field)
            assert out.has_wave_data(wave)

            data = out.get((field, wave))
            assert isinstance(data, zmx.Quantity)
            assert isinstance(data.m, np.ndarray)
            assert data.m.shape == (2, x.size)
            assert_no_nan_or_inf(data.m)

            tan, sag = data.m
            assert_array_equal(tan, out[f"{field.name}_{wave.name}_tan"].m)
            assert_array_equal(sag, out[f"{field.name}_{wave.name}_sag"].m)

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_ray_fan_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_ray_fan() as an:
        assert an.is_open

        assert an.surf is opsys.image_surface
        assert an.field == "all"
        assert an.wave == "all"
        assert an.num_rays == 20
        assert an.vignette_pupil
        assert an.check_aper
        assert an.tangential == "y"
        assert an.sagittal == "x"

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"field": "opsys.system_data.fields.maximum_mag", "num_rays": 120},
        {"wave": "opsys.primary_wavelength", "vignette_pupil": False},
        {"field": 1, "wave": 1, "surf": "opsys.stop_surface"},
        {"check_aper": False, "num_rays": 78, "tangential": "x", "sagittal": "y"},
    ),
)
def test_exec_ray_fan(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_ray_fan(**settings)

    expect_fields = get_expected_fields(settings, opsys=opsys)
    expect_waves = get_expected_waves(settings, opsys=opsys)

    assert out.units_x.dimensionless
    assert out.units_y == zmx.Unit("um")

    x = out.x
    yq = out.y
    assert yq.units == out.units_y
    y = yq.m

    assert len(y.dtype.names) == 2 * len(expect_fields) * len(expect_waves)

    for field in expect_fields:
        for wave in expect_waves:
            assert out.has_field_data(field)
            assert out.has_wave_data(wave)

            data = out.get((field, wave))
            assert isinstance(data, zmx.Quantity)
            assert isinstance(data.m, np.ndarray)
            assert data.m.shape == (2, x.size)
            assert_no_nan_or_inf(data.m)

            tan, sag = data
            assert_array_equal(tan.m, out[f"{field.name}_{wave.name}_tan"].m)
            assert_array_equal(sag.m, out[f"{field.name}_{wave.name}_sag"].m)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize("fan_analysis", ("opd", "pupil_aberration", "ray"))
def test_exec_mtf_spline_output(seq_sys_for_analyses, fan_analysis, caplog):
    opsys = seq_sys_for_analyses

    out = getattr(opsys.analyses, f"run_{fan_analysis}_fan")()
    x = out.x

    for field in opsys.system_data.fields:
        for wave in opsys.system_data.wavelengths:
            y = out[(field, wave)]
            y_spl = out.make_spline((field, wave))

            y_spl_test = y_spl(x)

            # Check that spline evaluates to same as data at reference points
            assert_array_almost_equal(y_spl_test, y.m)

    assert_max_log_level(caplog.records, logging.INFO)
