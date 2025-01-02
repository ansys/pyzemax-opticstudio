"""Test PSF analyses."""

import logging

from numpy.testing import assert_array_almost_equal
import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import (
    assert_entries_in_data_str,
    assert_export_import_task_settings_json,
    assert_max_at_center,
    assert_max_log_level,
    assert_no_nan_or_inf,
)


@pytest.fixture(scope="module")
def double_gauss_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system

    yield opsys_


def test_verify_fft_psf_default_settings(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    with opsys.analyses.open_fft_psf() as an:
        assert an.is_open

        assert an.surf is opsys.image_surface
        assert an.field is opsys.get_field(1)
        assert an.wave == "all"
        assert an.psf_type == "intensity"
        assert an.sampling == "64x64"
        assert an.rotation == 0
        assert an.image_delta.m == 0
        assert not an.use_pol
        assert not an.normalize

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_fft_psf_export_import_settings_json(double_gauss_sys, tmp_path, caplog):
    opsys = double_gauss_sys

    new_settings = {
        "field": 3,
        "wave": opsys.primary_wavelength,
        "psf_type": "real",
        "sampling": "256x256",
        "use_pol": True,
        "image_delta": 0.01,
    }
    with opsys.analyses.open_fft_psf() as an:
        assert_export_import_task_settings_json(an, tmp_path, **new_settings)

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_fft_psf_default_settings(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    out = opsys.analyses.run_fft_psf()

    assert out.is_polychromatic
    assert out.metadata.psf_type == "intensity"
    assert out.units_x == zmx.Unit("um")
    assert out.units_y == zmx.Unit("um")
    assert out.units_z.dimensionless

    zq = out.z
    assert zq.units == out.units_z
    z = zq.m
    assert z.shape == out.shape
    assert_no_nan_or_inf(z)
    assert_max_at_center(z, off=1)

    assert_entries_in_data_str(str(out), type(out.metadata))

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_fft_psf_grid_interp_output(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    out = opsys.analyses.run_fft_psf()
    X, Y = out.grid.m
    Z = out.z.m

    interp = out.make_grid_interp()
    Z_interp_test = interp((X, Y))

    # Check that the grid interpolator evaluates to same as data at reference points
    assert_array_almost_equal(Z_interp_test, Z)

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_hugyens_psf_default_settings(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    with opsys.analyses.open_huygens_psf() as an:
        assert an.is_open

        assert an.field is opsys.get_field(1)
        assert an.wave == "all"
        assert an.psf_type == "intensity"
        assert an.pupil_sampling == "32x32"
        assert an.image_sampling == "32x32"
        assert an.rotation == 0
        assert an.image_delta.m == 0
        assert not an.use_pol
        assert not an.normalize
        assert not an.use_centroid

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_huygens_psf_export_import_settings_json(double_gauss_sys, tmp_path, caplog):
    opsys = double_gauss_sys

    new_settings = {
        "field": 2,
        "wave": opsys.primary_wavelength,
        "psf_type": "real",
        "image_sampling": "256x256",
        "pupil_sampling": "512x512",
        "use_pol": True,
        "image_delta": 0.01,
        "use_centroid": True,
    }
    with opsys.analyses.open_huygens_psf() as an:
        assert_export_import_task_settings_json(an, tmp_path, **new_settings)

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_huygens_psf_default_settings(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    out = opsys.analyses.run_huygens_psf()

    assert out.is_polychromatic
    assert out.metadata.psf_type == "intensity"
    assert out.units_x == zmx.Unit("um")
    assert out.units_y == zmx.Unit("um")
    assert out.units_z.dimensionless

    zq = out.z
    assert zq.units == out.units_z
    z = zq.m
    assert z.shape == out.shape
    assert_no_nan_or_inf(z)
    assert_max_at_center(z)

    assert_entries_in_data_str(str(out), type(out.metadata))

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_huygens_psf_grid_interp_output(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    out = opsys.analyses.run_huygens_psf()
    X, Y = out.grid.m
    Z = out.z.m

    interp = out.make_grid_interp()
    Z_interp_test = interp((X, Y))

    # Check that the grid interpolator evaluates to same as data at reference points
    assert_array_almost_equal(Z_interp_test, Z)

    assert_max_log_level(caplog.records, logging.INFO)
