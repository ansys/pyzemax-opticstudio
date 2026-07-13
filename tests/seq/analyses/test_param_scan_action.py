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

"""Test parameter scan action with analysis execution."""

import logging

from PIL import Image
import numpy as np
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.results.solution import AnalysisParamScanSolution

from ...utils import assert_max_log_level


@pytest.fixture(scope="module")
def double_gauss_sys(zos_conn):
    yield zos_conn.load_seq_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")


@pytest.mark.parametrize(
    "analysis_name",
    (
        "opd_fan",
        "pupil_aberration_fan",
        "ray_fan",
        "longitudinal_aberration",
        "lateral_color",
        "field_curvature_and_distortion",
        "chromatic_focal_shift",
        "fft_mtf",
        "huygens_mtf",
        "huygens_tfm",
        "geometric_mtf",
        "geometric_tfm",
        "rms_field",
        "rms_focus",
        "rms_wavelength",
    ),
)
@pytest.mark.parametrize("ext", (".png",))
def test_param_scan_action_generate_plot_image(double_gauss_sys, analysis_name, ext, tmp_path, caplog):
    import matplotlib.pyplot as plt

    opsys = double_gauss_sys

    N = 51
    with getattr(opsys.analyses, f"open_{analysis_name}")() as an:
        out = zmx.parameter.actions.scan_param_delta_analysis(
            an,
            opsys.front_surface.radius,
            "100 um",
            num=N,
            show_progress=False,
        )

        assert isinstance(out, AnalysisParamScanSolution)
        assert len(out.outputs) == N

        tpath = (tmp_path / f"{analysis_name}_scan{ext}").with_suffix(ext)
        backend = plt.get_backend()
        if "tk" in backend.lower():
            import tkinter

            try:
                out.save_plot(tpath)
                assert tpath.is_file()
            except tkinter.TclError:
                # Sometimes tests which use this function fail spuriously with
                # this error, so we just skip in that case.
                pass
        else:
            out.save_plot(tpath)
            assert tpath.is_file()

    assert_max_log_level(caplog.records, logging.WARNING)


@pytest.mark.parametrize(
    "analysis_name_settings",
    (
        "wavefront_map",
        "fft_psf",
        "huygens_psf",
        ("surface_sag", {"surf": 1}),
        "rms_field_map",
    ),
)
def test_param_scan_action_generate_pvplot_gif(double_gauss_sys, analysis_name_settings, tmp_path, caplog):
    opsys = double_gauss_sys

    try:
        analysis_name, settings = analysis_name_settings
    except ValueError:
        analysis_name = analysis_name_settings
        settings = {}

    N = 11
    with getattr(opsys.analyses, f"open_{analysis_name}")() as an:
        an.settings(**settings)
        out = zmx.parameter.actions.scan_param_delta_analysis(
            an,
            opsys.front_surface.radius,
            "100 um",
            num=N,
            show_progress=False,
        )

        assert isinstance(out, AnalysisParamScanSolution)
        assert len(out.outputs) == N

        tpath = tmp_path / f"{analysis_name}_scan.gif"
        assert out.pvgif(tpath, show=False) == tpath
        assert tpath.is_file()

        # Verify each frame of the gif is different from the previous one (to
        # ensure that the pvgif method is actually generating a multi-frame
        # gif corresponding to the parameter scan)

        with Image.open(tpath) as img:
            n_frames = getattr(img, "n_frames", 1)
            assert n_frames == N, f"Expected {N} frames, got {n_frames}"

            prev_frame = None
            for i in range(n_frames):
                img.seek(i)
                current_frame = np.array(img.convert("RGBA"))
                if prev_frame is not None:
                    assert not np.array_equal(current_frame, prev_frame), f"Frame {i} is identical to frame {i - 1}"
                prev_frame = current_frame

    assert_max_log_level(caplog.records, logging.INFO)
