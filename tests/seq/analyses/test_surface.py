# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Test Surface Phase analysis."""

import logging

import pytest

from ...utils import assert_max_log_level, evaluate_lazy_settings


def test_verify_surface_sag_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_surface_sag() as an:
        assert an.is_open

        assert an.surf.id_number == 1
        assert an.sampling == "65x65"
        assert an.remove_option == "none"
        assert an.criterion == "minimum_volume"
        assert not an.consider_off_axis_aperture
        assert not an.reversed

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_surface_sag_cross_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_surface_sag_cross() as an:
        assert an.is_open

        assert an.surf.id_number == 1
        assert an.sampling == "65"
        assert an.angle.m == 0.0
        assert an.remove_option == "none"
        assert an.criterion == "minimum_volume"
        assert not an.consider_off_axis_aperture
        assert not an.reversed

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_surface_slope_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_surface_slope() as an:
        assert an.is_open

        assert an.surf.id_number == 1
        assert an.sampling == "65x65"
        assert an.data == "tangential"
        assert an.remove_option == "none"
        assert an.criterion == "minimum_volume"
        assert not an.consider_off_axis_aperture
        assert not an.reversed

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_surface_slope_cross_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_surface_slope_cross() as an:
        assert an.is_open

        assert an.surf.id_number == 1
        assert an.sampling == "65"
        assert an.data == "tangential"
        assert an.angle.m == 0.0
        assert an.remove_option == "none"
        assert an.criterion == "minimum_volume"
        assert not an.consider_off_axis_aperture
        assert not an.reversed

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_surface_curvature_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_surface_curvature() as an:
        assert an.is_open

        assert an.surf.id_number == 1
        assert an.sampling == "65x65"
        assert an.data == "tangential"
        assert an.remove_option == "none"
        assert an.criterion == "minimum_volume"
        assert not an.consider_off_axis_aperture
        assert not an.reversed

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


def test_verify_surface_curvature_cross_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_surface_curvature_cross() as an:
        assert an.is_open

        assert an.surf.id_number == 1
        assert an.sampling == "65"
        assert an.data == "tangential"
        assert an.angle.m == 0.0
        assert an.remove_option == "none"
        assert an.criterion == "minimum_volume"
        assert not an.consider_off_axis_aperture
        assert not an.reversed

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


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
        {"remove_option": "bfs", "criterion": "minimum_rms"},
        {"surf": 3, "consider_off_axis_aperture": True},
        {"surf": 4, "remove_option": "base_sag", "reversed": True},
        {"surf": 4, "sampling": "129x129", "remove_option": "bfs", "criterion": "minimum_volume"},
        {
            "surf": 3,
            "sampling": "257x257",
            "remove_option": "bfs",
            "criterion": "minimum_volume",
            "reversed": True,
        },
        {"surf": 3, "sampling": "129x129", "remove_option": "composite_sag"},
        {"surf": 3, "sampling": "129x129", "remove_option": "bfs", "criterion": "minimum_rms"},
    ),
)
def test_exec_surface_sag(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_surface_sag(**settings)

    assert not out.units_x.dimensionless
    assert not out.units_y.dimensionless
    assert not out.units_z.dimensionless
    assert out.metadata.surf_info.number == settings.get("surf", opsys.image_surface.number)
    assert out.metadata.criterion == settings.get("criterion", "minimum_volume")
    assert out.metadata.remove_option == settings.get("remove_option", "none")
    assert out.metadata.consider_off_axis_aperture == settings.get("consider_off_axis_aperture", False)
    assert out.metadata.reversed == settings.get("reversed", False)

    assert out.z.shape == out.shape

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"remove_option": "bfs", "criterion": "minimum_rms"},
        {"surf": 3, "consider_off_axis_aperture": True},
        {"surf": 4, "remove_option": "base_sag", "reversed": True},
        {"surf": 4, "sampling": "129", "remove_option": "bfs", "criterion": "minimum_volume"},
        {
            "surf": 3,
            "sampling": "257",
            "remove_option": "bfs",
            "criterion": "minimum_volume",
            "reversed": True,
        },
        {"surf": 3, "sampling": "129", "remove_option": "composite_sag"},
        {"surf": 3, "sampling": "129", "remove_option": "bfs", "criterion": "minimum_rms"},
        {
            "surf": 3,
            "sampling": "129",
            "remove_option": "bfs",
            "criterion": "minimum_rms",
            "angle": 15.5,
        },
    ),
)
def test_exec_surface_sag_cross(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_surface_sag_cross(**settings)

    assert not out.units_x.dimensionless
    assert not out.units_y.dimensionless
    assert out.metadata.surf_info.number == settings.get("surf", opsys.image_surface.number)
    assert out.metadata.criterion == settings.get("criterion", "minimum_volume")
    assert out.metadata.remove_option == settings.get("remove_option", "none")
    assert out.metadata.consider_off_axis_aperture == settings.get("consider_off_axis_aperture", False)
    assert out.metadata.reversed == settings.get("reversed", False)
    assert out.metadata.angle.m == settings.get("angle", 0.0)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"remove_option": "bfs", "criterion": "minimum_rms"},
        {"surf": 3, "consider_off_axis_aperture": True},
        {"surf": 4, "remove_option": "base_sag", "reversed": True},
        {"surf": 4, "sampling": "129x129", "remove_option": "bfs", "criterion": "minimum_volume"},
        {
            "surf": 4,
            "sampling": "257x257",
            "remove_option": "bfs",
            "criterion": "minimum_volume",
            "reversed": True,
        },
        {"surf": 4, "sampling": "129x129", "remove_option": "composite_sag"},
        {"surf": 4, "sampling": "129x129", "remove_option": "bfs", "criterion": "minimum_rms"},
        {
            "surf": 4,
            "sampling": "129x129",
            "remove_option": "bfs",
            "criterion": "minimum_rms",
            "data": "modulus",
        },
        {"surf": 4, "remove_option": "bfs", "criterion": "minimum_rms_with_offset", "data": "y"},
    ),
)
def test_exec_surface_slope(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_surface_slope(**settings)

    assert not out.units_x.dimensionless
    assert not out.units_y.dimensionless
    assert out.units_z.dimensionless
    assert out.metadata.surf_info.number == settings.get("surf", opsys.image_surface.number)
    assert out.metadata.criterion == settings.get("criterion", "minimum_volume")
    assert out.metadata.remove_option == settings.get("remove_option", "none")
    assert out.metadata.data == settings.get("data", "tangential")
    assert out.metadata.consider_off_axis_aperture == settings.get("consider_off_axis_aperture", False)
    assert out.metadata.reversed == settings.get("reversed", False)

    assert out.z.shape == out.shape

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"remove_option": "bfs", "criterion": "minimum_rms"},
        {"surf": 3, "consider_off_axis_aperture": True},
        {"surf": 4, "remove_option": "base_sag", "reversed": True},
        {"surf": 4, "sampling": "129", "remove_option": "bfs", "criterion": "minimum_volume"},
        {
            "surf": 4,
            "sampling": "257",
            "remove_option": "bfs",
            "criterion": "minimum_volume",
            "reversed": True,
        },
        {"surf": 4, "sampling": "129", "remove_option": "composite_sag"},
        {"surf": 4, "sampling": "129", "remove_option": "bfs", "criterion": "minimum_rms"},
        {
            "surf": 4,
            "sampling": "129",
            "remove_option": "bfs",
            "criterion": "minimum_rms",
            "data": "modulus",
        },
        {"surf": 4, "remove_option": "bfs", "criterion": "minimum_rms_with_offset", "data": "y"},
        {
            "surf": 4,
            "remove_option": "bfs",
            "criterion": "minimum_rms_with_offset",
            "data": "y",
            "angle": 15.5,
        },
    ),
)
def test_exec_surface_slope_cross(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_surface_slope_cross(**settings)

    assert not out.units_x.dimensionless
    assert out.units_y.dimensionless
    assert out.metadata.surf_info.number == settings.get("surf", opsys.image_surface.number)
    assert out.metadata.criterion == settings.get("criterion", "minimum_volume")
    assert out.metadata.remove_option == settings.get("remove_option", "none")
    assert out.metadata.data == settings.get("data", "tangential")
    assert out.metadata.consider_off_axis_aperture == settings.get("consider_off_axis_aperture", False)
    assert out.metadata.reversed == settings.get("reversed", False)
    assert out.metadata.angle.m == settings.get("angle", 0.0)

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"remove_option": "bfs", "criterion": "minimum_rms"},
        {"surf": 3, "consider_off_axis_aperture": True},
        {"surf": 4, "remove_option": "base_sag", "reversed": True},
        {"surf": 4, "sampling": "129x129", "remove_option": "bfs", "criterion": "minimum_volume"},
        {
            "surf": 4,
            "sampling": "257x257",
            "remove_option": "bfs",
            "criterion": "minimum_volume",
            "reversed": True,
        },
        {"surf": 4, "sampling": "129x129", "remove_option": "composite_sag"},
        {"surf": 4, "sampling": "129x129", "remove_option": "bfs", "criterion": "minimum_rms"},
        {
            "surf": 4,
            "sampling": "129x129",
            "remove_option": "bfs",
            "criterion": "minimum_rms",
            "data": "modulus",
        },
        {"surf": 4, "remove_option": "bfs", "criterion": "minimum_rms_with_offset", "data": "y"},
    ),
)
def test_exec_surface_curvature(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_surface_curvature(**settings)

    assert not out.units_x.dimensionless
    assert not out.units_y.dimensionless
    assert not out.units_z.dimensionless
    assert out.metadata.surf_info.number == settings.get("surf", opsys.image_surface.number)
    assert out.metadata.criterion == settings.get("criterion", "minimum_volume")
    assert out.metadata.remove_option == settings.get("remove_option", "none")
    assert out.metadata.data == settings.get("data", "tangential")
    assert out.metadata.consider_off_axis_aperture == settings.get("consider_off_axis_aperture", False)
    assert out.metadata.reversed == settings.get("reversed", False)

    assert out.z.shape == out.shape

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"remove_option": "bfs", "criterion": "minimum_rms"},
        {"surf": 3, "consider_off_axis_aperture": True},
        {"surf": 4, "remove_option": "base_sag", "reversed": True},
        {"surf": 4, "sampling": "129", "remove_option": "bfs", "criterion": "minimum_volume"},
        {
            "surf": 4,
            "sampling": "257",
            "remove_option": "bfs",
            "criterion": "minimum_volume",
            "reversed": True,
        },
        {"surf": 4, "sampling": "129", "remove_option": "composite_sag"},
        {"surf": 4, "sampling": "129", "remove_option": "bfs", "criterion": "minimum_rms"},
        {
            "surf": 4,
            "sampling": "129",
            "remove_option": "bfs",
            "criterion": "minimum_rms",
            "data": "modulus",
        },
        {"surf": 4, "remove_option": "bfs", "criterion": "minimum_rms_with_offset", "data": "y"},
        {
            "surf": 4,
            "remove_option": "bfs",
            "criterion": "minimum_rms_with_offset",
            "data": "y",
            "angle": 15.5,
        },
    ),
)
def test_exec_surface_curvature_cross(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_surface_curvature_cross(**settings)

    assert not out.units_x.dimensionless
    assert not out.units_y.dimensionless
    assert out.metadata.surf_info.number == settings.get("surf", opsys.image_surface.number)
    assert out.metadata.criterion == settings.get("criterion", "minimum_volume")
    assert out.metadata.remove_option == settings.get("remove_option", "none")
    assert out.metadata.data == settings.get("data", "tangential")
    assert out.metadata.consider_off_axis_aperture == settings.get("consider_off_axis_aperture", False)
    assert out.metadata.reversed == settings.get("reversed", False)
    assert out.metadata.angle.m == settings.get("angle", 0.0)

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
