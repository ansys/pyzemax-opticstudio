"""Test FFT-MTF analysis."""

import logging

from numpy.testing import assert_array_almost_equal
import pytest

import ansys.zos.com as pyzos

from ...utils import (
    assert_export_import_task_settings_json,
    assert_max_log_level,
    assert_no_nan_or_inf,
)


@pytest.fixture(scope="module")
def wide_angle_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Wide angle lens 100 degree field.zmx")
    opsys_: pyzos.typing.SeqSystem = zos_conn.primary_system

    yield opsys_


def test_verify_fft_mtf_default_settings(wide_angle_sys, caplog):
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


def test_fft_mtf_export_import_settings_json(wide_angle_sys, tmp_path, caplog):
    opsys = wide_angle_sys

    new_settings = {
        "data_type": "spot",
        "field_density": 80,
        "method": "rect_array",
        "ray_density": "256x256",
        "refer_to": "chief",
        "use_pol": True,
        "remove_vign": False,
    }
    with opsys.analyses.open_rms_field() as an:
        assert_export_import_task_settings_json(an, tmp_path, **new_settings)

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_rms_field_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    out = opsys.analyses.run_rms_field()

    assert out.has_poly_data
    assert out.data_type == "wavefront"
    assert not out.has_diff_lim_data
    assert out.units_x == pyzos.Unit("degrees")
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
