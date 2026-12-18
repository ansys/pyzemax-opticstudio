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

"""Test the live animation of analysis results over a parameter scan."""

import gc
import hashlib
import logging
import weakref

from PIL import Image
import numpy as np
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.results.outputs import Output
from ansys.zemax.opticstudio.results.outputs.analyses.generic import AnalysisOutput
from ansys.zemax.opticstudio.results.outputs.analyses.spot import StandardSpotOutput

from ...utils import assert_max_log_level

pytest.importorskip("matplotlib")

import matplotlib  # noqa: E402


@pytest.fixture(scope="module")
def double_gauss_sys(zos_conn):
    yield zos_conn.load_seq_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")


@pytest.fixture
def plt():
    """Provide pyplot, using the non-interactive Agg backend for the duration of a test."""
    import matplotlib.pyplot as plt

    original_backend = matplotlib.get_backend()
    plt.switch_backend("agg")
    yield plt
    plt.close("all")
    plt.switch_backend(original_backend)


@pytest.fixture
def spy_outputs(monkeypatch):
    """Record the outputs drawn by the animation, without keeping them alive."""

    class Spy:
        refs: list[weakref.ref] = []
        metadata: list = []

    original_hook = AnalysisOutput._animate_scan_hook

    def _hook(self, fig, **plot_kwargs):
        Spy.refs.append(weakref.ref(self))
        Spy.metadata.append(self.metadata)
        return original_hook(self, fig, **plot_kwargs)

    Spy.refs, Spy.metadata = [], []
    monkeypatch.setattr(AnalysisOutput, "_animate_scan_hook", _hook)
    return Spy


@pytest.fixture
def count_runs(monkeypatch):
    """Provide a function which counts the number of times an analysis is run."""

    def _count(analysis):
        runs = []
        original_run = type(analysis).run

        def _run(self, *args, **kwargs):
            runs.append(1)
            return original_run(self, *args, **kwargs)

        monkeypatch.setattr(type(analysis), "run", _run)
        return runs

    return _count


def _record_frames(fig):
    """Record the state of ``fig`` each time it is refreshed, i.e. after each frame is drawn."""
    frames = []
    flush_events = fig.canvas.flush_events

    def _flush_events():
        frames.append(
            {
                "label": next(t.get_text() for t in fig.texts if " = " in t.get_text()),
                "num_axes": len(fig.axes),
                "num_legends": len(fig.legends),
                "pixels": hashlib.md5(fig.canvas.buffer_rgba().tobytes()).hexdigest(),
            }
        )
        flush_events()

    fig.canvas.flush_events = _flush_events
    return frames


def _close_figure_on_nth_update(fig, plt, n):
    """Mimic the user closing the window of ``fig`` once it has been updated ``n`` times."""
    num_updates = []
    flush_events = fig.canvas.flush_events

    def _flush_events():
        num_updates.append(1)
        flush_events()
        if len(num_updates) == n:
            plt.close(fig)

    fig.canvas.flush_events = _flush_events
    return num_updates


def _expected_labels(param, start, stop, num, initial_value=None):
    """Make the expected corner labels; ``initial_value`` is only given for delta scans, which also show the offset."""
    values = zmx.Quantity(np.linspace(start.m, stop.m, num), start.u)
    if initial_value is None:
        return [f"{param.name} = {x:.5g~P}" for x in values]
    return [f"{param.name} = {x:.5g~P}\nΔ{param.name} = {(x - initial_value):.5g~#P}" for x in values]


def _read_gif_frames(path):
    with Image.open(path) as img:
        assert img.format == "GIF"
        frames = []
        for i in range(getattr(img, "n_frames", 1)):
            img.seek(i)
            frames.append(np.array(img.convert("RGB")))
    return frames


def _read_gif_durations_ms(path):
    with Image.open(path) as img:
        durations = []
        for i in range(getattr(img, "n_frames", 1)):
            img.seek(i)
            durations.append(img.info["duration"])
    return durations


def _assert_frames_all_differ(frames):
    for prev, current in zip(frames[:-1], frames[1:]):
        assert not np.array_equal(prev, current)


@pytest.mark.parametrize(
    ("analysis_name", "settings"),
    (
        ("standard_spot", {}),  # scatter plots in multiple subplots
        ("seidel_coefficients", {}),  # bar chart
        ("rms_field", {}),  # line plot
        ("ray_fan", {}),  # includes a figure-level legend
        ("field_curvature_and_distortion", {}),  # subplots with a shared axis
        ("wavefront_map", {}),  # 2D map with a colorbar
        ("surface_sag", {"surf": 1}),  # 2D map with a colorbar
        ("single_ray_trace", {"use_global": True}),  # 3D axes
    ),
)
def test_animate_analysis_scan(double_gauss_sys, plt, spy_outputs, analysis_name, settings, caplog):
    opsys = double_gauss_sys
    param = opsys.front_surface.radius
    initial_value = param.value
    start = initial_value - zmx.Quantity(0.5, "mm")
    stop = initial_value + zmx.Quantity(0.5, "mm")

    N = 4
    fig = plt.figure(layout="constrained")
    frames = _record_frames(fig)
    with getattr(opsys.analyses, f"open_{analysis_name}")() as an:
        an.settings(**settings)
        out = zmx.parameter.actions.animate_analysis_scan(
            an,
            param,
            start,
            stop,
            num=N,
            fig=fig,
            pause=0,
            block=False,
        )

    assert out is None
    assert pytest.approx(param.value.m, abs=1e-9) == initial_value.m

    assert len(frames) == N
    assert [f["label"] for f in frames] == _expected_labels(param, start, stop, N)
    assert all(f["num_axes"] > 0 for f in frames)
    assert len({(f["num_axes"], f["num_legends"]) for f in frames}) == 1  # nothing accumulates between frames
    assert len({f["pixels"] for f in frames}) == N  # the animation is actually changing
    assert plt.get_fignums() == [fig.number]

    # The results of the scan must not be kept alive after they have been drawn
    gc.collect()
    assert len(spy_outputs.refs) == N
    assert all(ref() is None for ref in spy_outputs.refs)

    assert_max_log_level(caplog.records, logging.WARNING)


def test_animate_analysis_scan_creates_figure(double_gauss_sys, plt):
    opsys = double_gauss_sys
    param = opsys.front_surface.radius

    with opsys.analyses.open_rms_field() as an:
        zmx.parameter.actions.animate_analysis_scan(an, param, "50 mm", "55 mm", num=3, pause=0, block=False)

    (fig_num,) = plt.get_fignums()
    fig = plt.figure(fig_num)
    assert any(t.get_text() == f"{param.name} = 55 mm" for t in fig.texts)
    assert len(fig.axes) == 1


@pytest.mark.parametrize(
    ("a", "b", "expected_start", "expected_stop"),
    (
        ("1 mm", None, -1.0, 1.0),  # symmetric
        ("1 mm", "2 mm", -1.0, 2.0),  # asymmetric
        (0.5, 0.25, -0.5, 0.25),  # unitless values are in the units of the parameter
    ),
)
def test_animate_analysis_scan_delta(double_gauss_sys, plt, spy_outputs, a, b, expected_start, expected_stop):
    opsys = double_gauss_sys
    param = opsys.front_surface.radius
    initial_value = param.value
    start = initial_value + zmx.Quantity(expected_start, "mm")
    stop = initial_value + zmx.Quantity(expected_stop, "mm")

    N = 5
    fig = plt.figure(layout="constrained")
    frames = _record_frames(fig)
    with opsys.analyses.open_rms_field() as an:
        out = zmx.parameter.actions.animate_analysis_scan_delta(an, param, a, b, num=N, fig=fig, pause=0, block=False)

    assert out is None
    assert pytest.approx(param.value.m, abs=1e-9) == initial_value.m
    assert [f["label"] for f in frames] == _expected_labels(param, start, stop, N, initial_value=initial_value)

    gc.collect()
    assert len(spy_outputs.refs) == N
    assert all(ref() is None for ref in spy_outputs.refs)


def test_animate_analysis_scan_delta_default_number_of_steps(double_gauss_sys, plt, count_runs):
    opsys = double_gauss_sys
    param = opsys.front_surface.radius

    with opsys.analyses.open_rms_field() as an:
        runs = count_runs(an)
        zmx.parameter.actions.animate_analysis_scan_delta(an, param, "10 um", pause=0, block=False)

    assert len(runs) == 51


def test_animate_analysis_scan_forwards_arguments(double_gauss_sys, plt, spy_outputs):
    opsys = double_gauss_sys
    param = opsys.front_surface.radius

    fig = plt.figure(layout="constrained")
    with opsys.analyses.open_seidel_coefficients() as an:
        an.settings(wave=1)
        zmx.parameter.actions.animate_analysis_scan(
            an,
            param,
            "50 mm",
            "55 mm",
            num=2,
            fig=fig,
            pause=0,
            block=False,
            plot_kwargs={"plot_type": "seidel-waves"},  # forwarded to the plot method
            wave=2,  # forwarded to the analysis run method
        )
        assert an.wave == opsys.get_wavelength(1)  # run-time settings do not persist

    assert fig.axes[0].get_ylabel() == "Coefficient [waves]"
    assert all(meta.wavelength == opsys.get_wavelength(2).getdata() for meta in spy_outputs.metadata)


def test_animate_analysis_scan_without_plotting_raises(double_gauss_sys, plt, monkeypatch):
    opsys = double_gauss_sys
    param = opsys.front_surface.radius
    initial_value = param.value
    monkeypatch.setattr(StandardSpotOutput, "plot", Output.plot)

    with opsys.analyses.open_standard_spot() as an:
        with pytest.raises(NotImplementedError, match="StandardSpotOutput"):
            zmx.parameter.actions.animate_analysis_scan(an, param, "50 mm", "55 mm", num=3, pause=0, block=False)

    assert pytest.approx(param.value.m, abs=1e-9) == initial_value.m
    assert plt.get_fignums() == []  # the figure created for the animation is closed


def test_animate_analysis_scan_raises_if_plotting_fails(double_gauss_sys, plt, monkeypatch, count_runs):
    opsys = double_gauss_sys
    param = opsys.front_surface.radius
    initial_value = param.value

    def _fail(self, *args, **kwargs):
        raise RuntimeError("cannot plot this")

    monkeypatch.setattr(StandardSpotOutput, "plot", _fail)

    with opsys.analyses.open_standard_spot() as an:
        runs = count_runs(an)
        with pytest.raises(RuntimeError, match="cannot plot this"):
            zmx.parameter.actions.animate_analysis_scan(an, param, "50 mm", "55 mm", num=3, pause=0, block=False)

    assert len(runs) == 1  # the scan is ended by the error
    assert pytest.approx(param.value.m, abs=1e-9) == initial_value.m
    assert plt.get_fignums() == []  # the figure created for the animation is closed, as nothing was drawn on it


def test_animate_analysis_scan_ends_early_if_figure_is_closed(double_gauss_sys, plt, count_runs):
    opsys = double_gauss_sys
    param = opsys.front_surface.radius
    initial_value = param.value

    fig = plt.figure(layout="constrained")
    updates = _close_figure_on_nth_update(fig, plt, 2)
    with opsys.analyses.open_rms_field() as an:
        runs = count_runs(an)
        zmx.parameter.actions.animate_analysis_scan(an, param, "50 mm", "55 mm", num=5, fig=fig, pause=0, block=False)

    assert len(updates) == 2
    assert len(runs) == 2  # no more analyses are run once there is nothing to show the results on
    assert pytest.approx(param.value.m, abs=1e-9) == initial_value.m


@pytest.mark.parametrize("analysis_name", ("rms_field", "seidel_coefficients"))
@pytest.mark.parametrize("delta", (False, True))
def test_animate_analysis_scan_saves_gif(double_gauss_sys, plt, tmp_path, analysis_name, delta):
    opsys = double_gauss_sys
    param = opsys.front_surface.radius
    initial_value = param.value

    N = 4
    gif = tmp_path / "scan.gif"
    with getattr(opsys.analyses, f"open_{analysis_name}")() as an:
        if delta:
            zmx.parameter.actions.animate_analysis_scan_delta(
                an, param, "0.5 mm", num=N, pause=0, block=False, save_gif=gif
            )
        else:
            zmx.parameter.actions.animate_analysis_scan(
                an, param, "50 mm", "55 mm", num=N, pause=0, block=False, save_gif=gif
            )

    assert pytest.approx(param.value.m, abs=1e-9) == initial_value.m
    assert gif.is_file()
    frames = _read_gif_frames(gif)
    assert len(frames) == N
    assert len({f.shape for f in frames}) == 1
    _assert_frames_all_differ(frames)
    with Image.open(gif) as img:
        assert img.info["loop"] == 0  # loops forever
    assert _read_gif_durations_ms(gif) == [100] * N  # the default frame time


@pytest.mark.parametrize("delta", (False, True))
def test_animate_analysis_scan_saves_gif_with_frame_time(double_gauss_sys, plt, tmp_path, delta):
    opsys = double_gauss_sys
    param = opsys.front_surface.radius

    N = 3
    gif = tmp_path / "scan.gif"
    with opsys.analyses.open_rms_field() as an:
        if delta:
            zmx.parameter.actions.animate_analysis_scan_delta(
                an, param, "0.5 mm", num=N, pause=0, block=False, save_gif=gif, gif_frame_time=0.25
            )
        else:
            zmx.parameter.actions.animate_analysis_scan(
                an, param, "50 mm", "55 mm", num=N, pause=0, block=False, save_gif=gif, gif_frame_time=0.25
            )

    assert _read_gif_durations_ms(gif) == [250] * N


def test_animate_analysis_scan_saves_gif_with_frame_time_and_generated_name(
    double_gauss_sys, plt, tmp_path, monkeypatch
):
    opsys = double_gauss_sys
    param = opsys.front_surface.radius
    monkeypatch.chdir(tmp_path)

    with opsys.analyses.open_rms_field() as an:
        zmx.parameter.actions.animate_analysis_scan(
            an, param, "50 mm", "55 mm", num=2, pause=0, block=False, save_gif=True, gif_frame_time=0.5
        )

    (gif,) = tmp_path.iterdir()
    assert _read_gif_durations_ms(gif) == [500, 500]


@pytest.mark.parametrize(
    ("run_name", "expected_name"),
    (
        (None, None),  # defaults to the name of the analysis
        ("My scan", "My scan"),  # the name given to the results of each run
        ("Run #1/final", "Run _1_final"),  # characters which are not valid in file names are replaced
    ),
)
def test_animate_analysis_scan_saves_gif_with_generated_name(
    double_gauss_sys, plt, tmp_path, monkeypatch, run_name, expected_name
):
    opsys = double_gauss_sys
    param = opsys.front_surface.radius
    monkeypatch.chdir(tmp_path)

    run_kwargs = {} if run_name is None else {"name": run_name}  # forwarded to the run method of the analysis
    with opsys.analyses.open_rms_field() as an:
        analysis_name = an.name
        zmx.parameter.actions.animate_analysis_scan(
            an, param, "50 mm", "55 mm", num=3, pause=0, block=False, save_gif=True, **run_kwargs
        )

    (gif,) = tmp_path.iterdir()
    assert gif.suffix == ".gif"
    assert gif.stem == f"{expected_name or analysis_name} across {param.name}"
    assert len(_read_gif_frames(gif)) == 3


def test_animate_analysis_scan_adds_missing_gif_extension(double_gauss_sys, plt, tmp_path):
    opsys = double_gauss_sys
    param = opsys.front_surface.radius

    with opsys.analyses.open_rms_field() as an:
        zmx.parameter.actions.animate_analysis_scan(
            an, param, "50 mm", "55 mm", num=2, pause=0, block=False, save_gif=str(tmp_path / "anim")
        )

    assert [p.name for p in tmp_path.iterdir()] == ["anim.gif"]


@pytest.mark.parametrize("save_gif", (False, None))
def test_animate_analysis_scan_does_not_save_gif_by_default(double_gauss_sys, plt, tmp_path, monkeypatch, save_gif):
    opsys = double_gauss_sys
    param = opsys.front_surface.radius
    monkeypatch.chdir(tmp_path)

    with opsys.analyses.open_rms_field() as an:
        zmx.parameter.actions.animate_analysis_scan(
            an, param, "50 mm", "55 mm", num=2, pause=0, block=False, save_gif=save_gif
        )

    assert list(tmp_path.iterdir()) == []


def test_animate_analysis_scan_saves_partial_gif_if_figure_is_closed(double_gauss_sys, plt, tmp_path):
    opsys = double_gauss_sys
    param = opsys.front_surface.radius

    fig = plt.figure(layout="constrained")
    updates = _close_figure_on_nth_update(fig, plt, 2)
    gif = tmp_path / "scan.gif"
    with opsys.analyses.open_rms_field() as an:
        zmx.parameter.actions.animate_analysis_scan(
            an, param, "50 mm", "55 mm", num=5, fig=fig, pause=0, block=False, save_gif=gif
        )

    assert len(updates) == 2
    assert len(_read_gif_frames(gif)) == 2  # the frames drawn before the figure was closed are saved


def test_animate_analysis_scan_invalid_arguments(double_gauss_sys, plt, tmp_path):
    opsys = double_gauss_sys
    param = opsys.front_surface.radius

    with opsys.analyses.open_rms_field() as an:
        with pytest.raises(ValueError, match="num"):
            zmx.parameter.actions.animate_analysis_scan(an, param, "50 mm", "55 mm", num=0, block=False)
        with pytest.raises(TypeError, match="NumericParameter"):
            zmx.parameter.actions.animate_analysis_scan(
                an, opsys.front_surface.material, "50 mm", "55 mm", num=3, block=False
            )
        with pytest.raises(TypeError, match="NumericParameter"):
            zmx.parameter.actions.animate_analysis_scan_delta(
                an, opsys.front_surface.material, "1 mm", num=3, block=False
            )
        with pytest.raises(TypeError, match="save_gif"):
            zmx.parameter.actions.animate_analysis_scan(
                an, param, "50 mm", "55 mm", num=3, block=False, save_gif=3  # type: ignore[arg-type]
            )
        with pytest.raises(ValueError, match=r"\.gif"):
            zmx.parameter.actions.animate_analysis_scan(
                an, param, "50 mm", "55 mm", num=3, block=False, save_gif=tmp_path / "anim.png"
            )
        with pytest.raises(ValueError, match="directory"):
            zmx.parameter.actions.animate_analysis_scan(
                an, param, "50 mm", "55 mm", num=3, block=False, save_gif=tmp_path
            )
        with pytest.raises(FileNotFoundError, match="does not exist"):
            zmx.parameter.actions.animate_analysis_scan(
                an, param, "50 mm", "55 mm", num=3, block=False, save_gif=tmp_path / "missing" / "anim.gif"
            )
        for gif_frame_time, error in ((0, ValueError), (-1, ValueError), ("0.1", TypeError), (True, TypeError)):
            with pytest.raises(error, match="gif_frame_time"):
                zmx.parameter.actions.animate_analysis_scan(
                    an, param, "50 mm", "55 mm", num=3, block=False, gif_frame_time=gif_frame_time  # type: ignore
                )
            with pytest.raises(error, match="gif_frame_time"):
                zmx.parameter.actions.animate_analysis_scan_delta(
                    an, param, "1 mm", num=3, block=False, gif_frame_time=gif_frame_time  # type: ignore
                )
    with pytest.raises(TypeError, match="open Analysis"):
        zmx.parameter.actions.animate_analysis_scan(an, param, "50 mm", "55 mm", num=3, block=False)

    assert plt.get_fignums() == []
    assert list(tmp_path.iterdir()) == []
