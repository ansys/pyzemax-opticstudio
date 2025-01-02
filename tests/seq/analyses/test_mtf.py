"""Test MTF analyses."""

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
def cooke_triplet_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Cooke 40 degree field.zmx")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system

    yield opsys_


def test_verify_fft_mtf_default_settings(cooke_triplet_sys, caplog):
    opsys = cooke_triplet_sys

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


def test_fft_mtf_export_import_settings_json(cooke_triplet_sys, tmp_path, caplog):
    opsys = cooke_triplet_sys

    new_settings = {
        "field": 2,
        "wave": opsys.primary_wavelength,
        "mtf_type": "phase",
        "sampling": "512x512",
        "show_diff_lim": True,
        "use_pol": True,
    }
    with opsys.analyses.open_fft_mtf() as an:
        assert_export_import_task_settings_json(an, tmp_path, **new_settings)

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_fft_mtf_default_settings(cooke_triplet_sys, caplog):
    opsys = cooke_triplet_sys

    out = opsys.analyses.run_fft_mtf()

    assert out.is_polychromatic
    assert out.metadata.mtf_type == "modulation"
    assert not out.has_diff_lim_data
    assert out.units_x == opsys.system_data.units.mtf_units
    assert out.units_y.dimensionless

    y = out.y
    assert len(y.dtype.names) == 2 * len(opsys.system_data.fields)  # tan, sag for each field
    tan_data = out.tan
    sag_data = out.sag
    assert len(tan_data.dtype.names) == len(opsys.system_data.fields)
    assert len(sag_data.dtype.names) == len(opsys.system_data.fields)

    p_iter = iter(y.dtype.names)
    for field, (tan_name, sag_name) in zip(opsys.system_data.fields, zip(p_iter, p_iter)):
        assert tan_name == f"{field.name}_tan"
        assert sag_name == f"{field.name}_sag"

        assert out.has_field_data(field)
        assert out.has_field_data(field.name)

        fdata = out.get(field)
        assert isinstance(fdata, np.ndarray) and len(fdata) == 2
        ftan, fsag = fdata
        assert_array_equal(ftan, y[f"{field.name}_tan"])
        assert_array_equal(fsag, y[f"{field.name}_sag"])

        assert_array_equal(tan_data[field.name], ftan)
        assert_array_equal(sag_data[field.name], fsag)

        assert_no_nan_or_inf(ftan)
        assert_no_nan_or_inf(fsag)

    # Symmetric system so on-axis field should give equal results in tan, sag planes
    onax_tan, onax_sag = out[opsys.get_field(1)]
    assert_array_almost_equal(onax_tan, onax_sag, decimal=10)

    with pytest.raises(ValueError, match="does not contain diffraction limited"):
        out["diff_lim"]

    assert_entries_in_data_str(str(out), type(out.metadata))

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_fft_mtf_spline_output(cooke_triplet_sys, caplog):
    opsys = cooke_triplet_sys

    out = opsys.analyses.run_fft_mtf()
    x = out.x

    for field in opsys.system_data.fields:
        y = out[field]
        y_spl = out.make_spline(field)

        y_spl_test = y_spl(x.m)

        # Check that spline evaluates to same as data at reference points
        assert_array_almost_equal(y_spl_test, y)

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_geometric_mtf_default_settings(cooke_triplet_sys, caplog):
    opsys = cooke_triplet_sys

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


def test_geometric_mtf_export_import_settings_json(cooke_triplet_sys, tmp_path, caplog):
    opsys = cooke_triplet_sys

    new_settings = {
        "field": 2,
        "wave": opsys.primary_wavelength,
        "sampling": "512x512",
        "multiply_by_diff_lim": False,
        "use_pol": True,
        "scatter_rays": True,
    }
    with opsys.analyses.open_geometric_mtf() as an:
        assert_export_import_task_settings_json(an, tmp_path, **new_settings)

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_geometric_mtf_default_settings(cooke_triplet_sys, caplog):
    opsys = cooke_triplet_sys

    out = opsys.analyses.run_geometric_mtf()

    assert out.is_polychromatic
    assert out.units_x == opsys.system_data.units.mtf_units
    assert out.units_y.dimensionless

    y = out.y
    assert len(y.dtype.names) == 2 * len(opsys.system_data.fields)  # tan, sag for each field
    tan_data = out.tan
    sag_data = out.sag
    assert len(tan_data.dtype.names) == len(opsys.system_data.fields)
    assert len(sag_data.dtype.names) == len(opsys.system_data.fields)

    p_iter = iter(y.dtype.names)
    for field, (tan_name, sag_name) in zip(opsys.system_data.fields, zip(p_iter, p_iter)):
        assert tan_name == f"{field.name}_tan"
        assert sag_name == f"{field.name}_sag"

        assert out.has_field_data(field)
        assert out.has_field_data(field.name)

        fdata = out.get(field)
        assert isinstance(fdata, np.ndarray) and len(fdata) == 2
        ftan, fsag = fdata
        assert_array_equal(ftan, y[f"{field.name}_tan"])
        assert_array_equal(fsag, y[f"{field.name}_sag"])

        assert_array_equal(tan_data[field.name], ftan)
        assert_array_equal(sag_data[field.name], fsag)

        assert_no_nan_or_inf(ftan)
        assert_no_nan_or_inf(fsag)

    # Symmetric system so on-axis field should give equal results in tan, sag planes
    onax_tan, onax_sag = out[opsys.get_field(1)]
    assert_array_almost_equal(onax_tan, onax_sag, decimal=10)

    assert_entries_in_data_str(str(out), type(out.metadata))

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_geometric_mtf_spline_output(cooke_triplet_sys, caplog):
    opsys = cooke_triplet_sys

    out = opsys.analyses.run_geometric_mtf()
    x = out.x

    for field in opsys.system_data.fields:
        y = out[field]
        y_spl = out.make_spline(field)

        y_spl_test = y_spl(x.m)

        # Check that spline evaluates to same as data at reference points
        assert_array_almost_equal(y_spl_test, y)

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_huygens_mtf_default_settings(cooke_triplet_sys, caplog):
    opsys = cooke_triplet_sys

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


def test_huygens_mtf_export_import_settings_json(cooke_triplet_sys, tmp_path, caplog):
    opsys = cooke_triplet_sys

    new_settings = {
        "field": 3,
        "wave": opsys.primary_wavelength,
        "image_sampling": "512x512",
        "pupil_sampling": "256x256",
        "use_pol": True,
        "image_delta": 0.1,
    }
    with opsys.analyses.open_huygens_mtf() as an:
        assert_export_import_task_settings_json(an, tmp_path, **new_settings)

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_huygens_mtf_default_settings(cooke_triplet_sys, caplog):
    opsys = cooke_triplet_sys

    out = opsys.analyses.run_huygens_mtf()

    assert out.is_polychromatic
    assert out.units_x == opsys.system_data.units.mtf_units
    assert out.units_y.dimensionless

    y = out.y
    assert len(y.dtype.names) == 2 * len(opsys.system_data.fields)  # tan, sag for each field
    tan_data = out.tan
    sag_data = out.sag
    assert len(tan_data.dtype.names) == len(opsys.system_data.fields)
    assert len(sag_data.dtype.names) == len(opsys.system_data.fields)

    p_iter = iter(y.dtype.names)
    for field, (tan_name, sag_name) in zip(opsys.system_data.fields, zip(p_iter, p_iter)):
        assert tan_name == f"{field.name}_tan"
        assert sag_name == f"{field.name}_sag"

        assert out.has_field_data(field)
        assert out.has_field_data(field.name)

        fdata = out.get(field)
        assert isinstance(fdata, np.ndarray) and len(fdata) == 2
        ftan, fsag = fdata
        assert_array_equal(ftan, y[f"{field.name}_tan"])
        assert_array_equal(fsag, y[f"{field.name}_sag"])

        assert_array_equal(tan_data[field.name], ftan)
        assert_array_equal(sag_data[field.name], fsag)

        assert_no_nan_or_inf(ftan)
        assert_no_nan_or_inf(fsag)

    # Symmetric system so on-axis field should give equal results in tan, sag planes...
    onax_tan, onax_sag = out[opsys.get_field(1)]
    x = out.x.m
    # ... but only trial this up to max_freq of 400 cycles/mm as diff. mtf "rings" above this
    mask = x < 400
    assert_array_almost_equal(onax_tan[mask], onax_sag[mask], decimal=10)

    assert_entries_in_data_str(str(out), type(out.metadata))

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_huygens_mtf_spline_output(cooke_triplet_sys, caplog):
    opsys = cooke_triplet_sys

    out = opsys.analyses.run_huygens_mtf()
    x = out.x

    for field in opsys.system_data.fields:
        y = out[field]
        y_spl = out.make_spline(field)

        y_spl_test = y_spl(x.m)

        # Check that spline evaluates to same as data at reference points
        assert_array_almost_equal(y_spl_test, y)

    assert_max_log_level(caplog.records, logging.INFO)
