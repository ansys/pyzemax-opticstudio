"""Test Surface Phase analysis."""

import logging

import pytest

from ...utils import assert_max_log_level, evaluate_lazy_settings


def test_verify_surface_phase_default_settings(seq_sys_for_phase_analyses, caplog):
    opsys, *_ = seq_sys_for_phase_analyses

    with opsys.analyses.open_surface_phase() as an:
        assert an.is_open

        assert an.surf.id_number == 1
        assert an.sampling == "65x65"
        assert not an.remove_piston
        assert not an.remove_tilt_x
        assert not an.remove_tilt_y
        assert not an.remove_power

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_surface_phase_cross_default_settings(seq_sys_for_phase_analyses, caplog):
    opsys, *_ = seq_sys_for_phase_analyses

    with opsys.analyses.open_surface_phase_cross() as an:
        assert an.is_open

        assert an.surf.id_number == 1
        assert an.sampling == "65"
        assert an.angle.m == 0.0
        assert not an.remove_piston
        assert not an.remove_tilt_x
        assert not an.remove_tilt_y
        assert not an.remove_power

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_surface_phase_slope_default_settings(seq_sys_for_phase_analyses, caplog):
    opsys, *_ = seq_sys_for_phase_analyses

    with opsys.analyses.open_surface_phase_slope() as an:
        assert an.is_open

        assert an.surf.id_number == 1
        assert an.sampling == "65x65"
        assert an.data == "tangential"
        assert not an.remove_piston
        assert not an.remove_tilt_x
        assert not an.remove_tilt_y
        assert not an.remove_power

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_surface_phase_slope_cross_default_settings(seq_sys_for_phase_analyses, caplog):
    opsys, *_ = seq_sys_for_phase_analyses

    with opsys.analyses.open_surface_phase_slope_cross() as an:
        assert an.is_open

        assert an.surf.id_number == 1
        assert an.sampling == "65"
        assert an.angle.m == 0.0
        assert not an.remove_piston
        assert not an.remove_tilt_x
        assert not an.remove_tilt_y
        assert not an.remove_power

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
    opsys, surf = seq_sys_for_phase_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)
    if settings.get("surf") and settings.get("surf") != surf:
        settings["surf"] = surf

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


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"remove_power": True, "remove_tilt_y": True},
        {"surf": 3, "remove_piston": True},
        {"surf": 3, "remove_tilt_x": True, "remove_tilt_y": True},
        {"surf": 3, "sampling": "129", "remove_tilt_x": True, "remove_tilt_y": True},
        {"surf": 3, "sampling": "129", "remove_piston": True, "remove_power": True},
        {"surf": 3, "sampling": "257", "angle": 30, "remove_piston": True, "remove_power": True},
    ),
)
def test_exec_surface_phase_cross(seq_sys_for_phase_analyses, settings, caplog):
    opsys, surf = seq_sys_for_phase_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)
    if settings.get("surf") and settings.get("surf") != surf:
        settings["surf"] = surf

    out = opsys.analyses.run_surface_phase_cross(**settings)

    assert not out.units_x.dimensionless
    assert out.units_y.dimensionless
    assert out.metadata.surf_info.number == settings.get("surf", opsys.image_surface.id_number)
    assert out.metadata.angle.m == settings.get("angle", 0.0)
    assert out.metadata.remove_piston == settings.get("remove_piston", False)
    assert out.metadata.remove_tilt_x == settings.get("remove_tilt_x", False)
    assert out.metadata.remove_tilt_y == settings.get("remove_tilt_y", False)
    assert out.metadata.remove_power == settings.get("remove_power", False)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"remove_power": True, "remove_tilt_y": True},
        {"surf": 3, "remove_piston": True},
        {"surf": 3, "remove_tilt_x": True, "remove_tilt_y": True},
        {"surf": 3, "sampling": "129x129", "remove_tilt_x": True, "remove_tilt_y": True},
        {"surf": 3, "sampling": "257x257", "remove_piston": True, "remove_power": True},
        {
            "surf": 3,
            "sampling": "129x129",
            "remove_piston": True,
            "remove_power": True,
            "data": "x",
        },
    ),
)
def test_exec_surface_phase_slope(seq_sys_for_phase_analyses, settings, caplog):
    opsys, surf = seq_sys_for_phase_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)
    if settings.get("surf") and settings.get("surf") != surf:
        settings["surf"] = surf

    out = opsys.analyses.run_surface_phase_slope(**settings)

    assert not out.units_x.dimensionless
    assert not out.units_y.dimensionless
    assert not out.units_z.dimensionless
    assert out.metadata.surf_info.number == settings.get("surf", opsys.image_surface.id_number)
    assert out.metadata.remove_piston == settings.get("remove_piston", False)
    assert out.metadata.remove_tilt_x == settings.get("remove_tilt_x", False)
    assert out.metadata.remove_tilt_y == settings.get("remove_tilt_y", False)
    assert out.metadata.remove_power == settings.get("remove_power", False)
    assert out.metadata.data == settings.get("data", "tangential")

    assert out.z.shape == out.shape

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"remove_power": True, "remove_tilt_y": True},
        {"surf": 3, "remove_piston": True},
        {"surf": 3, "remove_tilt_x": True, "remove_tilt_y": True},
        {"surf": 3, "sampling": "129", "remove_tilt_x": True, "remove_tilt_y": True},
        {"surf": 3, "sampling": "129", "remove_piston": True, "remove_power": True},
        {"surf": 3, "sampling": "257", "angle": 30, "remove_piston": True, "remove_power": True},
        {
            "surf": 3,
            "sampling": "257",
            "angle": 30,
            "remove_piston": True,
            "remove_power": True,
            "data": "y",
        },
    ),
)
def test_exec_surface_phase_slope_cross(seq_sys_for_phase_analyses, settings, caplog):
    opsys, surf = seq_sys_for_phase_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)
    if settings.get("surf") and settings.get("surf") != surf:
        settings["surf"] = surf

    out = opsys.analyses.run_surface_phase_slope_cross(**settings)

    assert not out.units_x.dimensionless
    assert not out.units_y.dimensionless
    assert out.metadata.surf_info.number == settings.get("surf", opsys.image_surface.id_number)
    assert out.metadata.angle.m == settings.get("angle", 0.0)
    assert out.metadata.remove_piston == settings.get("remove_piston", False)
    assert out.metadata.remove_tilt_x == settings.get("remove_tilt_x", False)
    assert out.metadata.remove_tilt_y == settings.get("remove_tilt_y", False)
    assert out.metadata.remove_power == settings.get("remove_power", False)
    assert out.metadata.data == settings.get("data", "tangential")

    assert_max_log_level(caplog.records, logging.INFO)
