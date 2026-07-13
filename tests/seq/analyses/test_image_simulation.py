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

"""Test Image Simulation analysis support."""

import logging

import numpy as np
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.analyses._mapper import _get_analysis_cls_from_type
from ansys.zemax.opticstudio.analyses.image_simulation import ImageSimulationAnalysis
from ansys.zemax.opticstudio.analyses.ops.base import Analyses
from ansys.zemax.opticstudio.results.outputs.analyses.image_simulation import (
    ImageSimulationOutput,
)

from ...utils import assert_max_log_level


def test_image_simulation_registered_as_specialized_analysis():
    assert _get_analysis_cls_from_type(zmx.AnalysisType.ImageSimulation) is ImageSimulationAnalysis
    assert Analyses._Analyses__specialized[
        zmx.AnalysisType.ImageSimulation
    ] == (  # pyright: ignore[reportAttributeAccessIssue]
        "image_simulation.ImageSimulationAnalysis",
        "image_simulation",
    )


def test_verify_image_simulation_default_settings(seq_sys_for_slow_analyses, caplog):
    opsys = seq_sys_for_slow_analyses

    with opsys.analyses.open_image_simulation() as an:
        assert an.is_open

        assert an.input_file == "GRID_OF_LINES.BMP"
        assert "GRID_OF_LINES.BMP" in [f.name for f in an.available_input_files]
        assert an.wavelength == "rgb"
        assert an.field == opsys.get_field(1)
        assert np.isfinite(an.field_height.m)
        assert an.field_height.units == opsys.fields.units
        assert an.flip_source == "none"
        assert an.rotation_source == 0
        assert an.oversampling == "none"
        assert an.guard_band == "none"
        assert an.pupil_sampling == "32x32"
        assert an.image_sampling == "32x32"
        assert an.aberrations == "geometric"
        assert an.psf_x_points == 3
        assert an.psf_y_points == 3
        assert not an.use_polarization
        assert an.apply_fixed_apertures
        assert an.use_relative_illumination
        assert an.reference == "chief_ray"
        assert an.flip_image == "none"
        assert an.pixel_size == 0
        assert an.xpixels == 0
        assert an.ypixels == 0
        assert not an.suppress_frame
        assert an.output_file.suffix == ".png"

    assert not an.is_open
    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {
            "wavelength": 1,
            "flip_source": "left_right",
            "rotation_source": 90,
            "oversampling": "2x",
            "guard_band": "2x",
            "reference": "centroid",
            "flip_image": "top_bottom",
            "suppress_frame": True,
        },
        {
            "wavelength": "123",
            "pupil_sampling": "64x64",
            "image_sampling": "64x64",
            "aberrations": "diffraction",
            "psf_x_points": 5,
            "psf_y_points": 5,
            "use_polarization": True,
            "apply_fixed_apertures": False,
            "use_relative_illumination": False,
            "output_file": "image_simulation_output.png",
        },
    ),
)
def test_exec_image_simulation(seq_sys_for_slow_analyses, tmp_path, settings, caplog):
    opsys = seq_sys_for_slow_analyses

    if outfile := settings.get("output_file"):
        settings["output_file"] = tmp_path / outfile

    out = opsys.analyses.run_image_simulation(**settings)

    assert isinstance(out, ImageSimulationOutput)
    assert out.image_file == settings.get("output_file")
    if "output_file" in settings:
        assert out.image_file is not None
        assert out.image_file.is_file()
    image_data = out.image_data
    assert isinstance(image_data, np.ndarray)
    assert image_data.dtype == np.uint8
    assert image_data.size > 0
    assert image_data.shape == out.metadata.image_shape

    assert_max_log_level(caplog.records, logging.INFO)
