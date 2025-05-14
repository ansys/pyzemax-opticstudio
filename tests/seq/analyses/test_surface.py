"""Test Surface Phase analysis."""

import logging

import pytest

from ...utils import assert_max_log_level, evaluate_lazy_settings


def test_verify_surface_phase_default_settings(seq_sys_for_phase_analyses, caplog):
    opsys = seq_sys_for_phase_analyses

    with opsys.analyses.open_surface_phase() as an:
        assert an.is_open

        assert an.surf.id_number == 1
        assert an.sampling == "65x65"
        assert an.remove_piston == False
        assert an.remove_tilt_x == False
        assert an.remove_tilt_y == False
        assert an.remove_power == False

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"remove_power": True, "remove_tilt_y": True},
        {"surf": 3, "remove_piston": True},
        {"surf": 3, "remove_tilt_x": True, "remove_tilt_y": True},
        {"surf": 3, "sampling": "129x129", "remove_tilt_x": True, "remove_tilt_y": True},
        {"surf": 3, "sampling": "129x129", "remove_piston": True, "remove_power": True},
    ),
)
def test_exec_surface_phase(seq_sys_for_phase_analyses, settings, caplog):
    opsys = seq_sys_for_phase_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_surface_phase(**settings)

    assert not out.units_x.dimensionless
    assert not out.units_y.dimensionless
    assert out.units_z.dimensionless
    assert out.metadata.surf_info.number == settings.get("surf", opsys.image_surface.id_number)
    assert out.metadata.remove_piston == settings.get("remove_piston", False)
    assert out.metadata.remove_tilt_x == settings.get("remove_tilt_x", False)
    assert out.metadata.remove_tilt_y == settings.get("remove_tilt_y", False)
    assert out.metadata.remove_power == settings.get("remove_power", False)

    assert out.z.shape == out.shape

    assert_max_log_level(caplog.records, logging.INFO)
