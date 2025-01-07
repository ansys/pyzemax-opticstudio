"""Test PSF analyses."""

import logging

from numpy.testing import assert_array_almost_equal
import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import (
    assert_max_at_center,
    assert_max_log_level,
    assert_no_nan_or_inf,
    evaluate_lazy_settings,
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


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"field": "opsys.system_data.fields.maximum_mag", "use_pol": True},
        {"wave": "opsys.primary_wavelength", "normalize": True, "sampling": "512x512"},
        {"field": 1, "psf_type": "phase", "surf": "opsys.stop_surface"},
        {"psf_type": "real", "image_delta": 0.1},
        {"wave": "opsys.system_data.wavelengths.minimum", "field": 2, "use_pol": True},
    ),
)
def test_exec_fft_psf(double_gauss_sys, settings, caplog):
    opsys = double_gauss_sys

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_fft_psf(**settings)

    assert out.is_polychromatic == (settings.get("wave", "all") == "all")
    assert out.metadata.psf_type == settings.get("psf_type", "intensity")
    assert out.units_x == zmx.Unit("um")
    assert out.units_y == zmx.Unit("um")
    if settings.get("psf_type", "intensity") == "phase":
        assert out.units_z == zmx.Unit("degrees")
    else:
        assert out.units_z.dimensionless

    assert len(out.metadata.field) == 1
    field_data = tuple(out.metadata.field.values())[0]

    zq = out.z
    assert zq.units == out.units_z
    z = zq.m
    assert z.shape == out.shape
    assert_no_nan_or_inf(z)
    if (
        settings.get("psf_type", "intensity") != "phase"
        and settings.get("image_delta", 0) == 0
        and field_data.x.m == 0
        and field_data.y.m == 0
    ):
        assert_max_at_center(z, off=1)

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


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"field": "opsys.system_data.fields.maximum_mag", "use_pol": True},
        {"wave": 1, "normalize": True, "image_sampling": "64x64", "pupil_sampling": "256x256"},
        {"field": 1, "psf_type": "phase"},
        {"psf_type": "real", "image_delta": 0.1, "use_centroid": True},
        {"wave": "opsys.system_data.wavelengths.minimum", "field": 2, "use_pol": True},
    ),
)
def test_exec_huygens_psf(double_gauss_sys, settings, caplog):
    opsys = double_gauss_sys

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_huygens_psf(**settings)

    assert out.is_polychromatic == (settings.get("wave", "all") == "all")
    assert out.metadata.psf_type == settings.get("psf_type", "intensity")
    assert out.units_x == zmx.Unit("um")
    assert out.units_y == zmx.Unit("um")
    if settings.get("psf_type", "intensity") == "phase":
        assert out.units_z == zmx.Unit("degrees")
    else:
        assert out.units_z.dimensionless

    assert len(out.metadata.field) == 1
    field_data = tuple(out.metadata.field.values())[0]

    zq = out.z
    assert zq.units == out.units_z
    z = zq.m
    assert z.shape == out.shape
    assert_no_nan_or_inf(z)
    if (
        settings.get("psf_type", "intensity") != "phase"
        and settings.get("image_delta", 0) == 0
        and field_data.x.m == 0
        and field_data.y.m == 0
    ):
        assert_max_at_center(z)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize("psf_analysis", ("fft", "huygens"))
def test_exec_psf_grid_interp_output(double_gauss_sys, psf_analysis, caplog):
    opsys = double_gauss_sys

    out = getattr(opsys.analyses, f"run_{psf_analysis}_psf")()
    X, Y = out.grid.m
    Z = out.z.m

    interp = out.make_grid_interp()
    Z_interp_test = interp((X, Y))

    # Check that the grid interpolator evaluates to same as data at reference points
    assert_array_almost_equal(Z_interp_test, Z)

    assert_max_log_level(caplog.records, logging.INFO)
