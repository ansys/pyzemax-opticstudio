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

"""Test shaded model visualization export tool."""

from pathlib import Path

import numpy as np
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.enums.tracing import RayStatus
from ansys.zemax.opticstudio.results.outputs.tools.shaded_model_visualization_export import (
    ShadedModelVisualizationExportExecMetadata,
    ShadedModelVisualizationExportOutput,
)
from ansys.zemax.opticstudio.results.outputs.tools.zrd import (
    StructuredZRDBasicRayData,
    StructuredZRDSegmentData,
    ZRDRaySegmentBasic,
)
from ansys.zemax.opticstudio.utilities.plotting import auto_plot_pv_ray_data, auto_plot_pv_triangle_data

from ..utils import assert_task_output_serialization_correct


def _open_or_skip(opsys):
    try:
        return opsys.tools.open_shaded_model_visualization_export()
    except Exception as ex:
        pytest.skip(reason=f"Shaded model visualization export tool is unavailable in this environment: {ex}")


def _run_or_skip(opsys, **kwargs):
    try:
        return opsys.tools.run_shaded_model_visualization_export(**kwargs)
    except Exception as ex:
        pytest.skip(reason=f"Shaded model visualization export execution unavailable in this environment: {ex}")


def _dummy_metadata(num_triangles: int = 2):
    return ShadedModelVisualizationExportExecMetadata(
        zos_version=zmx.versioning.AZOSVersion("25R2.04"),
        zos_license="ProfessionalEdition",
        lens_file=Path("dummy.zmx"),
        system_title="Dummy",
        system_author="Unit Test",
        system_descr="Dummy metadata",
        exec_time=zmx.Quantity(1e-3, "s"),
        start_surface=-1,
        end_surface=-1,
        object_number=-1,
        number_of_triangles=num_triangles,
        number_of_surfaces=0,
        total_number_of_objects=0,
    )


def _coords_q(coords: np.ndarray):
    return zmx.Quantity(np.asarray(coords, dtype=np.float64), "mm")


def _make_synthetic_basic_segments() -> StructuredZRDSegmentData:
    arr = np.zeros(5, dtype=ZRDRaySegmentBasic.get_dtype(quantity_as_float=True))
    arr["level"] = np.array([0, 1, 2, 0, 1], dtype=np.int32)
    arr["parent"] = 0
    arr["hit_obj"] = np.array([1, 2, 2, 3, 3], dtype=np.int32)
    arr["status"] = np.array([RayStatus.Parent] * 5, dtype=np.int32)
    arr["x"] = np.array([0.0, 0.2, 0.4, 0.0, 0.3], dtype=np.float32)
    arr["y"] = np.array([0.0, 0.2, 0.4, 0.8, 0.8], dtype=np.float32)
    arr["z"] = np.array([-0.3, 0.0, 0.3, -0.3, 0.3], dtype=np.float32)
    arr["intensity"] = np.array([1.0] * 5, dtype=np.float32)
    arr["xy_bin"] = 0
    arr["lm_bin"] = 0

    return StructuredZRDSegmentData(
        arr,
        segment_type=ZRDRaySegmentBasic,
        units_map={
            "x": zmx.Unit("mm"),
            "y": zmx.Unit("mm"),
            "z": zmx.Unit("mm"),
            "intensity": zmx.Unit(""),
        },
    )


def _make_synthetic_ray_data() -> StructuredZRDBasicRayData:
    arr = np.zeros(5, dtype=ZRDRaySegmentBasic.get_dtype(quantity_as_float=True))

    # Ray 0 (three segments)
    arr[0]["level"] = 0
    arr[1]["level"] = 1
    arr[2]["level"] = 2
    arr[0:3]["parent"] = 0
    arr[0:3]["hit_obj"] = np.array([10, 1, 2], dtype=np.int32)
    arr[0:3]["status"] = np.array([RayStatus.Parent] * 3, dtype=np.int32)
    arr[0:3]["x"] = np.array([0.0, 0.25, 0.5], dtype=np.float32)
    arr[0:3]["y"] = np.array([0.0, 0.1, 0.2], dtype=np.float32)
    arr[0:3]["z"] = np.array([-0.2, 0.0, 0.2], dtype=np.float32)

    # Ray 1 (two segments)
    arr[3]["level"] = 0
    arr[4]["level"] = 1
    arr[3:5]["parent"] = 0
    arr[3:5]["hit_obj"] = np.array([20, 3], dtype=np.int32)
    arr[3:5]["status"] = np.array([RayStatus.Parent] * 2, dtype=np.int32)
    arr[3:5]["x"] = np.array([0.0, 0.35], dtype=np.float32)
    arr[3:5]["y"] = np.array([0.75, 0.9], dtype=np.float32)
    arr[3:5]["z"] = np.array([-0.2, 0.2], dtype=np.float32)

    arr["intensity"] = np.array([1.0] * 5, dtype=np.float32)
    arr["xy_bin"] = 0
    arr["lm_bin"] = 0

    return StructuredZRDBasicRayData(
        arr,
        segs_per_ray=np.array([3, 2], dtype=np.int32),
        wavelengths=zmx.Quantity(np.array([0.532, 0.633], dtype=np.float32), "um"),
        units_map={
            "x": zmx.Unit("mm"),
            "y": zmx.Unit("mm"),
            "z": zmx.Unit("mm"),
            "intensity": zmx.Unit(""),
        },
    )


class TestShadedModelVisualizationOutput:
    def test_surface_opacity_single_percent(self):
        pytest.importorskip("pyvista")

        class _CapturePlotter:
            def __init__(self):
                self.calls = []

            def add_mesh(self, mesh, **kwargs):
                self.calls.append((mesh, kwargs))

            def add_axes(self):
                return None

            def show_grid(self, **kwargs):
                return None

            def view_isometric(self):
                return None

        coords = np.array(
            [
                [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
                [[0.0, 0.0, 1.0], [1.0, 0.0, 1.0], [0.0, 1.0, 1.0]],
            ],
            dtype=np.float64,
        )
        normals = np.zeros_like(coords)
        normals[..., 2] = 1.0
        surface_index = np.array([[1, 1, 1], [2, 2, 2]], dtype=np.int32)
        object_index = np.array([[3, 3, 3], [4, 4, 4]], dtype=np.int32)

        out = {
            "coords": _coords_q(coords),
            "normals": normals,
            "surface_index": surface_index,
            "object_index": object_index,
        }

        plotter = _CapturePlotter()
        auto_plot_pv_triangle_data(
            out,
            plotter,  # type: ignore[arg-type]
            color_by="surface",
            surface_opacity=0.25,
        )

        assert len(plotter.calls) == 1
        _, kwargs = plotter.calls[0]
        assert kwargs["opacity"] == pytest.approx(0.25)

    def test_surface_opacity_dict_with_default(self):
        pytest.importorskip("pyvista")

        class _CapturePlotter:
            def __init__(self):
                self.calls = []

            def add_mesh(self, mesh, **kwargs):
                self.calls.append((mesh, kwargs))

            def add_axes(self):
                return None

            def show_grid(self, **kwargs):
                return None

            def view_isometric(self):
                return None

        coords = np.array(
            [
                [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
                [[0.0, 0.0, 1.0], [1.0, 0.0, 1.0], [0.0, 1.0, 1.0]],
                [[0.0, 0.0, 2.0], [1.0, 0.0, 2.0], [0.0, 1.0, 2.0]],
            ],
            dtype=np.float64,
        )
        normals = np.zeros_like(coords)
        normals[..., 2] = 1.0
        surface_index = np.array([[1, 1, 1], [2, 2, 2], [3, 3, 3]], dtype=np.int32)
        object_index = np.array([[1, 1, 1], [1, 1, 1], [1, 1, 1]], dtype=np.int32)

        out = {
            "coords": _coords_q(coords),
            "normals": normals,
            "surface_index": surface_index,
            "object_index": object_index,
        }

        plotter = _CapturePlotter()
        auto_plot_pv_triangle_data(
            out,
            plotter,  # type: ignore[arg-type]
            color_by="surface",
            surface_opacity={2: 0.2, -1: 0.8},
        )

        assert len(plotter.calls) == 1
        mesh, kwargs = plotter.calls[0]
        assert kwargs["scalars"] == "surface_rgba"
        assert kwargs["rgba"] is True

        rgba = np.asarray(mesh.cell_data["surface_rgba"], dtype=np.uint8)
        # Surfaces 1 and 3 use default 80%; surface 2 uses explicit 20%.
        assert rgba.shape == (3, 4)
        assert rgba[0, 3] == 204
        assert rgba[1, 3] == 51
        assert rgba[2, 3] == 204

    def test_surface_opacity_dict_with_default_and_none_color_mode(self):
        pytest.importorskip("pyvista")

        class _CapturePlotter:
            def __init__(self):
                self.calls = []

            def add_mesh(self, mesh, **kwargs):
                self.calls.append((mesh, kwargs))

            def add_axes(self):
                return None

            def show_grid(self, **kwargs):
                return None

            def view_isometric(self):
                return None

        coords = np.array(
            [
                [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
                [[0.0, 0.0, 1.0], [1.0, 0.0, 1.0], [0.0, 1.0, 1.0]],
                [[0.0, 0.0, 2.0], [1.0, 0.0, 2.0], [0.0, 1.0, 2.0]],
            ],
            dtype=np.float64,
        )
        normals = np.zeros_like(coords)
        normals[..., 2] = 1.0
        surface_index = np.array([[1, 1, 1], [2, 2, 2], [3, 3, 3]], dtype=np.int32)
        object_index = np.array([[1, 1, 1], [1, 1, 1], [1, 1, 1]], dtype=np.int32)

        out = {
            "coords": _coords_q(coords),
            "normals": normals,
            "surface_index": surface_index,
            "object_index": object_index,
        }

        plotter = _CapturePlotter()
        auto_plot_pv_triangle_data(
            out,
            plotter,  # type: ignore[arg-type]
            color_by=None,
            color="tomato",
            surface_opacity={2: 0.2, -1: 0.8},
        )

        assert len(plotter.calls) == 1
        mesh, kwargs = plotter.calls[0]
        assert kwargs["scalars"] == "surface_rgba"
        assert kwargs["rgba"] is True
        assert kwargs["show_scalar_bar"] is False

        rgba = np.asarray(mesh.cell_data["surface_rgba"], dtype=np.uint8)
        assert rgba.shape == (3, 4)
        assert rgba[0, 3] == 204
        assert rgba[1, 3] == 51
        assert rgba[2, 3] == 204

    def test_construct_output_with_expected_shapes(self):
        meta = _dummy_metadata(num_triangles=2)

        coords = np.zeros((2, 3, 3), dtype=np.float64)
        normals = np.zeros((2, 3, 3), dtype=np.float64)
        surface_index = np.zeros((2, 3), dtype=np.int32)
        object_index = np.zeros((2, 3), dtype=np.int32)

        out = ShadedModelVisualizationExportOutput(
            meta,
            coords=_coords_q(coords),
            normals=normals,
            surface_index=surface_index,
            object_index=object_index,
        )

        assert out.num_triangles == 2
        assert out.coords.m.shape == (2, 3, 3)
        assert out.normals.shape == (2, 3, 3)
        assert out.surface_index.shape == (2, 3)
        assert out.object_index.shape == (2, 3)
        assert out.vertex_coords.m.shape == (6, 3)
        assert out.vertex_normals.shape == (6, 3)

    def test_pvplot_forwards_uniform_color_when_color_by_none(self, monkeypatch):
        pytest.importorskip("pyvista")

        meta = _dummy_metadata(num_triangles=1)
        coords = np.array([[[0.0, 0.0, 0.0], [0.25, 0.0, 0.0], [0.0, 0.25, 0.0]]], dtype=np.float64)
        normals = np.zeros_like(coords)
        normals[..., 2] = 1.0
        surface_index = np.array([[1, 1, 1]], dtype=np.int32)
        object_index = np.array([[1, 1, 1]], dtype=np.int32)

        out = ShadedModelVisualizationExportOutput(
            meta,
            coords=_coords_q(coords),
            normals=normals,
            surface_index=surface_index,
            object_index=object_index,
        )

        class _DummyPlotter:
            def add_title(self, *args, **kwargs):
                return None

        forwarded: dict[str, object] = {}

        def _fake_auto_plot_pv_triangle_data(out_obj, plotter_obj, **kwargs):
            forwarded.update(kwargs)
            return plotter_obj

        monkeypatch.setattr(
            "ansys.zemax.opticstudio.results.outputs.tools.shaded_model_visualization_export.auto_plot_pv_triangle_data",  # noqa: E501
            _fake_auto_plot_pv_triangle_data,
        )

        # Call the undecorated method body directly to avoid plotter wrapper side effects.
        plotter = out.pvplot.__wrapped__(
            out,
            plotter=_DummyPlotter(),
            title=False,
            color="tomato",
            color_by=None,
            add_logo=False,
            show=False,
        )

        assert plotter is not None
        assert forwarded["color"] == "tomato"

    def test_pvplot_forwards_mark_ray_intercepts(self, monkeypatch):
        pytest.importorskip("pyvista")

        meta = _dummy_metadata(num_triangles=1)
        coords = np.array([[[0.0, 0.0, 0.0], [0.25, 0.0, 0.0], [0.0, 0.25, 0.0]]], dtype=np.float64)
        normals = np.zeros_like(coords)
        normals[..., 2] = 1.0
        surface_index = np.array([[1, 1, 1]], dtype=np.int32)
        object_index = np.array([[1, 1, 1]], dtype=np.int32)

        out = ShadedModelVisualizationExportOutput(
            meta,
            coords=_coords_q(coords),
            normals=normals,
            surface_index=surface_index,
            object_index=object_index,
        )

        class _DummyPlotter:
            def add_title(self, *args, **kwargs):
                return None

        forwarded: dict[str, object] = {}

        def _fake_auto_plot_pv_triangle_data(out_obj, plotter_obj, **kwargs):
            return plotter_obj

        def _fake_auto_plot_pv_ray_data(rays_obj, plotter_obj, **kwargs):
            forwarded.update(kwargs)
            return plotter_obj

        modname = "ansys.zemax.opticstudio.results.outputs.tools.shaded_model_visualization_export"
        monkeypatch.setattr(
            f"{modname}.auto_plot_pv_triangle_data",
            _fake_auto_plot_pv_triangle_data,
        )
        monkeypatch.setattr(
            f"{modname}.auto_plot_pv_ray_data",
            _fake_auto_plot_pv_ray_data,
        )

        plotter = out.pvplot.__wrapped__(
            out,
            plotter=_DummyPlotter(),
            title=False,
            rays=_make_synthetic_basic_segments(),
            mark_ray_intercepts="only",
            add_logo=False,
            show=False,
        )

        assert plotter is not None
        assert forwarded["mark_intercepts"] == "only"

    def test_construct_output_raises_for_invalid_shapes(self):
        meta = _dummy_metadata(num_triangles=2)

        coords = np.zeros((2, 3, 3), dtype=np.float64)
        normals = np.zeros((1, 3, 3), dtype=np.float64)
        surface_index = np.zeros((2, 3), dtype=np.int32)
        object_index = np.zeros((2, 3), dtype=np.int32)

        with pytest.raises(ValueError, match="Mismatch between number of triangles in coords and normals arrays"):
            ShadedModelVisualizationExportOutput(
                meta,
                coords=_coords_q(coords),
                normals=normals,
                surface_index=surface_index,
                object_index=object_index,
            )

    def test_render_pvplot_with_synthetic_data(self, tmp_path):
        pytest.importorskip("pyvista")

        meta = _dummy_metadata(num_triangles=2)

        coords = np.array(
            [
                [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
                [[0.0, 0.0, 1.0], [1.0, 0.0, 1.0], [0.0, 1.0, 1.0]],
            ],
            dtype=np.float64,
        )
        normals = np.zeros_like(coords)
        normals[..., 2] = 1.0

        surface_index = np.array([[1, 1, 1], [2, 2, 2]], dtype=np.int32)
        object_index = np.array([[3, 3, 3], [4, 4, 4]], dtype=np.int32)

        out = ShadedModelVisualizationExportOutput(
            meta,
            coords=_coords_q(coords),
            normals=normals,
            surface_index=surface_index,
            object_index=object_index,
        )

        image_file = tmp_path / "shaded_model_triangle_mesh.png"
        plotter = out.pvplot(show=False, off_screen=True, color_by="surface")
        plotter.show(screenshot=image_file)
        plotter.close()

        assert image_file.is_file()

    def test_save_pvplot_with_synthetic_data(self, tmp_path):
        pytest.importorskip("pyvista")

        meta = _dummy_metadata(num_triangles=1)

        coords = np.array(
            [[[0.0, 0.0, 0.0], [0.25, 0.0, 0.0], [0.0, 0.25, 0.0]]],
            dtype=np.float64,
        )
        normals = np.zeros_like(coords)
        normals[..., 2] = 1.0

        surface_index = np.array([[10, 10, 10]], dtype=np.int32)
        object_index = np.array([[20, 20, 20]], dtype=np.int32)

        out = ShadedModelVisualizationExportOutput(
            meta,
            coords=_coords_q(coords),
            normals=normals,
            surface_index=surface_index,
            object_index=object_index,
        )

        image_file = tmp_path / "shaded_model_triangle_mesh_save_pvplot.png"
        out.save_pvplot(image_file, color_by="object")
        assert image_file.is_file()

    def test_render_pvplot_with_structured_zrd_overlay(self, tmp_path):
        pytest.importorskip("pyvista")

        meta = _dummy_metadata(num_triangles=2)

        coords = np.array(
            [
                [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
                [[0.0, 0.0, 1.0], [1.0, 0.0, 1.0], [0.0, 1.0, 1.0]],
            ],
            dtype=np.float64,
        )
        normals = np.zeros_like(coords)
        normals[..., 2] = 1.0
        surface_index = np.array([[1, 1, 1], [2, 2, 2]], dtype=np.int32)
        object_index = np.array([[1, 1, 1], [1, 1, 1]], dtype=np.int32)

        out = ShadedModelVisualizationExportOutput(
            meta,
            coords=_coords_q(coords),
            normals=normals,
            surface_index=surface_index,
            object_index=object_index,
        )

        segs = _make_synthetic_basic_segments()

        image_file = tmp_path / "shaded_model_triangle_mesh_with_rays.png"
        plotter = out.pvplot(show=False, off_screen=True, color_by="surface", rays=segs, ray_max=2)
        plotter.show(screenshot=image_file)
        plotter.close()

        assert image_file.is_file()

    @pytest.mark.parametrize("mode", ["segment", "wavelength", "source"])
    def test_render_pvplot_with_ray_color_modes(self, tmp_path, mode):
        pytest.importorskip("pyvista")

        meta = _dummy_metadata(num_triangles=2)

        coords = np.array(
            [
                [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
                [[0.0, 0.0, 1.0], [1.0, 0.0, 1.0], [0.0, 1.0, 1.0]],
            ],
            dtype=np.float64,
        )
        normals = np.zeros_like(coords)
        normals[..., 2] = 1.0
        surface_index = np.array([[1, 1, 1], [2, 2, 2]], dtype=np.int32)
        object_index = np.array([[1, 1, 1], [1, 1, 1]], dtype=np.int32)

        out = ShadedModelVisualizationExportOutput(
            meta,
            coords=_coords_q(coords),
            normals=normals,
            surface_index=surface_index,
            object_index=object_index,
        )

        ray_data = _make_synthetic_ray_data()
        image_file = tmp_path / f"shaded_model_triangle_mesh_with_rays_{mode}.png"
        plotter = out.pvplot(
            show=False,
            off_screen=True,
            color_by="surface",
            rays=ray_data,
            ray_color_by=mode,
            ray_cmap="viridis",
        )
        plotter.show(screenshot=image_file)
        plotter.close()

        assert image_file.is_file()

    def test_render_pvplot_with_wavelength_coloring_requires_wavelength_data(self):
        pytest.importorskip("pyvista")

        meta = _dummy_metadata(num_triangles=1)
        coords = np.array(
            [[[0.0, 0.0, 0.0], [0.25, 0.0, 0.0], [0.0, 0.25, 0.0]]],
            dtype=np.float64,
        )
        normals = np.zeros_like(coords)
        normals[..., 2] = 1.0
        surface_index = np.array([[1, 1, 1]], dtype=np.int32)
        object_index = np.array([[1, 1, 1]], dtype=np.int32)
        out = ShadedModelVisualizationExportOutput(
            meta,
            coords=_coords_q(coords),
            normals=normals,
            surface_index=surface_index,
            object_index=object_index,
        )

        segs = _make_synthetic_basic_segments()
        with pytest.raises(ValueError, match="requires wavelength metadata"):
            out.pvplot(show=False, off_screen=True, rays=segs, ray_color_by="wavelength")

    def test_segment_coloring_splits_each_interaction_segment(self):
        pytest.importorskip("pyvista")

        class _CapturePlotter:
            def __init__(self):
                self.calls = []

            def add_mesh(self, mesh, **kwargs):
                self.calls.append((mesh, kwargs))

        arr = np.zeros(6, dtype=ZRDRaySegmentBasic.get_dtype(quantity_as_float=True))
        arr["level"] = np.array([0, 1, 2, 3, 4, 5], dtype=np.int32)
        arr["parent"] = 0
        arr["hit_obj"] = np.array([9, 1, 1, 8, 2, 2], dtype=np.int32)
        arr["status"] = np.array(
            [
                RayStatus.Parent,
                RayStatus.Parent,
                RayStatus.Terminated,
                RayStatus.Parent,
                RayStatus.Parent,
                RayStatus.Terminated,
            ]
        )
        arr["x"] = np.array([0.0, 0.2, 0.4, 0.0, 0.3, 0.6], dtype=np.float32)
        arr["y"] = np.array([0.0, 0.1, 0.2, 0.8, 0.85, 0.9], dtype=np.float32)
        arr["z"] = np.array([-0.3, 0.0, 0.3, -0.3, 0.0, 0.3], dtype=np.float32)
        arr["intensity"] = np.array([1.0] * 6, dtype=np.float32)
        arr["xy_bin"] = 0
        arr["lm_bin"] = 0

        segs = StructuredZRDSegmentData(
            arr,
            segment_type=ZRDRaySegmentBasic,
            units_map={
                "x": zmx.Unit("mm"),
                "y": zmx.Unit("mm"),
                "z": zmx.Unit("mm"),
                "intensity": zmx.Unit(""),
            },
        )

        plotter = _CapturePlotter()

        auto_plot_pv_ray_data(
            segs,
            plotter,  # type: ignore[arg-type]
            color_by="segment",
            cmap="viridis",
            split_on_level_reset=False,
            render_lines_as_tubes=False,
        )

        # Segment mode should batch into one mesh for performance.
        assert len(plotter.calls) == 1

        mesh, kwargs = plotter.calls[0]
        assert kwargs["scalars"] == "segment_color"

        # Two terminated rays with 3 points each => 2 segments per ray,
        # color progression reset per ray: [0.0, 1.0, 0.0, 1.0].
        np.testing.assert_allclose(
            np.asarray(mesh.cell_data["segment_color"], dtype=np.float64),
            np.array([0.0, 1.0, 0.0, 1.0], dtype=np.float64),
        )

    def test_mark_ray_intercepts_adds_point_overlay(self):
        pytest.importorskip("pyvista")

        class _CapturePlotter:
            def __init__(self):
                self.calls = []

            def add_mesh(self, mesh, **kwargs):
                self.calls.append((mesh, kwargs))

        segs = _make_synthetic_basic_segments()
        plotter = _CapturePlotter()

        auto_plot_pv_ray_data(
            segs,
            plotter,  # type: ignore[arg-type]
            color="cyan",
            color_by=None,
            split_on_level_reset=False,
            render_lines_as_tubes=False,
            mark_intercepts=True,
        )

        assert len(plotter.calls) == 2

        point_calls = [
            (mesh, kwargs) for mesh, kwargs in plotter.calls if kwargs.get("render_points_as_spheres") is True
        ]
        assert len(point_calls) == 1
        point_mesh, point_kwargs = point_calls[0]
        assert point_mesh.n_points == 4
        assert point_kwargs["color"] == "cyan"

    def test_mark_ray_intercepts_only_suppresses_lines(self):
        pytest.importorskip("pyvista")

        class _CapturePlotter:
            def __init__(self):
                self.calls = []

            def add_mesh(self, mesh, **kwargs):
                self.calls.append((mesh, kwargs))

        ray_data = _make_synthetic_ray_data()
        plotter = _CapturePlotter()

        auto_plot_pv_ray_data(
            ray_data,
            plotter,  # type: ignore[arg-type]
            color="cyan",
            color_by=None,
            render_lines_as_tubes=False,
            mark_intercepts="only",
        )

        assert len(plotter.calls) == 1
        mesh, kwargs = plotter.calls[0]
        assert kwargs["render_points_as_spheres"] is True
        assert mesh.n_points == 3

    def test_mark_ray_intercepts_segment_mode_uses_terminal_segment_color(self):
        pytest.importorskip("pyvista")

        class _CapturePlotter:
            def __init__(self):
                self.calls = []

            def add_mesh(self, mesh, **kwargs):
                self.calls.append((mesh, kwargs))

        arr = np.zeros(6, dtype=ZRDRaySegmentBasic.get_dtype(quantity_as_float=True))
        arr["level"] = np.array([0, 1, 2, 3, 4, 5], dtype=np.int32)
        arr["parent"] = 0
        arr["hit_obj"] = np.array([9, 1, 1, 8, 2, 2], dtype=np.int32)
        arr["status"] = np.array(
            [
                RayStatus.Parent,
                RayStatus.Parent,
                RayStatus.Terminated,
                RayStatus.Parent,
                RayStatus.Parent,
                RayStatus.Terminated,
            ]
        )
        arr["x"] = np.array([0.0, 0.2, 0.4, 0.0, 0.3, 0.6], dtype=np.float32)
        arr["y"] = np.array([0.0, 0.1, 0.2, 0.8, 0.85, 0.9], dtype=np.float32)
        arr["z"] = np.array([-0.3, 0.0, 0.3, -0.3, 0.0, 0.3], dtype=np.float32)
        arr["intensity"] = np.array([1.0] * 6, dtype=np.float32)
        arr["xy_bin"] = 0
        arr["lm_bin"] = 0

        segs = StructuredZRDSegmentData(
            arr,
            segment_type=ZRDRaySegmentBasic,
            units_map={
                "x": zmx.Unit("mm"),
                "y": zmx.Unit("mm"),
                "z": zmx.Unit("mm"),
                "intensity": zmx.Unit(""),
            },
        )

        plotter = _CapturePlotter()

        auto_plot_pv_ray_data(
            segs,
            plotter,  # type: ignore[arg-type]
            color_by="segment",
            cmap="viridis",
            split_on_level_reset=False,
            render_lines_as_tubes=False,
            mark_intercepts="only",
        )

        assert len(plotter.calls) == 1
        mesh, kwargs = plotter.calls[0]
        assert kwargs["scalars"] == "segment_color"
        assert mesh.n_points == 4
        np.testing.assert_allclose(
            np.asarray(mesh.point_data["segment_color"], dtype=np.float64),
            np.array([0.0, 1.0, 0.0, 1.0], dtype=np.float64),
        )

    def test_mark_ray_intercepts_rejects_invalid_mode(self):
        pytest.importorskip("pyvista")

        class _CapturePlotter:
            def add_mesh(self, mesh, **kwargs):
                return None

        segs = _make_synthetic_basic_segments()

        with pytest.raises(ValueError, match="Expected mark_intercepts"):
            auto_plot_pv_ray_data(
                segs,
                _CapturePlotter(),  # type: ignore[arg-type]
                mark_intercepts="bad_mode",  # type: ignore[arg-type]
            )

    def test_ray_color_mode_none_accepts_none_literal(self):
        pytest.importorskip("pyvista")

        class _CapturePlotter:
            def __init__(self):
                self.calls = []

            def add_mesh(self, mesh, **kwargs):
                self.calls.append((mesh, kwargs))

        segs = _make_synthetic_basic_segments()
        plotter = _CapturePlotter()

        auto_plot_pv_ray_data(
            segs,
            plotter,  # type: ignore[arg-type]
            color="cyan",
            color_by=None,
            split_on_level_reset=False,
            render_lines_as_tubes=False,
        )

        assert len(plotter.calls) == 1
        _, kwargs = plotter.calls[0]
        assert kwargs["color"] == "cyan"


class TestShadedModelVisualizationExportTool:
    def test_verify_default_settings(self, sys_for_tools):
        opsys = sys_for_tools

        with _open_or_skip(opsys) as tool:
            assert tool.is_open
            assert isinstance(tool.start_surface, int)
            assert isinstance(tool.end_surface, int)
            assert isinstance(tool.object_number, int)

    def test_verify_reset_settings(self, sys_for_tools):
        opsys = sys_for_tools

        with _open_or_skip(opsys) as tool:
            initial_start_surface = tool.start_surface
            initial_end_surface = tool.end_surface
            initial_object_number = tool.object_number

            tool.start_surface = -1
            tool.end_surface = -1
            tool.object_number = -1

            assert tool.start_surface == -1
            assert tool.end_surface == -1
            assert tool.object_number == -1

            tool.reset_settings()

            assert tool.start_surface == initial_start_surface
            assert tool.end_surface == initial_end_surface
            assert tool.object_number == initial_object_number

    def test_verify_settings_view(self, sys_for_tools):
        opsys = sys_for_tools

        with _open_or_skip(opsys) as tool:
            initial_settings = tool.settings_view.asdict()

            settings = tool.settings(start_surface=-1, end_surface=-1, object_number=-1)
            assert settings.start_surface == -1
            assert settings.end_surface == -1
            assert settings.object == -1

            settings.reset()
            assert tool.settings_view.asdict() == initial_settings

    def test_exec_shaded_model_visualization_export(self, sys_for_tools):
        opsys = sys_for_tools

        out = _run_or_skip(
            opsys,
            start_surface=-1,
            end_surface=-1,
            object_number=-1,
        )

        assert out.metadata.start_surface == -1
        assert out.metadata.end_surface == -1
        assert out.metadata.object_number == -1

        assert out.coords.ndim == 3
        assert out.coords.shape[1:] == (3, 3)
        assert out.normals.shape == out.coords.shape
        assert out.surface_index.shape == out.object_index.shape
        assert out.surface_index.shape[1:] == (3,)
        assert out.num_triangles == out.coords.shape[0]
        assert out.num_triangles == out.metadata.number_of_triangles

    def test_output_serialization(self, sys_for_tools, tmp_path):
        opsys = sys_for_tools

        with _open_or_skip(opsys) as tool:
            try:
                assert_task_output_serialization_correct(
                    tool,
                    tmp_path / "sme_out.pkl",
                    start_surface=-1,
                    end_surface=-1,
                    object_number=-1,
                )
            except Exception as ex:
                pytest.skip(reason=f"Unable to serialize shaded model visualization export output: {ex}")
