"""Test FFT-PSF analysis."""

import logging

import pytest

import ansys.zos.com as pyzos

from ...utils import assert_equal_task_settings, assert_max_log_level


@pytest.fixture(scope="module")
def wide_angle_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Wide angle lens 200 degree field.zmx")
    opsys_: pyzos.typing.SeqSystem = zos_conn.primary_system

    yield opsys_


def test_verify_wavefront_map_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    with opsys.analyses.open_wavefront_map() as an:
        assert an.is_open

        assert an.surf == opsys.image_surface
        assert an.field.name == opsys.get_field(1).name
        assert an.field.number == opsys.get_field(1).number
        assert an.wave.name == opsys.primary_wavelength.name
        assert an.wave.number == opsys.primary_wavelength.number
        assert an.sampling == "64x64"
        assert an.polarization is None
        assert not an.ref_to_primary
        assert an.use_exit_pupil
        assert not an.remove_tilt
        assert an.subaper_x == 0
        assert an.subaper_y == 0
        assert an.subaper_r == 1

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_wavefront_map_export_import_settings_json(wide_angle_sys, tmp_path, caplog):
    opsys = wide_angle_sys

    temp_file = tmp_path / "temp_settings.json"
    with opsys.analyses.open_wavefront_map() as an:
        assert an.is_open

        # Change a bunch of settings and store in dict format...
        initial_settings_dict = an.settings(
            field=3,
            wave=1,
            sampling="256x256",
            polarization="ey",
            ref_to_primary=True,
            remove_tilt=True,
        ).asdict()

        # ... then export these settings to a JSON file.
        an.export_settings(temp_file)

        assert temp_file.is_file()

        # Now change the settings again...
        an.settings(
            field=1,
            wave="primary",
            sampling="512x512",
            polarization="ex",
            ref_to_primary=False,
            remove_tilt=False,
        )

        # ... but import the JSON file so that they should get changed
        # back to the prior setting values.
        an.import_settings(temp_file)
        final_settings_dict = an.settings_view.asdict()

        assert_equal_task_settings(initial_settings_dict, final_settings_dict)

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_wavefront_map_default_settings(wide_angle_sys, caplog):
    opsys = wide_angle_sys

    out = opsys.analyses.run_wavefront_map()

    assert out.units_x.dimensionless
    assert out.units_y.dimensionless
    assert out.units_z.dimensionless

    X, Y = out.mesh
    assert out.z_masked.mask[X**2 + Y**2 > 1.0 + max(out.dx, out.dy)].all()

    Z = out.z
    assert Z.shape == out.shape

    assert_max_log_level(caplog.records, logging.INFO)
