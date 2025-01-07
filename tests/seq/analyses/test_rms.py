"""Test RMS analyses."""

import logging

from numpy.testing import assert_array_almost_equal
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.sysdata.field import Field
from ansys.zemax.opticstudio.sysdata.wavelength import Wavelength

from ...utils import (
    assert_max_log_level,
    assert_no_nan_or_inf,
    evaluate_lazy_settings,
    get_expected_fields,
    get_expected_waves,
)


@pytest.fixture(scope="module")
def wide_angle_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Wide angle lens 100 degree field.zmx")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system

    yield opsys_


def test_verify_rms_field_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    with opsys.analyses.open_rms_field() as an:
        assert an.is_open

        assert an.wave == "all"
        assert an.data_type == "wavefront"
        assert an.field_density == 75
        assert an.ray_density == 10
        assert an.refer_to == "centroid"
        assert an.method == "gauss_quad"
        assert an.orientation == "+y"
        assert not an.show_diff_lim
        assert not an.use_pol
        assert an.remove_vign

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {
            "data_type": "spot",
            "use_pol": True,
            "refer_to": "chief",
        },
        {"wave": "opsys.primary_wavelength", "field_density": 50, "ray_density": 14},
        {"method": "rect_array", "ray_density": "64x64", "show_diff_lim": True},
        {"wave": "opsys.primary_wavelength", "data_type": "strehl", "remove_vign": False},
    ),
)
def test_exec_rms_field(wide_angle_sys, settings, caplog):
    opsys = wide_angle_sys

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_rms_field(**settings)

    assert out.has_poly_data == (settings.get("wave", "all") == "all")
    assert out.metadata.data_type == settings.get("data_type", "wavefront")
    assert out.has_diff_lim_data == settings.get("show_diff_lim", False)
    assert out.units_x == zmx.Unit("degrees")
    match settings.get("data_type", "wavefront"):
        case "wavefront" | "strehl":
            assert out.units_y.dimensionless
        case "spot" | "xspot" | "yspot":
            assert out.units_y == zmx.Unit("um")

    expect_waves = get_expected_waves(settings, opsys=opsys)
    if settings.get("wave", "all") == "all":
        expect_waves = ("poly",) + expect_waves
    if settings.get("show_diff_lim", False):
        expect_waves = expect_waves + ("diff_lim",)

    yq = out.y
    assert yq.units == out.units_y
    y = yq.m
    assert len(y.dtype.names) == len(expect_waves)

    for wave, entry_name in zip(expect_waves, y.dtype.names):
        if isinstance(wave, Wavelength):
            wav_name = wave.name

            assert out.has_wave_data(wave)
            assert out.has_wave_data(wav_name)
        else:
            wav_name = wave

        assert entry_name == wav_name
        assert_no_nan_or_inf(out[wave])

    if out.has_poly_data:
        assert_no_nan_or_inf(out["poly"])
    else:
        with pytest.raises(ValueError, match="does not contain polychromatic"):
            out["poly"]

    if out.has_diff_lim_data:
        assert_no_nan_or_inf(out["diff_lim"])
    else:
        with pytest.raises(ValueError, match="does not contain diffraction limited"):
            out["diff_lim"]

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_rms_focus_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    with opsys.analyses.open_rms_focus() as an:
        assert an.is_open

        assert an.wave == "all"
        assert an.data_type == "wavefront"
        assert an.focus_density == 15
        assert an.ray_density == 10
        assert an.refer_to == "centroid"
        assert an.method == "gauss_quad"
        assert an.min_defocus.u == opsys.lens_units
        assert an.max_defocus.u == opsys.lens_units
        assert an.min_defocus.m == -0.01
        assert an.max_defocus.m == 0.01
        assert not an.show_diff_lim
        assert not an.use_pol

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {
            "data_type": "xspot",
            "use_pol": True,
            "refer_to": "chief",
        },
        {"wave": "opsys.primary_wavelength", "focus_density": 20, "ray_density": 14},
        {"method": "rect_array", "ray_density": "64x64", "show_diff_lim": True},
        {"wave": "opsys.system_data.wavelengths.maximum", "data_type": "strehl"},
        {"min_defocus": "-25 um", "max_defocus": "25 um", "use_pol": True},
    ),
)
def test_exec_rms_focus(wide_angle_sys, settings, caplog):
    opsys = wide_angle_sys

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_rms_focus(**settings)

    assert out.is_polychromatic == (settings.get("wave", "all") == "all")
    assert out.metadata.data_type == settings.get("data_type", "wavefront")
    assert out.has_diff_lim_data == settings.get("show_diff_lim", False)
    assert out.units_x == opsys.lens_units
    match settings.get("data_type", "wavefront"):
        case "wavefront" | "strehl":
            assert out.units_y.dimensionless
        case "spot" | "xspot" | "yspot":
            assert out.units_y == zmx.Unit("um")

    expect_fields = tuple(opsys.system_data.fields)

    if settings.get("show_diff_lim", False):
        expect_fields = expect_fields + ("diff_lim",)

    yq = out.y
    assert yq.units == out.units_y
    y = yq.m
    assert len(y.dtype.names) == len(expect_fields)

    for field, entry_name in zip(expect_fields, y.dtype.names):
        if isinstance(field, Field):
            fld_name = field.name

            assert out.has_field_data(field)
            assert out.has_field_data(fld_name)
        else:
            fld_name = field

        assert entry_name == fld_name
        assert_no_nan_or_inf(out[field])

    if out.has_diff_lim_data:
        assert_no_nan_or_inf(out["diff_lim"])
    else:
        with pytest.raises(ValueError, match="does not contain diffraction limited"):
            out["diff_lim"]

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_rms_wavelength_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    with opsys.analyses.open_rms_wavelength() as an:
        assert an.is_open

        assert an.field == "all"
        assert an.data_type == "wavefront"
        assert an.wave_density == 75
        assert an.ray_density == 10
        assert an.refer_to == "centroid"
        assert an.method == "gauss_quad"
        assert not an.show_diff_lim
        assert not an.use_pol

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {
            "data_type": "yspot",
            "use_pol": True,
            "refer_to": "chief",
        },
        {"field": 1, "wave_density": 60, "ray_density": 8},
        {"method": "rect_array", "ray_density": "64x64", "show_diff_lim": True},
        {"field": "opsys.system_data.fields.maximum_y", "data_type": "strehl"},
        {"field": 2, "show_diff_lim": True, "use_pol": True},
    ),
)
def test_exec_rms_wavelength(wide_angle_sys, settings, caplog):
    opsys = wide_angle_sys

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_rms_wavelength(**settings)

    assert out.metadata.data_type == settings.get("data_type", "wavefront")
    assert out.has_diff_lim_data == settings.get("show_diff_lim", False)
    assert out.units_x == opsys.system_data.wavelengths.units
    match settings.get("data_type", "wavefront"):
        case "wavefront" | "strehl":
            assert out.units_y.dimensionless
        case "spot" | "xspot" | "yspot":
            assert out.units_y == zmx.Unit("um")

    expect_fields = get_expected_fields(settings, opsys=opsys)
    if settings.get("show_diff_lim", False):
        expect_fields = expect_fields + ("diff_lim",)

    yq = out.y
    assert yq.units == out.units_y
    y = yq.m
    assert len(y.dtype.names) == len(expect_fields)

    for field, entry_name in zip(expect_fields, y.dtype.names):
        if isinstance(field, Field):
            fld_name = field.name

            assert out.has_field_data(field)
            assert out.has_field_data(fld_name)
        else:
            fld_name = field

        assert entry_name == fld_name
        assert_no_nan_or_inf(out[field])

    if out.has_diff_lim_data:
        assert_no_nan_or_inf(out["diff_lim"])
    else:
        with pytest.raises(ValueError, match="does not contain diffraction limited"):
            out["diff_lim"]

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize("rms_analysis", ("field", "wavelength", "focus"))
def test_exec_rms_spline_output(wide_angle_sys, rms_analysis, caplog):
    opsys = wide_angle_sys

    out = getattr(opsys.analyses, f"run_rms_{rms_analysis}")()
    x = out.x

    objs = opsys.system_data.wavelengths if rms_analysis == "field" else opsys.system_data.fields

    for obj in objs:
        y = out[obj]
        y_spl = out.make_spline(obj)

        y_spl_test = y_spl(x.m)

        # Check that spline evaluates to same as data at reference points
        assert_array_almost_equal(y_spl_test, y.m)

    assert_max_log_level(caplog.records, logging.INFO)
