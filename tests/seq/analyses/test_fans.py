"""Test Fan analyses."""

import logging

import numpy as np
from numpy.testing import assert_array_almost_equal, assert_array_equal
import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import (
    assert_entries_in_data_str,
    assert_export_import_task_settings_json,
    assert_max_log_level,
    assert_no_nan_or_inf,
)


@pytest.fixture(scope="module")
def wide_angle_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Wide angle lens 100 degree field.zmx")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system

    yield opsys_


def test_verify_opd_fan_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys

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


def test_opd_fan_export_import_settings_json(wide_angle_sys, tmp_path, caplog):
    opsys = wide_angle_sys

    new_settings = {
        "surf": opsys.stop_surface,
        "field": opsys.system_data.fields.maximum_y,
        "wave": opsys.primary_wavelength,
        "num_rays": 50,
        "check_aper": False,
    }
    with opsys.analyses.open_opd_fan() as an:
        assert_export_import_task_settings_json(an, tmp_path, **new_settings)

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_opd_fan_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys
    sys_fields = opsys.system_data.fields
    sys_waves = opsys.system_data.wavelengths

    out = opsys.analyses.run_opd_fan()

    assert out.units_x.dimensionless
    assert out.units_y.dimensionless

    x = out.x
    y = out.y

    assert len(y.dtype.names) == 2 * len(sys_fields) * len(sys_waves)

    for field in sys_fields:
        for wave in sys_waves:
            assert out.has_field_data(field)
            assert out.has_wave_data(wave)

            data = out.get((field, wave))
            assert isinstance(data, np.ndarray)
            assert data.shape == (2, x.size)
            assert_no_nan_or_inf(data)

            tan, sag = data
            assert_array_equal(tan, out[f"{field.name}_{wave.name}_tan"])
            assert_array_equal(sag, out[f"{field.name}_{wave.name}_sag"])

    assert_entries_in_data_str(str(out), type(out.metadata))

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_opd_fan_spline_output(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    out = opsys.analyses.run_opd_fan()
    x = out.x

    for field in opsys.system_data.fields:
        for wave in opsys.system_data.wavelengths:
            y = out[(field, wave)]
            y_spl = out.make_spline((field, wave))

            y_spl_test = y_spl(x)

            # Check that spline evaluates to same as data at reference points
            assert_array_almost_equal(y_spl_test, y)

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_pupil_fan_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    with opsys.analyses.open_pupil_aberration_fan() as an:
        assert an.is_open

        assert an.field == "all"
        assert an.wave == "all"
        assert an.num_rays == 20
        assert an.vignette_pupil
        assert an.check_aper

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_pupil_fan_export_import_settings_json(wide_angle_sys, tmp_path, caplog):
    opsys = wide_angle_sys

    new_settings = {
        "field": opsys.system_data.fields.minimum_y,
        "wave": opsys.system_data.wavelengths.maximum,
        "num_rays": 30,
        "vignette_pupil": False,
    }
    with opsys.analyses.open_pupil_aberration_fan() as an:
        assert_export_import_task_settings_json(an, tmp_path, **new_settings)

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_pupil_fan_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys
    sys_fields = opsys.system_data.fields
    sys_waves = opsys.system_data.wavelengths

    out = opsys.analyses.run_pupil_aberration_fan()

    assert out.units_x.dimensionless
    assert out.units_y.dimensionless

    x = out.x
    y = out.y

    assert len(y.dtype.names) == 2 * len(sys_fields) * len(sys_waves)

    for field in sys_fields:
        for wave in sys_waves:
            assert out.has_field_data(field)
            assert out.has_wave_data(wave)

            data = out.get((field, wave))
            assert isinstance(data, np.ndarray)
            assert data.shape == (2, x.size)
            assert_no_nan_or_inf(data)

            tan, sag = data
            assert_array_equal(tan, out[f"{field.name}_{wave.name}_tan"])
            assert_array_equal(sag, out[f"{field.name}_{wave.name}_sag"])

    assert_entries_in_data_str(str(out), type(out.metadata))

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_pupil_fan_spline_output(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    out = opsys.analyses.run_pupil_aberration_fan()
    x = out.x

    for field in opsys.system_data.fields:
        for wave in opsys.system_data.wavelengths:
            y = out[(field, wave)]
            y_spl = out.make_spline((field, wave))

            y_spl_test = y_spl(x)

            # Check that spline evaluates to same as data at reference points
            assert_array_almost_equal(y_spl_test, y)

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_ray_fan_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys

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


def test_ray_fan_export_import_settings_json(wide_angle_sys, tmp_path, caplog):
    opsys = wide_angle_sys

    new_settings = {
        "surf": opsys.stop_surface.number + 1,
        "field": opsys.system_data.fields.maximum_mag,
        "num_rays": 90,
        "check_aper": False,
    }
    with opsys.analyses.open_ray_fan() as an:
        assert_export_import_task_settings_json(an, tmp_path, **new_settings)

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_ray_fan_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys
    sys_fields = opsys.system_data.fields
    sys_waves = opsys.system_data.wavelengths

    out = opsys.analyses.run_ray_fan()

    assert out.units_x.dimensionless
    assert out.units_y == zmx.Unit("um")

    x = out.x
    yq = out.y
    assert yq.units == out.units_y
    y = yq.m

    assert len(y.dtype.names) == 2 * len(sys_fields) * len(sys_waves)

    for field in sys_fields:
        for wave in sys_waves:
            assert out.has_field_data(field)
            assert out.has_wave_data(wave)

            data = out.get((field, wave))
            assert isinstance(data, zmx.Quantity)
            assert isinstance(data.m, np.ndarray)
            assert data.shape == (2, x.size)
            assert_no_nan_or_inf(data.m)

            tan, sag = data
            assert_array_equal(tan.m, out[f"{field.name}_{wave.name}_tan"].m)
            assert_array_equal(sag.m, out[f"{field.name}_{wave.name}_sag"].m)

    assert_entries_in_data_str(str(out), type(out.metadata))

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_ray_fan_spline_output(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    out = opsys.analyses.run_ray_fan()
    x = out.x

    for field in opsys.system_data.fields:
        for wave in opsys.system_data.wavelengths:
            y = out[(field, wave)]
            y_spl = out.make_spline((field, wave))

            y_spl_test = y_spl(x)

            # Check that spline evaluates to same as data at reference points
            assert_array_almost_equal(y_spl_test, y.m)

    assert_max_log_level(caplog.records, logging.INFO)
