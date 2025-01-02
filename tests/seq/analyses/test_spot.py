"""Test Spot analyses."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import (
    assert_entries_in_data_str,
    assert_export_import_task_settings_json,
    assert_max_log_level,
)


@pytest.fixture(scope="module")
def wide_angle_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Wide angle lens 100 degree field.zmx")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system

    yield opsys_


def test_verify_standard_spot_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    with opsys.analyses.open_standard_spot() as an:
        assert an.is_open

        assert an.surf is opsys.image_surface
        assert an.field == "all"
        assert an.wave == "all"
        assert an.ray_density == 6
        assert an.pattern == "hexapolar"
        assert an.refer_to == "chief"
        assert not an.use_direction_cosines
        assert not an.use_pol
        assert not an.scatter_rays

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_standard_spot_export_import_settings_json(wide_angle_sys, tmp_path, caplog):
    opsys = wide_angle_sys

    new_settings = {
        "surf": opsys.stop_surface,
        "field": opsys.system_data.fields.maximum_mag,
        "wave": opsys.primary_wavelength,
        "use_pol": True,
        "ray_density": 10,
        "pattern": "square",
    }
    with opsys.analyses.open_standard_spot() as an:
        assert_export_import_task_settings_json(an, tmp_path, **new_settings)

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_standard_spot_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    out = opsys.analyses.run_standard_spot()

    assert out.metadata.spatial_units == opsys.lens_units

    assert len(out.spot_info) == len(opsys.system_data.fields) * len(opsys.system_data.wavelengths)
    for field in opsys.system_data.fields:
        for wave in opsys.system_data.wavelengths:
            info = out[(field, wave)]

            assert info.field == field.getdata()
            assert info.wavelength == wave.getdata()

            if field.x.m == 0:
                assert info.x_reference.m == 0
            else:
                assert info.x_reference.m != 0

            if field.y.m == 0:
                assert info.y_reference.m == 0
            else:
                assert info.y_reference.m != 0

    assert_entries_in_data_str(str(out), type(out.metadata))

    assert_max_log_level(caplog.records, logging.INFO)
