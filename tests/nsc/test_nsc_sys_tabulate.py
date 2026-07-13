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

"""Test tabulation of object data in non-sequential systems."""

from collections import defaultdict
import logging

import pytest

import ansys.zemax.opticstudio as zmx

from ..utils import assert_max_log_level


@pytest.fixture(scope="module")
def double_gauss_sys(zos_conn):
    zos_conn.load_sample("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx")
    opsys_: zmx.typing.NscSystem = zos_conn.primary_system
    yield opsys_


@pytest.mark.parametrize(
    "mode_settings",
    (
        ("3d layout", {}),
        ("3d layout", {"ray_line_thickness": "thin", "invert": True}),
        ("3d layout", {"surf_line_thickness": "thick", "fletch_rays": True, "invert": False}),
        ("3d layout", {"color_rays_by": "source"}),
        ("3d layout", {"resolution": (1024, 576), "camera_azim": 45, "camera_elev": 30}),
        ("shaded model", {}),
        ("shaded model", {"ray_line_thickness": "thinnest", "opacity": "consider", "brightness": "70%"}),
        ("shaded model", {"surf_line_thickness": "thick", "fletch_rays": True, "invert": False}),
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
        {"color": None, "color_by": "object", "cmap": "cividis", "surface_opacity": 0.5, "show_edges": True},
        {"color": "green", "ray_opacity": 0.7, "ray_color_by": "source", "ray_cmap": "viridis"},
        {
            "rays": zmx.NscDrawRayTraceOptions(num_rays_per_source=99),
            "ray_render_lines_as_tubes": False,
            "mark_ray_intercepts": True,
        },
        {
            "rays": zmx.NscDrawRayTraceOptions(use_polarization=True, enable_splitting=True),
            "ray_color_by": "source",
        },
        {
            "lighting": False,
            "smooth_shading": False,
            "show_edges": True,
            "rays": zmx.NscDrawRayTraceOptions(use_polarization=True, enable_splitting=True),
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


def test_tabulate_objects(double_gauss_sys, caplog):
    opsys = double_gauss_sys

    tables = opsys.tabulate()
    assert len(tables) > 1  # multiple object types in this system

    base_table = tables.get("*")
    assert base_table is not None
    assert base_table.row_count == opsys.num_objects

    sources_table = tables.get("sources")
    assert sources_table is not None
    assert sources_table.row_count == opsys.num_sources

    flat_rect_dets = tables.get("flat_rect_detectors")
    assert flat_rect_dets is not None
    assert flat_rect_dets.row_count == opsys.num_detectors

    obj_types: defaultdict[zmx.NscObjectType, int] = defaultdict(int)
    for obj in opsys:
        obj_data = obj.getdata()
        if not obj_data.only_class_fields():
            obj_types[obj.obj_type] = 0
        else:
            obj_types[obj.obj_type] += 1

    for obj_type, count in obj_types.items():
        table = tables.get(obj_type)
        if count == 0:
            # Objects that do not have any fields (beyond common ones shared by a base class)
            # should not have a table generated for them.
            assert table is None
        else:
            assert table is not None
            assert table.row_count == count

    assert_max_log_level(caplog.records, logging.INFO)
