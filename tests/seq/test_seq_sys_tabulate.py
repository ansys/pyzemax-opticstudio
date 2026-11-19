# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Test tabulation of surface data in sequential systems."""

import logging
from unittest.mock import Mock

import numpy as np
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.opsys.base import _normalize_cmap_value
from ansys.zemax.opticstudio.results.outputs.tools.shaded_model_visualization_export import (
    ShadedModelVisualizationExportOutput,
)
from ansys.zemax.opticstudio.results.outputs.tools.tracing import StructuredMultiRayCollection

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


@pytest.fixture(scope="module")
def single_ray_output(double_gauss_sys):
    return double_gauss_sys.analyses.run_single_ray_trace(px=0.2, py=0.3)


@pytest.fixture(scope="module")
def structured_ray_data(double_gauss_sys):
    return double_gauss_sys.tools.run_full_sequential_ray_path(pupil=True, px=0.2, py=0.3).ray_data


@pytest.mark.parametrize("as_sequence", (False, True))
def test_draw_system_normalizes_single_ray_outputs(double_gauss_sys, single_ray_output, as_sequence, monkeypatch):
    pvplot = Mock()
    monkeypatch.setattr(ShadedModelVisualizationExportOutput, "pvplot", pvplot)
    rays = (single_ray_output, single_ray_output) if as_sequence else single_ray_output

    double_gauss_sys.draw(rays=rays, show=False)

    assert pvplot.call_args is not None
    normalized = pvplot.call_args.kwargs["rays"]
    assert len(normalized) == (4 if as_sequence else 2)
    assert all(isinstance(ray, StructuredMultiRayCollection) and ray.num_rays == 1 for ray in normalized)


@pytest.mark.parametrize("ray_form", ("collection", "segments", "sequence", "empty", "none"))
def test_draw_system_preserves_structured_rays(double_gauss_sys, structured_ray_data, ray_form, monkeypatch):
    pvplot = Mock()
    monkeypatch.setattr(ShadedModelVisualizationExportOutput, "pvplot", pvplot)
    rays = {
        "collection": structured_ray_data,
        "segments": structured_ray_data[0],
        "sequence": (structured_ray_data, structured_ray_data[0]),
        "empty": (),
        "none": None,
    }[ray_form]

    double_gauss_sys.draw(rays=rays, show=False)

    assert pvplot.call_args is not None
    normalized = pvplot.call_args.kwargs["rays"]
    if ray_form in ("sequence", "empty"):
        assert len(normalized) == len(rays)
        assert all(actual is expected for actual, expected in zip(normalized, rays))
    else:
        assert normalized is rays


@pytest.mark.parametrize("invalid_item", ("unsupported", "structured"))
def test_draw_system_rejects_invalid_ray_sequences(
    double_gauss_sys, single_ray_output, structured_ray_data, invalid_item, monkeypatch
):
    pvplot = Mock()
    monkeypatch.setattr(ShadedModelVisualizationExportOutput, "pvplot", pvplot)
    item = object() if invalid_item == "unsupported" else structured_ray_data
    message = r"Expected rays\[1\]" if invalid_item == "unsupported" else "Cannot mix SingleRayTraceOutput"

    with pytest.raises(TypeError, match=message):
        double_gauss_sys.draw(rays=[single_ray_output, item], show=False)

    pvplot.assert_not_called()


@pytest.mark.parametrize("ray_trace_type", ("TangentAngle", "YmUmYcUc"))
def test_draw_system_rejects_unsupported_single_ray_outputs(double_gauss_sys, ray_trace_type):
    ray = double_gauss_sys.analyses.run_single_ray_trace(ray_trace_type=ray_trace_type)

    with pytest.raises(ValueError, match="Unsupported ray trace type"):
        double_gauss_sys.draw(rays=ray, show=False)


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
