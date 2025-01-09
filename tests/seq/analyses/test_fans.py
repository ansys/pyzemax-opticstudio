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
