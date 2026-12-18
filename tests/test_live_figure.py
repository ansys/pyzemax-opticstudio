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

"""Test the live updating of matplotlib figures."""

import pytest

pytest.importorskip("matplotlib")

from PIL import Image  # noqa: E402
import matplotlib  # noqa: E402

from ansys.zemax.opticstudio.utilities.plotting import LiveFigure  # noqa: E402


@pytest.fixture
def plt():
    """Provide pyplot, using the non-interactive Agg backend for the duration of a test."""
    import matplotlib.pyplot as plt

    original_backend = matplotlib.get_backend()
    plt.switch_backend("agg")
    yield plt
    plt.close("all")
    plt.switch_backend(original_backend)


def _label_texts(fig, live):
    return [t.get_text() for t in fig.texts if t is live._label]


def _label_and_header(live):
    assert live._label is not None
    assert live._header is not None
    return live._label, live._header


def test_frames_replace_each_other(plt):
    live = LiveFigure(pause=0)
    fig = live.fig

    def draw(fig):
        ax = fig.add_subplot()
        ax.plot([0, 1], [0, 1])
        fig.legend(handles=ax.lines, labels=["data"])
        fig.text(0.5, 0.5, "frame text")

    for i in range(3):
        live.draw_frame(draw, label=f"x = {i}", header="Header")

    assert len(fig.axes) == 1
    assert len(fig.legends) == 1
    assert [t.get_text() for t in fig.texts if t.get_text() == "frame text"] == ["frame text"]
    assert _label_texts(fig, live) == ["x = 2"]
    assert fig.get_suptitle() == "Header"
    assert len(fig.images) == 1  # the logo is retained
    assert plt.get_fignums() == [fig.number]


def test_figure_size_only_changes_on_first_frame(plt):
    live = LiveFigure(pause=0)
    fig = live.fig
    w, h = fig.get_size_inches()

    def draw(fig):
        width, height = fig.get_size_inches()
        fig.set_size_inches(2 * width, 2 * height)
        fig.add_subplot()

    live.draw_frame(draw, label="x")
    assert tuple(fig.get_size_inches()) == pytest.approx((2 * w, 2 * h))

    fig.set_size_inches(5, 4)  # simulate the user resizing the window
    live.draw_frame(draw, label="x")
    live.draw_frame(draw, label="x")
    assert tuple(fig.get_size_inches()) == pytest.approx((5, 4))
    assert "set_size_inches" not in vars(fig)  # the lock must not outlive the frame


def test_header_is_moved_clear_of_label(plt):
    live = LiveFigure(pause=0)
    fig = live.fig
    fig.set_size_inches(8, 3)

    live.draw_frame(
        lambda fig: fig.add_subplot(),
        label="A parameter name = 123.456 mm",
        header="A header which is wide enough to collide with the label",
    )

    label, header = _label_and_header(live)
    label_box = label.get_window_extent()
    header_box = header.get_window_extent()
    assert header.get_position()[0] > 0.5
    assert header_box.x0 >= label_box.x1
    assert header_box.x1 <= fig.bbox.width


def test_header_stays_centered_if_there_is_room(plt):
    live = LiveFigure(pause=0)
    live.fig.set_size_inches(12, 3)

    live.draw_frame(lambda fig: fig.add_subplot(), label="x = 1", header="Header")

    _, header = _label_and_header(live)
    assert header.get_position()[0] == pytest.approx(0.5)


def test_closing_the_figure_stops_the_updates(plt):
    live = LiveFigure(pause=0)
    calls = []

    live.draw_frame(lambda fig: calls.append(1), label="x")
    plt.close(live.fig)
    live.draw_frame(lambda fig: calls.append(1), label="x")
    live.draw_frame(lambda fig: calls.append(1), label="x")

    assert len(calls) == 1
    assert not live.is_active


def test_close_closes_the_figure(plt):
    live = LiveFigure(pause=0)

    live.close()

    assert plt.get_fignums() == []
    assert not live.is_active


def test_closed_live_figure_is_not_updated(plt):
    live = LiveFigure(pause=0)
    live.close()
    calls = []

    live.draw_frame(lambda fig: calls.append(1), label="x")

    assert calls == []


def test_finish_closes_figure_which_was_never_drawn_on(plt):
    live = LiveFigure(pause=0)

    live.finish()

    assert plt.get_fignums() == []


def test_finish_keeps_figure_which_was_drawn_on(plt):
    live = LiveFigure(pause=0)
    live.draw_frame(lambda fig: fig.add_subplot(), label="x")

    live.finish()

    assert plt.get_fignums() == [live.fig.number]


def test_finish_keeps_given_figure_which_was_never_drawn_on(plt):
    fig = plt.figure()
    live = LiveFigure(fig, pause=0)

    live.finish()

    assert plt.get_fignums() == [fig.number]


def test_existing_figure_is_used(plt):
    fig = plt.figure()

    live = LiveFigure(fig, pause=0)

    assert live.fig is fig
    assert plt.get_fignums() == [fig.number]


def test_invalid_figure_raises(plt):
    with pytest.raises(TypeError, match="Figure"):
        LiveFigure("not a figure")  # type: ignore[arg-type]


def _draw_line(slope):
    return lambda fig: fig.add_subplot().plot([0, 1], [0, slope])


def _gif_frame_count(path):
    with Image.open(path) as img:
        assert img.format == "GIF"
        assert img.info["loop"] == 0
        return getattr(img, "n_frames", 1)


def _gif_frame_durations_ms(path):
    with Image.open(path) as img:
        durations = []
        for i in range(getattr(img, "n_frames", 1)):
            img.seek(i)
            durations.append(img.info["duration"])
    return durations


def _record_gif(plt, path, num_frames=3, **kwargs):
    live = LiveFigure(pause=0, gif=path, **kwargs)
    for i in range(1, num_frames + 1):
        live.draw_frame(_draw_line(i), label=f"slope = {i}")
    live.finish()


def test_gif_frame_time_defaults_to_a_tenth_of_a_second(plt, tmp_path):
    gif = tmp_path / "live.gif"

    _record_gif(plt, gif)

    assert _gif_frame_durations_ms(gif) == [100, 100, 100]


@pytest.mark.parametrize(
    ("frame_time", "expected_ms"),
    (
        (0.05, 50),
        (0.5, 500),
        (2, 2000),  # integers are accepted
        (0.123, 120),  # rounded to the 10 ms resolution of the GIF format
        (0.004, 10),  # but never to zero, which viewers would play at an arbitrary speed
    ),
)
def test_gif_frame_time_is_configurable(plt, tmp_path, frame_time, expected_ms):
    gif = tmp_path / "live.gif"

    _record_gif(plt, gif, gif_frame_time=frame_time)

    assert _gif_frame_durations_ms(gif) == [expected_ms] * 3


@pytest.mark.parametrize(
    ("frame_time", "error"),
    (
        (0, ValueError),
        (-0.1, ValueError),
        (float("nan"), ValueError),
        (float("inf"), ValueError),
        ("0.1", TypeError),
        (True, TypeError),
        (None, TypeError),
    ),
)
def test_invalid_gif_frame_time_raises(plt, tmp_path, frame_time, error):
    with pytest.raises(error, match="gif_frame_time"):
        LiveFigure(pause=0, gif=tmp_path / "live.gif", gif_frame_time=frame_time)

    assert plt.get_fignums() == []  # no figure is left open


def test_frames_are_recorded_to_gif(plt, tmp_path):
    gif = tmp_path / "live.gif"
    live = LiveFigure(pause=0, gif=gif)

    for i in range(1, 4):
        live.draw_frame(_draw_line(i), label=f"slope = {i}")
    assert not gif.exists()  # the file is only written once the animation is finished

    live.finish()

    assert _gif_frame_count(gif) == 3


def test_closing_the_figure_stops_recording(plt, tmp_path):
    gif = tmp_path / "live.gif"
    live = LiveFigure(pause=0, gif=gif)

    live.draw_frame(_draw_line(1), label="slope = 1")
    live.draw_frame(_draw_line(2), label="slope = 2")
    plt.close(live.fig)
    live.draw_frame(_draw_line(3), label="slope = 3")
    live.finish(block=True)  # must not wait on the closed window

    assert not live.is_active
    assert _gif_frame_count(gif) == 2  # frames recorded before the figure was closed are kept


def test_gif_is_not_saved_without_frames(plt, tmp_path, caplog):
    gif = tmp_path / "live.gif"
    live = LiveFigure(pause=0, gif=gif)

    live.finish()

    assert not gif.exists()
    assert any("No frames were recorded" in r.getMessage() for r in caplog.records)


def test_no_gif_is_saved_by_default(plt, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    live = LiveFigure(pause=0)

    live.draw_frame(_draw_line(1), label="slope = 1")
    live.finish()

    assert list(tmp_path.iterdir()) == []
