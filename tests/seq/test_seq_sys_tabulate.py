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

"""Test tabulation of surface data in sequential systems."""

import logging

import numpy as np
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.opsys.base import _normalize_cmap_value

from ..utils import assert_max_log_level


@pytest.fixture(scope="module")
def double_gauss_sys(zos_conn):
    zos_conn.load_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")
    opsys_: zmx.typing.SeqSystem = zos_conn.primary_system
    yield opsys_


@pytest.mark.parametrize(
    ("value", "min_value", "max_value", "cutoffs", "expected"),
    (
        (0.0, 0.0, 4.0, (), 0.0),
        (2.0, 0.0, 4.0, (), 0.5),
        (-4.0, -4.0, 4.0, (0.0,), 0.0),
        (-2.0, -4.0, 4.0, (0.0,), 0.25),
        (0.0, -4.0, 4.0, (0.0,), 0.5),
        (2.0, -4.0, 4.0, (0.0,), 0.75),
        (2.0, 1.0, 4.0, (0.0,), 0.75),
        (-2.0, -4.0, -1.0, (0.0,), 0.25),
        (0.0, 0.0, 0.0, (0.0,), 0.5),
    ),
)
def test_normalize_cmap_value(value, min_value, max_value, cutoffs, expected):
    assert _normalize_cmap_value(value, min_value, max_value, cutoffs) == pytest.approx(expected)


def test_normalize_cmap_value_degenerate_without_cutoffs():
    assert _normalize_cmap_value(0.0, 0.0, 0.0) is None


@pytest.mark.parametrize(
    "mode_settings",
    (
        ("cross-section", {}),
        ("cross-section", {"ray_line_thickness": "thin", "color_rays_by": "wavelength", "invert": True}),
        ("cross-section", {"surf_line_thickness": "thick", "fletch_rays": True, "invert": False}),
        ("cross-section", {"field": 1, "wave": 2, "resolution": (800, 600)}),
        ("3d layout", {}),
        ("3d layout", {"ray_line_thickness": "thin", "ray_pattern": "ring", "invert": True}),
        ("3d layout", {"surf_line_thickness": "thick", "fletch_rays": True, "invert": False}),
        ("3d layout", {"ray_pattern": "grid", "color_rays_by": "wavelength", "hide_faces": True, "hide_xbars": True}),
        ("3d layout", {"field": 1, "wave": 1, "resolution": (1024, 576), "camera_azim": 45, "camera_elev": 30}),
        ("shaded model", {}),
        ("shaded model", {"ray_line_thickness": "thinnest", "ray_pattern": "solid-ring", "invert": True}),
        ("shaded model", {"surf_line_thickness": "thick", "fletch_rays": True, "invert": False, "field": 1}),
        ("shaded model", {"resolution": (1600, 900), "camera_azim": -45, "camera_elev": 30, "camera_roll": 15}),
    ),
)
def test_static_draw_system(double_gauss_sys, mode_settings, tmp_path, caplog):
    import matplotlib.pyplot as plt

    opsys = double_gauss_sys
    out_file = tmp_path / "double_gauss_static_draw.png"

    mode, settings = mode_settings

    backend = plt.get_backend()
    fig = None
    if "tk" in backend.lower():
        import tkinter

        try:
            fig, _ = opsys.static_draw(mode=mode, show=False, save_path=out_file, **settings)
            assert out_file.is_file()
        except tkinter.TclError:
            pass
    else:
        fig, _ = opsys.static_draw(mode=mode, show=False, save_path=out_file, **settings)
        assert out_file.is_file()

    assert_max_log_level(caplog.records, logging.INFO)

    if fig is not None:
        plt.close(fig)
    if out_file.is_file():
        out_file.unlink()


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"color": None, "color_by": "surface", "cmap": "cividis", "surface_opacity": 0.5, "show_edges": True},
        {
            "color": "blue",
            "surface_opacity": {-1: 0.5, 3: 0.8, 5: 0.3},
            "rays": zmx.SeqDrawHexapolarRayTraceOptions(num_rings=4, wave="all"),
            "ray_opacity": 0.7,
            "ray_color_by": "wavelength",
            "ray_cmap": "viridis",
            "mark_ray_intercepts": True,
        },
        {
            "rays": zmx.SeqDrawXYFanRayTraceOptions(num_rays_per_axis=21),
            "ray_color_by": "field",
            "ray_render_lines_as_tubes": False,
        },
        {"lighting": False, "smooth_shading": False, "show_edges": True, "rays": zmx.SeqDrawRandomRayTraceOptions()},
        {
            "rays": zmx.SeqDrawListRayTraceOptions(pupilxy=np.array([[0.0, 0.3, 0.8], [0.0, -0.3, 0.8]])),
            "mark_ray_intercepts": "only",
        },
    ),
)
def test_draw_system(double_gauss_sys, settings, tmp_path, caplog):
    opsys = double_gauss_sys
    out_file = tmp_path / "double_gauss_draw.png"

    plotter = opsys.draw(show=False, off_screen=True, **settings)
    plotter.show(screenshot=out_file)
    assert out_file.is_file()

    assert_max_log_level(caplog.records, logging.INFO)

    if out_file.is_file():
        out_file.unlink()


@pytest.mark.parametrize(
    "front_surface_type_info",
    (
        (zmx.SurfaceType.Standard, {}),
        (
            zmx.SurfaceType.Biconic,
            {
                "radius_x": 54.0,
                "curv_y": 0.0176,
                "conic_x": -0.1,
                "conic_y": 0.2,
            },
        ),
        (
            zmx.SurfaceType.EvenAspheric,
            {
                "a2": 1e-7,
                "a3": -3e-9,
                "a4": 5e-10,
            },
        ),
        (
            zmx.SurfaceType.ExtendedAsphere,
            {
                "norm_radius": 119.0,
                "coeffs": {4: -6e-6, 10: 2e-8, 18: -1e-11},
            },
        ),
        (
            zmx.SurfaceType.OddAsphere,
            {
                "a1": 2e-6,
                "a3": -7e-9,
                "a5": 5e-10,
            },
        ),
        (
            zmx.SurfaceType.ExtendedOddAsphere,
            {
                "norm_radius": 117.0,
                "coeffs": {3: 9e-7, 11: -3e-9, 23: 2e-12},
            },
        ),
        (
            zmx.SurfaceType.Fresnel,
            {
                "a2": 1e-7,
                "a3": -3e-9,
                "a4": 5e-10,
            },
        ),
        (
            zmx.SurfaceType.QTypeAsphere,
            {
                "norm_radius": 101.0,
                "qtype": "Qcon",
                "coeffs": {6: -6e-6, 8: 2e-8, 14: -1e-11},
            },
        ),
        (
            zmx.SurfaceType.Polynomial,
            {
                "cx1": 1e-8,
                "cx3": -3e-10,
                "cy2": 5e-9,
                "cy4": -2e-10,
            },
        ),
        (
            zmx.SurfaceType.ExtendedPolynomial,
            {
                "norm_radius": 101.0,
                "coeffs": {(1, 0): 1e-8, (3, 0): -3e-10, (1, 2): 5e-9, (4, 3): -2e-12},
            },
        ),
        (
            zmx.SurfaceType.DiffractionGrating,
            {
                "spacing": "10 um",
                "diffraction_order": 2,
            },
        ),
        (
            zmx.SurfaceType.Tilted,
            {
                "x_tangent": 0.1,
                "y_tangent": -0.2,
            },
        ),
        (
            zmx.SurfaceType.Paraxial,
            {
                "focal_length": "50 mm",
            },
        ),
        (
            zmx.SurfaceType.ParaxialXY,
            {
                "power_x": "20 1/m",
                "power_y": "30 1/m",
            },
        ),
    ),
)
@pytest.mark.parametrize("strip_zero_columns", (True, False))
def test_tabulate_surfaces(double_gauss_sys, front_surface_type_info, strip_zero_columns, caplog):
    opsys = double_gauss_sys

    surf_type, data = front_surface_type_info
    with opsys.front_surface.temp_change_type(surf_type) as surf:
        surf.setdata(**data)

        tables = opsys.tabulate(strip_zero_columns=strip_zero_columns)
        base_table = tables.get("*")
        assert base_table is not None
        assert base_table.row_count == opsys.num_surfaces
        if surf_type == zmx.SurfaceType.Standard:
            assert len(tables) == 1  # only Standard surfaces in this system
        else:
            assert len(tables) == 2

            extra_table = tables.get(surf_type)
            assert extra_table is not None
            assert extra_table.row_count == 1

    assert opsys.front_surface.surf_type == zmx.SurfaceType.Standard
    assert len(opsys.tabulate(strip_zero_columns=strip_zero_columns)) == 1

    assert_max_log_level(caplog.records, logging.INFO)


def test_tabulate_extended_cubic_spline_sags_split_into_columns(double_gauss_sys):
    opsys = double_gauss_sys

    with opsys.front_surface.temp_change_type(zmx.SurfaceType.ExtendedCubicSpline) as surf:
        surf.setdata(step_size="0.5 mm", sags=[1e-3, 2e-3, 0.0, -4e-3])

        tables = opsys.tabulate(strip_zero_columns=False)
        detail_table = tables.get(zmx.SurfaceType.ExtendedCubicSpline)

        assert detail_table is not None
        headers = [column.header for column in detail_table.columns]
        assert headers == [
            "#",
            "Name",
            "Number of Steps",
            r"Step Size \[mm]",
            r"Sag 1 \[mm]",
            r"Sag 2 \[mm]",
            r"Sag 3 \[mm]",
            r"Sag 4 \[mm]",
        ]
