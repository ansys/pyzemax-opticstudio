"""Test FFT-PSF analysis."""

import logging

from numpy.testing import assert_array_almost_equal
import pytest

import ansys.zos.com as pyzos

from ...utils import (
    assert_equal_task_settings,
    assert_max_at_center,
    assert_max_log_level,
    assert_no_nan_or_inf,
)


@pytest.fixture(scope="module")
def double_gauss_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")
    opsys_: pyzos.typing.SeqSystem = zos_conn.primary_system

    yield opsys_


def test_verify_fft_psf_default_settings(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    with opsys.analyses.open_fft_psf() as an:
        assert an.is_open

        assert an.surf == opsys.image_surface
        assert an.field.name == opsys.get_field(1).name
        assert an.field.number == opsys.get_field(1).number
        assert an.wave == "all"
        assert an.psf_type == "linear"
        assert an.sampling == "64x64"
        assert an.rotation == 0
        assert an.image_delta.m == 0
        assert not an.use_pol
        assert not an.normalize

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_fft_psf_export_import_settings_json(double_gauss_sys, tmp_path, caplog):
    opsys = double_gauss_sys

    temp_file = tmp_path / "temp_settings.json"
    with opsys.analyses.open_fft_psf() as an:
        assert an.is_open

        # Change a bunch of settings and store in dict format...
        initial_settings_dict = an.settings(
            field=3,
            wave=opsys.primary_wavelength,
            psf_type="real",
            sampling="256x256",
            use_pol=True,
            image_delta=0.01,
        ).asdict()

        # ... then export these settings to a JSON file.
        an.export_settings(temp_file)

        assert temp_file.is_file()

        # Now change the settings again...
        an.settings(
            field=1,
            wave="all",
            psf_type="linear",
            sampling="512x512",
            use_pol=False,
            image_delta=0,
        )

        # ... but import the JSON file so that they should get changed
        # back to the prior setting values.
        an.import_settings(temp_file)
        final_settings_dict = an.settings_view.asdict()

        assert_equal_task_settings(initial_settings_dict, final_settings_dict)

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_fft_psf_default_settings(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    out = opsys.analyses.run_fft_psf()

    assert out.is_polychromatic
    assert out.psf_type == "linear"
    assert out.units_x == pyzos.Unit("um")
    assert out.units_y == pyzos.Unit("um")
    assert out.units_z.dimensionless

    zq = out.z
    assert zq.units == out.units_z
    z = zq.m
    assert z.shape == out.shape
    assert_no_nan_or_inf(z)
    assert_max_at_center(z, off=1)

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
