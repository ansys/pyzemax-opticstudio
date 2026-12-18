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

"""Regression tests for detector-family settings, results, and static dispatch."""

from functools import wraps
import inspect
import json
import logging
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from typing import get_overloads

from PIL import Image
import numpy as np
from numpy.testing import assert_allclose, assert_array_equal
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.analyses import detector as detector_module
from ansys.zemax.opticstudio.analyses.analysis import Analysis
from ansys.zemax.opticstudio.analyses.detector import (
    DetectorColorViewerAnalysis,
    DetectorPolarViewerAnalysis,
    DetectorRectangleViewerAnalysis,
    _validate_database,
)
from ansys.zemax.opticstudio.analyses.ops.nsc import NscAnalyses
from ansys.zemax.opticstudio.results.outputs.analyses.detector import (
    BaseDetectorViewerOutput,
    DetectorColorViewerOutput,
    DetectorPolarViewerOutput,
    DetectorRectangleViewerOutput,
)
from ansys.zemax.opticstudio.tools import NscSystemTools
from ansys.zemax.opticstudio.utilities.net import get_zosapi_symbol

from ...utils import assert_export_import_task_settings_json, assert_max_log_level, assert_no_nan_or_inf


@pytest.fixture
def color_system(zos_conn):
    opsys = zos_conn.load_new_sample_system(
        r"Non-sequential\Colorimetry\Example 1  Two-color mixing gives white.ZMX",
        name="viewer-color",
        no_analyses=True,
    ).infer_as("nsc")
    detector = opsys[5].infer_as("DetectorColor")
    detector.num_x_pixels = 15
    detector.num_y_pixels = 9
    opsys.tools.run_nsc_ray_trace(num_rays_per_source=200, rayfile=False)
    try:
        yield opsys
    finally:
        opsys.close()


@pytest.fixture
def polar_system(zos_conn):
    opsys = zos_conn.make_new_system("nsc", "viewer-polar")
    opsys.append(obj_type=zmx.NscObjectType.SourcePoint)
    detector = opsys.append(obj_type=zmx.NscObjectType.DetectorPolar)
    detector.num_angular_pixels = 12
    detector.num_radial_pixels = 11
    opsys.tools.run_nsc_ray_trace(num_rays_per_source=200, rayfile=False)
    try:
        yield opsys
    finally:
        opsys.close()


def test_database_validation(tmp_path):
    opsys = SimpleNamespace(filepath=tmp_path / "system.zmx")
    trace = tmp_path / "trace.ZRD"
    trace.touch()
    (tmp_path / "system.ZRD").touch()
    for value in (trace, trace.with_suffix(""), "trace"):
        assert _validate_database(value, opsys) == "trace.ZRD"
    assert _validate_database("default", opsys) == "system.ZRD"
    assert _validate_database(None, opsys) == ""
    assert _validate_database("", opsys) == ""
    with pytest.raises(FileNotFoundError, match="missing.ZRD"):
        _validate_database("missing", opsys)
    other = tmp_path / "other"
    other.mkdir()
    outside = other / "trace.ZRD"
    outside.touch()
    with pytest.raises(ValueError, match="beside the optical system"):
        _validate_database(outside, opsys)


@pytest.mark.parametrize(
    ("data_type", "value_unit", "coordinate_unit"),
    (
        ("irradiance", "W/cm^2", "mm"),
        ("coherent irradiance", "W/cm^2", "mm"),
        ("phase", "degrees", "mm"),
        ("intensity", "W/sr", "degrees"),
        ("radiance position", "W/cm^2/sr", "mm"),
        ("radiance angle", "W/cm^2/sr", "degrees"),
    ),
)
def test_rectangle_modes(nsc_sys_for_analyses, data_type, value_unit, coordinate_unit, caplog):
    opsys = nsc_sys_for_analyses
    detector = opsys[14].infer_as("DetectorRectangle")
    with opsys.analyses.open_detector_viewer(detector=detector) as viewer:
        assert isinstance(viewer, DetectorRectangleViewerAnalysis)
        original = viewer.settings_view.asdict()
        out = viewer.run(data_type=data_type)
        assert isinstance(out, DetectorRectangleViewerOutput)
        assert viewer.settings_view.asdict() == original
        assert out.z.units == zmx.Unit(value_unit)
        assert out.x.units == zmx.Unit(coordinate_unit)
        assert out.shape == out.z.shape == (250, 250)
        assert out.mesh.shape == (2, 250, 250)
        assert_array_equal(out.z.m, np.array(out.TheResults.GetDataGrid(0).Values))
        assert_no_nan_or_inf(out.z.m)
        assert out.has_beam_statistics
        assert out.centroid_x.units == zmx.Unit("mm")
        assert out.rms_radius.shape == out.beam_wavelengths.shape == (1,)
        if coordinate_unit == "mm":
            assert_allclose(out.x.m[:2], (-0.0498, -0.0494))
    assert_allclose(out.z[125, :].m, out.z.m[125, :])
    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize("route", ("system", "class", "generic"))
def test_color_dispatch(color_system, route):
    detector = color_system[5].infer_as("DetectorColor")
    if route == "system":
        out = color_system.analyses.run_detector_viewer(detector=detector)
    elif route == "class":
        out = NscAnalyses.run_detector_viewer(color_system, detector=detector)
    else:
        out = color_system.analyses.run(zmx.AnalysisType.DetectorViewer, detector=detector)
    assert isinstance(out, DetectorColorViewerOutput)
    assert isinstance(out, zmx.typing.DetectorColorViewerOutput)
    assert out.shape == (9, 15)
    assert out.z.shape == out.shape
    assert out.units_z == zmx.Unit("W/mm^2")
    assert_allclose(out.x.m, -10 + (np.arange(15) + 0.5) * 20 / 15)
    assert_allclose(out.y.m, -10 + (np.arange(9) + 0.5) * 20 / 9)


def test_generic_run_selects_family_before_opening(nsc_sys_for_analyses):
    with nsc_sys_for_analyses.make_copy() as opsys:
        color = opsys.append(obj_type=zmx.NscObjectType.DetectorColor)
        out = opsys.analyses.run(zmx.AnalysisType.DetectorViewer, detector=color)
        assert isinstance(out, DetectorColorViewerOutput)
        assert out.metadata.detector_info.number == color.number


def test_rectangle_lookup_and_family_reassignment(nsc_sys_for_analyses, color_system):
    opsys = nsc_sys_for_analyses
    with opsys.analyses.open_detector_viewer(detector=14) as viewer:
        assert isinstance(viewer, DetectorRectangleViewerAnalysis)
        viewer.detector = opsys[15].name
        assert viewer.detector is opsys[15]
        with pytest.raises(ValueError, match="different optical system"):
            viewer.detector = color_system[5]
        with opsys.make_copy() as copy:
            color = copy.append(obj_type=zmx.NscObjectType.DetectorColor)
            with copy.analyses.open_detector_viewer(detector=14) as copied_viewer:
                with pytest.raises(ValueError, match="DetectorRectangleObject"):
                    copied_viewer.detector = color
                assert copied_viewer.detector is copy[14]


@pytest.mark.parametrize(
    "setting",
    (
        {"row_col": 1},
        {"z_plane": 1},
        {"show_as": "CrossSection_Row"},
        {"data_type": "PositionSpace"},
        {"scale": "linear"},
        {"plot_min": 0.0},
        {"plot_max": 0.0},
    ),
)
def test_removed_rectangle_settings_are_rejected(nsc_sys_for_analyses, setting):
    with nsc_sys_for_analyses.analyses.open_detector_viewer() as viewer:
        with pytest.raises((TypeError, ValueError)):
            viewer.run(**setting)


def test_color_rejects_rectangle_data_modes(color_system):
    with color_system.analyses.open_detector_viewer() as viewer:
        with pytest.raises(ValueError, match="data_type"):
            viewer.settings_view.data_type = "phase"
        assert viewer.data_type == "irradiance"


@pytest.mark.parametrize("angles", ((), (0, 1, 2, 3, 4, 5), (-1,), (361,), (12.5,)))
def test_polar_invalid_angles(polar_system, angles):
    with polar_system.analyses.open_detector_viewer() as viewer:
        with pytest.raises(ValueError, match="one to five integer"):
            viewer.angle_list = angles


def test_polar_round_trips_and_restores_settings(polar_system, tmp_path):
    with polar_system.analyses.open_detector_viewer() as viewer:
        assert isinstance(viewer, DetectorPolarViewerAnalysis)
        before = viewer.settings_view.asdict()
        with viewer.temp_settings(show_as="directivity full", normalize=True, angle_list=(0, 45, 90)):
            assert viewer.show_as == "directivity full"
            assert viewer.normalize is True
            assert int(viewer.TheSettings.Scale) == 1
            assert viewer.angle_list == (0, 45, 90)
        assert viewer.settings_view.asdict() == before
        for field in ("contrast", "suppress_frame", "output_file", "row_col"):
            with pytest.raises(TypeError, match="unexpected keyword argument"):
                getattr(viewer, "settings")(**{field: 1})
        with pytest.raises(ValueError, match="only supported"):
            viewer.settings(normalize=True)
        assert_export_import_task_settings_json(
            viewer, tmp_path, show_as="directivity full", normalize=True, angle_list=(0, 45, 90)
        )


@pytest.mark.parametrize(("mode", "normalize"), (("directivity full", False), ("directivity half", True)))
def test_polar_directivity(polar_system, mode, normalize, tmp_path, agg_plt):
    out = polar_system.analyses.run_detector_viewer(
        detector=polar_system[3].infer_as("DetectorPolar"),
        show_as=mode,
        normalize=normalize,
        angle_list=(0, 45, 90),
    )
    assert out.directivity.shape == (21, 3)
    assert_allclose(out.directivity_angles.m, (0, 45, 90))
    assert_allclose(out.scan_angles.m[[0, -1]], (-180, 180))
    assert_no_nan_or_inf(out.directivity.m)
    assert out.metadata.normalized is normalize
    if normalize:
        assert out.directivity.units.dimensionless
        assert_allclose(out.directivity.m.max(), 1)
    else:
        assert out.directivity.units == zmx.Unit("W/sr")
    with pytest.raises(ValueError, match="scalar map"):
        _ = out.z
    out.save_plot(tmp_path / "directivity.png")
    assert (tmp_path / "directivity.png").is_file()


@pytest.mark.parametrize(("show_as", "projection"), (("false color", "polar"), ("directivity full", "rectilinear")))
def test_polar_scan_animation_frame(polar_system, show_as, projection):
    pytest.importorskip("matplotlib")
    from matplotlib.figure import Figure

    out = polar_system.analyses.run_detector_viewer(
        detector=polar_system[3].infer_as("DetectorPolar"),
        show_as=show_as,
    )

    fig = Figure()
    out._animate_scan_hook(fig)

    assert [ax.name for ax in fig.axes if ax.get_label() != "<colorbar>"] == [projection]


@pytest.fixture
def agg_plt():
    """Provide pyplot, using the non-interactive Agg backend for the duration of a test."""
    matplotlib = pytest.importorskip("matplotlib")
    import matplotlib.pyplot as plt

    original_backend = matplotlib.get_backend()
    plt.switch_backend("agg")
    yield plt
    plt.close("all")
    plt.switch_backend(original_backend)


class _AnimationEvents(list):
    """Ordered record of the NSC ray traces, and drawn detector viewer results, of an animated scan."""

    probe = staticmethod(lambda: None)  # called at each ray trace, to record the state of the system at that time

    @property
    def kinds(self):
        return [event[0] for event in self]

    def of_kind(self, kind):
        return [event for event in self if event[0] == kind]


@pytest.fixture
def animation_events(monkeypatch):
    """Record, in order, the NSC ray traces and the peak value of each detector viewer result drawn."""
    events = _AnimationEvents()
    original_trace = NscSystemTools.run_nsc_ray_trace
    original_hook = BaseDetectorViewerOutput._animate_scan_hook

    @wraps(original_trace)  # keeps the signature, which is used to validate the arguments given to the trace
    def _trace(self, *args, **kwargs):
        events.append(("trace", kwargs, events.probe()))
        return original_trace(self, *args, **kwargs)

    def _hook(self, fig, **plot_kwargs):
        events.append(("draw", float(np.max(self.z.m))))
        return original_hook(self, fig, **plot_kwargs)

    monkeypatch.setattr(NscSystemTools, "run_nsc_ray_trace", _trace)
    monkeypatch.setattr(BaseDetectorViewerOutput, "_animate_scan_hook", _hook)
    return events


def _count_figure_updates(fig):
    updates = []
    flush_events = fig.canvas.flush_events

    def _flush_events():
        updates.append(1)
        flush_events()

    fig.canvas.flush_events = _flush_events
    return updates


@pytest.mark.parametrize("delta", (False, True))
def test_animate_analysis_scan_runs_ray_trace_for_detector_viewer(
    nsc_sys_for_analyses, agg_plt, animation_events, delta, caplog
):
    opsys = nsc_sys_for_analyses
    detector = opsys[14].infer_as("DetectorRectangle")
    param = detector.z
    initial_value = param.value
    animation_events.probe = lambda: param.value.m

    N = 5
    expected_values = [(initial_value + zmx.Quantity(dz, "mm")).m for dz in np.linspace(-1, 1, N)]
    ray_trace_kwargs = {"num_rays_per_source": 2000, "rayfile": False}
    fig = agg_plt.figure(layout="constrained")
    updates = _count_figure_updates(fig)
    with opsys.analyses.open_detector_viewer(detector=detector) as viewer:
        if delta:
            out = zmx.parameter.animate_analysis_scan_delta(
                viewer, param, "1 mm", num=N, fig=fig, pause=0, block=False, ray_trace_kwargs=ray_trace_kwargs
            )
        else:
            out = zmx.parameter.animate_analysis_scan(
                viewer,
                param,
                initial_value - zmx.Quantity(1, "mm"),
                initial_value + zmx.Quantity(1, "mm"),
                num=N,
                fig=fig,
                pause=0,
                block=False,
                ray_trace_kwargs=ray_trace_kwargs,
            )

    assert out is None
    assert pytest.approx(param.value.m, abs=1e-9) == initial_value.m
    assert len(updates) == N

    # A ray trace, with the arguments given, runs before each analysis, once the parameter has been set
    assert animation_events.kinds == ["trace", "draw"] * N
    traces = animation_events.of_kind("trace")
    assert all(kwargs == {"show_progress": False, **ray_trace_kwargs} for _, kwargs, _ in traces)
    assert [value for _, _, value in traces] == pytest.approx(expected_values)

    # The detector data comes from the ray trace of its own step: the irradiance is peaked in focus (the middle
    # step), whereas the data of a single, earlier, ray trace would be the same at every step
    peaks = [peak for _, peak in animation_events.of_kind("draw")]
    assert peaks[N // 2] > 3 * max(peaks[0], peaks[-1])

    assert_max_log_level(caplog.records, logging.INFO)  # in particular, no warning of stale detector data


@pytest.mark.parametrize(
    "ray_trace_kwargs",
    (
        None,
        {},
        {"show_progress": True},  # explicitly given arguments take priority over the defaults
    ),
)
def test_animate_analysis_scan_ray_trace_defaults(nsc_sys_for_analyses, agg_plt, monkeypatch, ray_trace_kwargs):
    opsys = nsc_sys_for_analyses
    detector = opsys[14].infer_as("DetectorRectangle")

    calls = []

    @wraps(NscSystemTools.run_nsc_ray_trace)
    def _stub(self, *args, **kwargs):
        calls.append(kwargs)

    monkeypatch.setattr(NscSystemTools, "run_nsc_ray_trace", _stub)

    with opsys.analyses.open_detector_viewer(detector=detector) as viewer:
        zmx.parameter.animate_analysis_scan_delta(
            viewer, detector.z, "1 mm", num=2, pause=0, block=False, ray_trace_kwargs=ray_trace_kwargs
        )

    # A ray trace is always run for a detector viewer, and does not show its own progress bar unless it is asked to
    assert calls == [{"show_progress": False, **(ray_trace_kwargs or {})}] * 2


def test_animate_analysis_scan_invalid_ray_trace_kwargs(nsc_sys_for_analyses, agg_plt, animation_events):
    opsys = nsc_sys_for_analyses
    detector = opsys[14].infer_as("DetectorRectangle")
    initial_value = detector.z.value

    with opsys.analyses.open_detector_viewer(detector=detector) as viewer:
        with pytest.raises(TypeError, match="ray_trace_kwargs.*num_rays"):
            zmx.parameter.animate_analysis_scan_delta(
                viewer, detector.z, "1 mm", num=3, block=False, ray_trace_kwargs={"num_rays": 100}
            )

    assert animation_events == []  # rejected before anything was run
    assert agg_plt.get_fignums() == []
    assert detector.z.value == initial_value


def test_animate_analysis_scan_continues_if_ray_trace_fails(
    nsc_sys_for_analyses, agg_plt, animation_events, monkeypatch, caplog
):
    opsys = nsc_sys_for_analyses
    detector = opsys[14].infer_as("DetectorRectangle")
    original_trace = NscSystemTools.run_nsc_ray_trace
    calls = []

    @wraps(original_trace)
    def _flaky_trace(self, *args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("the ray trace failed")
        return original_trace(self, *args, **kwargs)

    monkeypatch.setattr(NscSystemTools, "run_nsc_ray_trace", _flaky_trace)

    fig = agg_plt.figure(layout="constrained")
    updates = _count_figure_updates(fig)
    with opsys.analyses.open_detector_viewer(detector=detector) as viewer:
        zmx.parameter.animate_analysis_scan_delta(
            viewer,
            detector.z,
            "1 mm",
            num=3,
            fig=fig,
            pause=0,
            block=False,
            ray_trace_kwargs={"num_rays_per_source": 500, "rayfile": False},
        )

    assert len(calls) == 3
    assert animation_events.kinds == ["trace", "draw", "trace", "draw"]  # nothing is analyzed or drawn after a failure
    assert len(updates) == 2
    errors = [r for r in caplog.records if r.levelno == logging.ERROR and "the ray trace failed" in r.getMessage()]
    assert len(errors) == 1


@pytest.mark.parametrize("function", ("animate_analysis_scan", "animate_analysis_scan_delta"))
@pytest.mark.parametrize("ray_trace_kwargs", ({}, {"num_rays_per_source": 100}))
def test_animate_analysis_scan_rejects_ray_trace_kwargs_for_other_analyses(
    nsc_sys_for_analyses, agg_plt, animation_events, function, ray_trace_kwargs
):
    opsys = nsc_sys_for_analyses
    detector = opsys[14].infer_as("DetectorRectangle")
    initial_value = detector.z.value

    with opsys.analyses.open_nsc_surface_sag() as analysis:
        with pytest.raises(TypeError, match="ray_trace_kwargs.*detector viewer.*NscSurfaceSagAnalysis"):
            getattr(zmx.parameter, function)(
                analysis, detector.z, "1 mm", "2 mm", num=2, block=False, ray_trace_kwargs=ray_trace_kwargs
            )

    assert animation_events == []  # rejected before anything was run
    assert agg_plt.get_fignums() == []
    assert detector.z.value == initial_value


def test_animate_analysis_scan_does_not_run_ray_trace_for_other_analyses(
    nsc_sys_for_analyses, agg_plt, animation_events
):
    opsys = nsc_sys_for_analyses
    detector = opsys[14].infer_as("DetectorRectangle")
    animation_events.clear()

    N = 3
    fig = agg_plt.figure(layout="constrained")
    updates = _count_figure_updates(fig)
    with opsys.analyses.open_nsc_surface_sag() as analysis:
        zmx.parameter.animate_analysis_scan_delta(analysis, detector.z, "1 mm", num=N, fig=fig, pause=0, block=False)

    assert len(updates) == N
    assert animation_events == []  # no ray trace, as only detector viewers use the data of one


def test_animate_analysis_scan_overloads():
    for function in (zmx.parameter.animate_analysis_scan, zmx.parameter.animate_analysis_scan_delta):
        viewer_overload, generic_overload = get_overloads(function)
        viewer_params = inspect.signature(viewer_overload).parameters
        generic_params = inspect.signature(generic_overload).parameters

        # The overload selecting detector viewers takes the ray trace arguments, and is otherwise the same as the other
        assert viewer_params["analysis"].annotation == "BaseDetectorViewerAnalysis"
        assert generic_params["analysis"].annotation == "Analysis[T_Out]"
        assert "ray_trace_kwargs" in viewer_params
        assert "ray_trace_kwargs" not in generic_params
        shared = [name for name in viewer_params if name not in ("analysis", "ray_trace_kwargs")]
        assert shared == [name for name in generic_params if name != "analysis"]
        assert all(viewer_params[name] == generic_params[name] for name in shared)

        # and the implementation accepts both
        assert "ray_trace_kwargs" in inspect.signature(function).parameters


def test_animate_analysis_scan_reads_detector_data_from_saved_rays(color_system, agg_plt, animation_events, tmp_path):
    color_system.save(tmp_path / "detector.zmx")  # a ray database must be beside the system file
    detector = color_system[5].infer_as("DetectorColor")
    animation_events.clear()

    N = 3
    fig = agg_plt.figure(layout="constrained")
    updates = _count_figure_updates(fig)
    with color_system.analyses.open_detector_viewer(detector=detector) as viewer:
        zmx.parameter.animate_analysis_scan_delta(
            viewer,
            detector.z,
            "0.1 mm",
            num=N,
            fig=fig,
            pause=0,
            block=False,
            ray_trace_kwargs={"num_rays_per_source": 200, "rayfile": True},
            ray_filter="H5",  # can only be used when reading from the ray database of the ray trace
        )
        # The settings of the viewer are not left changed (checked before the with block closes the viewer, after
        # which its settings can no longer be read)
        assert viewer.zrd_file is None

    assert animation_events.kinds == ["trace", "draw"] * N
    assert len(updates) == N
    assert all(peak > 0 for _, peak in animation_events.of_kind("draw"))


def test_animate_analysis_scan_detector_viewer_saves_gif(nsc_sys_for_analyses, agg_plt, tmp_path):
    opsys = nsc_sys_for_analyses
    detector = opsys[14].infer_as("DetectorRectangle")

    gif = tmp_path / "detector.gif"
    with opsys.analyses.open_detector_viewer(detector=detector) as viewer:
        zmx.parameter.animate_analysis_scan_delta(
            viewer,
            detector.z,
            "1 mm",
            num=3,
            pause=0,
            block=False,
            save_gif=gif,
            gif_frame_time=0.2,
            ray_trace_kwargs={"num_rays_per_source": 500, "rayfile": False},
        )

    with Image.open(gif) as img:
        assert getattr(img, "n_frames", 1) == 3
        durations = []
        for i in range(3):
            img.seek(i)
            durations.append(img.info["duration"])
    assert durations == [200] * 3


@pytest.mark.parametrize(
    ("system_fixture", "object_number", "detector_family", "projection"),
    (
        ("color_system", 5, "DetectorColor", "rectilinear"),
        ("polar_system", 3, "DetectorPolar", "polar"),
    ),
)
def test_animate_analysis_scan_detector_families(
    request, agg_plt, animation_events, system_fixture, object_number, detector_family, projection
):
    opsys = request.getfixturevalue(system_fixture)
    detector = opsys[object_number].infer_as(detector_family)
    animation_events.clear()  # discard the ray trace of the system fixture's own set-up

    N = 3
    fig = agg_plt.figure(layout="constrained")
    updates = _count_figure_updates(fig)
    with opsys.analyses.open_detector_viewer(detector=detector) as viewer:
        zmx.parameter.animate_analysis_scan_delta(
            viewer,
            detector.z,
            "0.1 mm",
            num=N,
            fig=fig,
            pause=0,
            block=False,
            ray_trace_kwargs={"num_rays_per_source": 100, "rayfile": False},
        )

    assert animation_events.kinds == ["trace", "draw"] * N
    assert len(updates) == N
    assert fig.axes[0].name == projection


def test_run_resets_native_log_scale(nsc_sys_for_analyses, monkeypatch, caplog):
    with nsc_sys_for_analyses.analyses.open_detector_viewer() as viewer:
        expected = viewer.run()
        viewer.TheSettings.Scale = type(viewer.TheSettings.Scale)(2)
        viewer.TheSettings.PlotScaleMinimum = 2.0
        viewer.TheSettings.PlotScaleMaximum = 4.0
        applied = []
        original_hook = viewer._pre_run_hook

        def capture_scale(**kwargs):
            original_hook(**kwargs)
            applied.append(int(viewer.TheSettings.Scale))

        monkeypatch.setattr(viewer, "_pre_run_hook", capture_scale)
        out = viewer.run()
        assert applied == [0]
        assert int(viewer.TheSettings.Scale) == 0
        assert viewer.TheSettings.PlotScaleMinimum == 2.0
        assert viewer.TheSettings.PlotScaleMaximum == 4.0
        assert_allclose(out.z.m, expected.z.m)
        assert out.metadata.normalized is False
        assert {"scale", "plot_min", "plot_max"}.isdisjoint(viewer.settings_view.names)
    assert "Resetting Detector Viewer Scale setting to 'Linear'" in caplog.text
    assert "np.log10(out.z.m)" in caplog.text


@pytest.mark.parametrize("normalize", (False, True))
def test_polar_normalization_controls_native_execution(polar_system, normalize, tmp_path, monkeypatch):
    applied = []
    with polar_system.analyses.open_detector_viewer() as viewer:
        original_hook = viewer._pre_run_hook

        def capture_scale(**kwargs):
            original_hook(**kwargs)
            applied.append(int(viewer.TheSettings.Scale))

        monkeypatch.setattr(viewer, "_pre_run_hook", capture_scale)
        out = viewer.run(show_as="directivity full", normalize=normalize)
        assert applied == [int(normalize)]
        assert viewer.normalize is False
        assert int(viewer.TheSettings.Scale) == 0
    assert out.metadata.normalized is normalize
    assert out.directivity.units == (zmx.Unit("") if normalize else zmx.Unit("W/sr"))
    if normalize:
        assert_allclose(out.directivity.m.max(), 1)
    path = tmp_path / "directivity.json"
    out.save(path)
    restored = zmx.results.load_output(path)
    assert isinstance(restored, DetectorPolarViewerOutput)
    assert restored.metadata.normalized is normalize
    assert restored == out


@pytest.mark.parametrize("mode", ("false color", "true color"))
def test_polar_normalization_rejects_maps(polar_system, mode):
    with polar_system.analyses.open_detector_viewer() as viewer:
        before = viewer.settings_view.asdict()
        with pytest.raises(ValueError, match="only supported for Polar directivity"):
            viewer.run(show_as=mode, normalize=True)
        assert viewer.settings_view.asdict() == before


@pytest.mark.parametrize("mode", ("false color", "true color"))
def test_polar_maps(polar_system, mode, tmp_path, agg_plt):
    out = polar_system.analyses.run_detector_viewer(
        detector=polar_system[3].infer_as("DetectorPolar"),
        show_as=mode,
    )
    assert isinstance(out, DetectorPolarViewerOutput)
    assert out.shape == (12, 11)
    assert_allclose(out.polar_angles.m, np.arange(11) * 18)
    assert_allclose(out.azimuths.m, -180 + np.arange(12) * 30)
    if mode == "true color":
        assert out.rgb_data.shape == (12, 11, 3)
    else:
        assert out.z.shape == out.shape
        assert out.z.units == zmx.Unit("W/sr")
    out.save_plot(tmp_path / "polar.png")
    assert (tmp_path / "polar.png").is_file()


def test_color_rgb_export_and_serialization(color_system, tmp_path, agg_plt):
    detector = color_system[5].infer_as("DetectorColor")
    with color_system.analyses.open_detector_viewer(detector=detector) as viewer:
        image = tmp_path / "native.png"
        out = viewer.run(show_as="true color", output_file=image)
        assert image.is_file()
        grid = out.TheResults.GetDataGridRgb(0)
        expected = np.empty((9, 15, 3))
        for y in range(9):
            for x in range(15):
                pixel = grid.GetValue(x, y)
                expected[y, x] = (pixel.R, pixel.G, pixel.B)
        assert_allclose(out.rgb_data, expected / 255)
        assert np.max(out.rgb_data) > 0
    for ext in (".json", ".pkl"):
        path = tmp_path / f"rgb{ext}"
        out.save(path)
        restored = zmx.results.load_output(path)
        assert isinstance(restored, DetectorColorViewerOutput)
        assert restored == out
    out.save_plot(tmp_path / "rgb.png", add_logo=False)
    assert (tmp_path / "rgb.png").is_file()
    with pytest.raises(ValueError, match="scalar map"):
        _ = out.z


def test_color_spectrum_prerequisite_and_flux(color_system, tmp_path, agg_plt):
    detector = color_system[5].infer_as("DetectorColor")
    with color_system.analyses.open_detector_viewer(detector=detector) as viewer:
        with pytest.raises(ValueError, match="RecordSpectralData"):
            viewer.run(show_as="spectrum")
        assert not detector.TheRow.TypeData.RecordSpectralData
        detector.TheRow.TypeData.RecordSpectralData = True
        detector.TheRow.TypeData.NumberOfSpectralData = 11
        color_system.tools.run_nsc_ray_trace(num_rays_per_source=200, rayfile=False)
        out = viewer.run(show_as="spectrum")
        assert out.flux.shape == out.wavelengths.shape == (11,)
        assert out.flux.units == zmx.Unit("W")
        assert out.wavelengths.units == zmx.Unit("um")
        assert_allclose(out.wavelengths.m, 0.45 + (np.arange(11) + 0.5) * 0.2 / 11)
        assert_allclose(out.flux.m.sum(), 4)
        with pytest.raises(ValueError, match="map coordinates"):
            _ = out.x
    out.save(tmp_path / "spectrum.json")
    restored = zmx.results.load_output(tmp_path / "spectrum.json")
    assert isinstance(restored, DetectorColorViewerOutput)
    assert restored == out
    out.save_plot(tmp_path / "spectrum.png")
    assert (tmp_path / "spectrum.png").is_file()


def test_actual_database_filtering(color_system, tmp_path):
    color_system.save(tmp_path / "detector.zmx")
    color_system.tools.run_nsc_ray_trace(num_rays_per_source=200, rayfile=True)
    with color_system.analyses.open_detector_viewer() as viewer:
        viewer.settings(zrd_file="default")
        assert viewer.zrd_file == tmp_path / "detector.ZRD"
        assert viewer.TheSettings.RayDatabaseFilename == "detector.ZRD"
        out = viewer.run(ray_filter="H5")
        assert out.z.m.max() > 0
        filtered = viewer.run(ray_filter="X_HIT(5,999)")
        assert np.count_nonzero(filtered.z.m) == 0
        viewer.zrd_file = ""
        assert viewer.zrd_file is None
        with pytest.raises(ValueError, match="requires a selected"):
            viewer.run(ray_filter="H5")
    out.save(tmp_path / "database.json")
    restored = zmx.results.load_output(tmp_path / "database.json")
    assert isinstance(restored, DetectorColorViewerOutput)
    assert restored.metadata.zrd_file == tmp_path / "detector.ZRD"
    assert restored == out


def test_existing_handle_mapping_and_removed_mode_fallback(color_system):
    analysis_id = get_zosapi_symbol("Analysis.AnalysisIDM.DetectorViewer")
    for flag, expected in ((2, DetectorColorViewerAnalysis), (5, Analysis)):
        handle = color_system.TheSystem.Analyses.New_Analysis_SettingsFirst(analysis_id)
        settings_type = get_zosapi_symbol("Analysis.Settings.RayTracing.IAS_DetectorViewer")
        settings = settings_type(handle.GetSettings())
        settings.Detector.SetDetectorNumber(5)
        settings.ShowAs = type(settings.ShowAs)(flag)
        with Analysis._from_existing(handle, color_system) as wrapped:
            assert type(wrapped) is expected


@pytest.mark.parametrize(
    ("source_unit", "map_unit", "label"),
    (("mW", "W/mm^2", "Irradiance"), ("lm", "lm/mm^2", "Illuminance"), ("J", "J/mm^2", "Fluence")),
)
def test_color_physical_units(color_system, source_unit, map_unit, label):
    color_system.system_data.units.source_units = source_unit
    color_system.tools.run_nsc_ray_trace(num_rays_per_source=50, rayfile=False)
    out = color_system.analyses.run_detector_viewer(data_type="irradiance")
    assert out.units_z == zmx.Unit(map_unit)
    assert out.zlabel.startswith(label)
    intensity = color_system.analyses.run_detector_viewer(data_type="intensity")
    assert intensity.units_z == zmx.Unit(f"{source_unit}/sr")
    assert intensity.units_x == zmx.Unit("degrees")


@pytest.mark.parametrize(
    ("fixture_name", "route", "expected_data"),
    (
        ("nsc_sys_for_analyses", "system", "irradiance"),
        ("color_system", "class", "irradiance"),
        ("polar_system", "generic", "intensity"),
    ),
)
def test_helper_defaults_override_saved_native_settings(
    nsc_sys_for_analyses, color_system, polar_system, fixture_name, route, expected_data, tmp_path, monkeypatch
):
    opsys = {
        "nsc_sys_for_analyses": nsc_sys_for_analyses,
        "color_system": color_system,
        "polar_system": polar_system,
    }[fixture_name]
    original_open = detector_module._open_detector_viewer
    captured = {}
    native = {}
    stale_export = tmp_path / "stale.png"

    def open_with_saved_settings(system, *, detector=None):
        viewer = original_open(system, detector=detector)
        viewer.settings(show_as="inverse grey scale", smoothing=2)
        viewer.TheSettings.Scale = type(viewer.TheSettings.Scale)(2)
        viewer.TheSettings.PlotScaleMinimum = 2.0
        viewer.TheSettings.PlotScaleMaximum = 4.0
        viewer.ray_filter = "H5"
        if isinstance(viewer, DetectorPolarViewerAnalysis):
            viewer.angle_list = (30, 60)
        else:
            viewer.data_type = "intensity"
            viewer.contrast = 1
            viewer.output_file = stale_export
            viewer.suppress_frame = True
        original_hook = viewer._pre_run_hook

        def capture_settings(**kwargs):
            original_hook(**kwargs)
            captured.update(viewer.settings_view.asdict())
            native.update(
                scale=int(viewer.TheSettings.Scale),
                plot_min=viewer.TheSettings.PlotScaleMinimum,
                plot_max=viewer.TheSettings.PlotScaleMaximum,
            )

        monkeypatch.setattr(viewer, "_pre_run_hook", capture_settings)
        return viewer

    monkeypatch.setattr(detector_module, "_open_detector_viewer", open_with_saved_settings)
    if route == "system":
        out = opsys.analyses.run_detector_viewer()
    elif route == "class":
        out = NscAnalyses.run_detector_viewer(opsys)
    else:
        out = opsys.analyses.run(zmx.AnalysisType.DetectorViewer)
    assert out.metadata.data_type == captured["data_type"] == expected_data
    assert captured["show_as"] == "false color"
    assert native["scale"] == 0
    assert captured["smoothing"] == 0
    assert native["plot_min"] == 2.0
    assert native["plot_max"] == 4.0
    assert {"scale", "plot_min", "plot_max"}.isdisjoint(captured)
    assert captured["zrd_file"] is None
    assert captured["ray_filter"] == ""
    if route == "generic":
        assert captured["angle_list"] == (0, 90)
        assert captured["normalize"] is False
    else:
        assert captured["contrast"] == 0
        assert captured["output_file"] is None
        assert captured["suppress_frame"] is False
    assert not stale_export.exists()


def test_helper_lookup_rejects_inapplicable_settings(color_system, polar_system):
    with pytest.raises(TypeError, match="angle_list is only supported"):
        color_system.analyses.run_detector_viewer(detector=5, angle_list=(0, 90))
    with pytest.raises(TypeError, match="Unsupported Polar"):
        polar_system.analyses.run_detector_viewer(detector=3, contrast=0)
    with pytest.raises(TypeError, match="normalize is only supported"):
        color_system.analyses.run_detector_viewer(detector=5, normalize=False)


def test_detector_overloads_typecheck(tmp_path):
    root = Path(__file__).resolve().parents[3]
    lines = [
        "from typing import assert_type",
        "from ansys.zemax.opticstudio.nsc_objects.detectors.rectangle import "
        "DetectorRectangleObject, DetectorColorObject",
        "from ansys.zemax.opticstudio.nsc_objects.detectors.polar import DetectorPolarObject",
        "from ansys.zemax.opticstudio.analyses.detector import "
        "DetectorRectangleViewerAnalysis, DetectorColorViewerAnalysis, DetectorPolarViewerAnalysis",
        "from ansys.zemax.opticstudio.analyses.ops.nsc import NscAnalyses, NscSystemAnalyses",
        "from ansys.zemax.opticstudio.results.outputs.analyses.detector import "
        "DetectorRectangleViewerOutput, DetectorColorViewerOutput, DetectorPolarViewerOutput",
        "from ansys.zemax.opticstudio.opsys import NscSystem",
        "def check(opsys: NscSystem, rect: DetectorRectangleObject, color: DetectorColorObject, "
        "polar: DetectorPolarObject) -> None:",
    ]
    for name, family in (("rect", "Rectangle"), ("color", "Color"), ("polar", "Polar")):
        lines.append(f"    {name}_viewer = Detector{family}ViewerAnalysis(opsys, detector={name})")
        lines.append(f"    assert_type({name}_viewer.detector, Detector{family}Object)")
        lines.append(f"    assert_type({name}_viewer.run(), Detector{family}ViewerOutput)")
        arguments = 'data_type="intensity", show_as="false color", smoothing=0, zrd_file="", ray_filter=""'
        arguments += (
            ", normalize=False, angle_list=(0, 90)"
            if family == "Polar"
            else (', contrast=0, output_file="", suppress_frame=False')
        )
        lines.extend(
            (
                f"    assert_type({name}_viewer.run({arguments}), Detector{family}ViewerOutput)",
                f"    {name}_viewer.settings({arguments})",
                f"    with {name}_viewer.temp_settings({arguments}):",
                "        pass",
            )
        )
        for owner in ("NscAnalyses", "NscSystemAnalyses(opsys)"):
            system_arg = "opsys, " if owner == "NscAnalyses" else ""
            lines.append(
                f"    assert_type({owner}.open_detector_viewer({system_arg}detector={name}), "
                f"Detector{family}ViewerAnalysis)"
            )
            lines.append(
                f"    assert_type({owner}.run_detector_viewer({system_arg}detector={name}), "
                f"Detector{family}ViewerOutput)"
            )
            lines.append(
                f"    assert_type({owner}.run_detector_viewer({system_arg}detector={name}, {arguments}), "
                f"Detector{family}ViewerOutput)"
            )
    lines.extend(
        (
            "    assert_type(NscSystemAnalyses(opsys).run_detector_viewer(detector=14), "
            "DetectorRectangleViewerOutput | DetectorColorViewerOutput | DetectorPolarViewerOutput)",
            '    phase = NscSystemAnalyses(opsys).run_detector_viewer(detector=rect, data_type="phase")',
            "    row = phase.z[0, :]",
            "    centroid = phase.centroid_x[0]",
            "    assert_type(phase.metadata.data_type, str)",
        )
    )
    errors_at = set()
    for arguments in (
        'detector=color, data_type="phase"',
        'detector=polar, data_type="irradiance"',
        'detector=rect, show_as="spectrum"',
        "detector=rect, angle_list=(0,90)",
        "detector=polar, contrast=1",
        "detector=rect, row_col=1",
        'detector=rect, scale="linear"',
        "detector=color, plot_min=0.0",
        "detector=polar, plot_max=0.0",
        "detector=rect, normalize=False",
    ):
        for owner in ("NscAnalyses", "NscSystemAnalyses(opsys)"):
            system_arg = "opsys, " if owner == "NscAnalyses" else ""
            errors_at.add(len(lines))
            lines.append(f"    {owner}.run_detector_viewer({system_arg}{arguments})")
    for call in (
        "DetectorColorViewerAnalysis(opsys, detector=rect)",
        'color_viewer.run(data_type="phase")',
        'polar_viewer.settings(data_type="irradiance")',
        'rect_viewer.temp_settings(show_as="spectrum")',
        'rect_viewer.run(scale="linear")',
        'polar_viewer.settings(scale="normalized")',
        "color_viewer.temp_settings(plot_min=0.0)",
    ):
        errors_at.add(len(lines))
        lines.append(f"    {call}")
    fixture = tmp_path / "detector_calls.py"
    fixture.write_text("\n".join(lines) + "\n", encoding="utf-8")
    config = tmp_path / "pyrightconfig.json"
    config.write_text(
        json.dumps(
            {
                "include": [str(fixture)],
                "extraPaths": [str(root / "src")],
                "pythonVersion": "3.12",
                "typeCheckingMode": "standard",
            }
        ),
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "pyright", "--pythonpath", sys.executable, "--project", str(config), "--outputjson"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=root,
        timeout=180,
    )
    assert result.returncode in (0, 1), result.stderr
    report = json.loads(result.stdout)
    errors = [item for item in report["generalDiagnostics"] if item["severity"] == "error"]
    assert all(Path(item["file"]) == fixture for item in errors), errors
    assert {item["range"]["start"]["line"] for item in errors} == errors_at, errors
    assert report["summary"]["warningCount"] == 0
