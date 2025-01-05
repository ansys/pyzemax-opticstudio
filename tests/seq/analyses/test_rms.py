"""Test RMS analyses."""

import logging

from numpy.testing import assert_array_almost_equal
import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import assert_max_log_level, assert_no_nan_or_inf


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


def test_exec_rms_field_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    out = opsys.analyses.run_rms_field()

    assert out.has_poly_data
    assert out.metadata.data_type == "wavefront"
    assert not out.has_diff_lim_data
    assert out.units_x == zmx.Unit("degrees")
    assert out.units_y.dimensionless

    yq = out.y
    assert yq.units == out.units_y
    y = yq.m
    assert len(y.dtype.names) == len(opsys.system_data.wavelengths) + 1  # plus 1 for the poly data
    assert "poly" in y.dtype.names

    for wave, entry_name in zip(opsys.system_data.wavelengths, y.dtype.names[1:]):
        assert entry_name == wave.name

        assert out.has_wave_data(wave)
        assert out.has_wave_data(wave.name)

        assert_no_nan_or_inf(out[wave])

    assert_no_nan_or_inf(out["poly"])

    with pytest.raises(ValueError, match="does not contain diffraction limited"):
        out["diff_lim"]

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_rms_field_spline_output(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    out = opsys.analyses.run_rms_field()
    x = out.x

    for wave in opsys.system_data.wavelengths:
        y = out[wave]
        y_spl = out.make_spline(wave)

        y_spl_test = y_spl(x.m)

        # Check that spline evaluates to same as data at reference points
        assert_array_almost_equal(y_spl_test, y.m)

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


def test_exec_rms_focus_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    out = opsys.analyses.run_rms_focus()

    assert out.is_polychromatic
    assert out.metadata.data_type == "wavefront"
    assert not out.has_diff_lim_data
    assert out.units_x == opsys.lens_units
    assert out.units_y.dimensionless

    yq = out.y
    assert yq.units == out.units_y
    y = yq.m
    assert len(y.dtype.names) == len(opsys.system_data.fields)

    for field, entry_name in zip(opsys.system_data.fields, y.dtype.names):
        assert entry_name == field.name

        assert out.has_field_data(field)
        assert out.has_field_data(field.name)

        assert_no_nan_or_inf(out[field])

    with pytest.raises(ValueError, match="does not contain diffraction limited"):
        out["diff_lim"]

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_rms_focus_spline_output(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    out = opsys.analyses.run_rms_focus()
    x = out.x

    for field in opsys.system_data.fields:
        y = out[field]
        y_spl = out.make_spline(field)

        y_spl_test = y_spl(x.m)

        # Check that spline evaluates to same as data at reference points
        assert_array_almost_equal(y_spl_test, y.m)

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


def test_exec_rms_wavelength_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    out = opsys.analyses.run_rms_wavelength()

    assert out.metadata.data_type == "wavefront"
    assert not out.has_diff_lim_data
    assert out.units_x == opsys.system_data.wavelengths.units
    assert out.units_y.dimensionless

    yq = out.y
    assert yq.units == out.units_y
    y = yq.m
    assert len(y.dtype.names) == len(opsys.system_data.fields)

    for field, entry_name in zip(opsys.system_data.fields, y.dtype.names):
        assert entry_name == field.name

        assert out.has_field_data(field)
        assert out.has_field_data(field.name)

        assert_no_nan_or_inf(out[field])

    with pytest.raises(ValueError, match="does not contain diffraction limited"):
        out["diff_lim"]

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_rms_wavelength_spline_output(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    out = opsys.analyses.run_rms_wavelength()
    x = out.x

    for field in opsys.system_data.fields:
        y = out[field]
        y_spl = out.make_spline(field)

        y_spl_test = y_spl(x.m)

        # Check that spline evaluates to same as data at reference points
        assert_array_almost_equal(y_spl_test, y.m)

    assert_max_log_level(caplog.records, logging.INFO)
