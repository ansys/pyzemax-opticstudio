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

"""Test NSC spot analysis."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.analyses._mapper import _get_analysis_cls_from_type
from ansys.zemax.opticstudio.analyses.nscspot import (
    NscSpotAnalysis,
    _validate_pattern,
    _validate_refer_to,
)

from ...utils import assert_max_log_level


@pytest.fixture(scope="module")
def nsc_sys_for_nsc_spot(zos_conn):
    zos_conn.load_sample("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx")
    opsys: zmx.typing.NscSystem = zos_conn.primary_system

    try:
        opsys.tools.run_sequence_generator(
            mode="straight-through-paths",
            clear_existing=True,
            enable_auto_grouping=False,
            add_to_group=None,
        )
    except Exception as ex:
        pytest.skip(f"Sequence selector tool unavailable in this environment: {ex}")

    if len(opsys.sequences) == 0:
        pytest.skip("No sequences were generated in this sample system")

    yield opsys


def test_nsc_spot_is_registered_for_dispatch():
    assert _get_analysis_cls_from_type(zmx.AnalysisType.NSCSpotStandardNative) is NscSpotAnalysis
    assert hasattr(zmx.analyses.NscAnalyses, "open_nsc_spot")
    assert hasattr(zmx.analyses.NscAnalyses, "run_nsc_spot")
    assert hasattr(zmx.typing, "NscSpotOutput")
    assert hasattr(zmx.typing, "NscSequence")


@pytest.mark.parametrize(
    ("validator", "input_value", "expected"),
    (
        (_validate_pattern, "dithered", "Dithered"),
        (_validate_refer_to, "centroid", "Centroid"),
        (_validate_refer_to, "vertex", "Vertex"),
    ),
)
def test_nsc_spot_setting_validators(validator, input_value, expected):
    assert validator(input_value) == expected


def test_exec_nsc_spot(nsc_sys_for_nsc_spot, caplog):
    opsys = nsc_sys_for_nsc_spot
    sequence = opsys.sequences[0]
    image = sequence.image
    object_face = opsys[image.object_number].faces[image.face_number]

    out = opsys.analyses.run_nsc_spot(
        surf=object_face,
        sequence=sequence,
        wavelength="source",
        ray_density=3,
    )

    assert isinstance(out, zmx.typing.NscSpotOutput)
    assert out.analysis_type == zmx.AnalysisType.NSCSpotStandardNative
    assert out.metadata.sequences == {sequence.name: str(sequence)}
    assert out.metadata.waves == {"source": None}

    info = out[sequence, "source"]
    assert info.sequence_name == sequence.name
    assert info.wave_name == "source"
    assert info.ray_data.x.m.size == info.num_points
    assert info.ray_data.y.m.size == info.num_points
    assert info.ray_data.z.m.size == info.num_points
    assert info.ray_data.l.size == info.num_points
    assert info.ray_data.m.size == info.num_points
    assert info.ray_data.n.size == info.num_points
    assert info.ray_data.flux.m.size == info.num_points

    assert_max_log_level(caplog.records, logging.INFO)


def test_exec_nsc_spot_for_each_system_wavelength(zos_conn):
    matplotlib = pytest.importorskip("matplotlib")
    matplotlib.use("Agg")
    from matplotlib.patches import Circle
    import matplotlib.pyplot as plt

    opsys = zos_conn.load_seq_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx").convert_to_nsc()

    detectors = list(opsys.filter_type("DetectorRectangle"))
    furthest_detector = max(detectors, key=lambda detector: max(detector.x.value, detector.y.value))
    det_extent = 1.1 * (furthest_detector.y.value + furthest_detector.y_half_width.value)
    for detector in detectors:
        if detector.y.value.m == 0.0:
            detector.name = "Sensor"
            detector.x_half_width = det_extent
            detector.y_half_width = det_extent
            detector.material = "ABSORB"
        else:
            opsys.remove(detector)

    opsys.tools.run_nsc_ray_trace(num_rays_per_source=50, generate_sequences="auto-grouped")

    direct_seqs = opsys.sequences.get_group("Direct")
    assert direct_seqs is not None
    assert len(opsys.wavelengths) > 1

    for wave in opsys.wavelengths:
        out = opsys.analyses.run_nsc_spot(wavelength=wave)
        assert out.metadata.waves == {wave.name: wave.getdata()}
        for sequence in direct_seqs:
            info = out[sequence, wave]
            assert info.num_points > 0
            assert info.ray_data.x.m.size == info.num_points

        fig, axes = out.plot(show=False, header=False, show_airy_disk=True)
        axes_iter = axes.flatten() if hasattr(axes, "flatten") else (axes,)
        num_airy_disk_circles = sum(isinstance(patch, Circle) for ax in axes_iter for patch in ax.patches)
        num_valid_airy_disks = sum(info.airy_is_valid for info in out.spot_info.values())
        assert num_airy_disk_circles == num_valid_airy_disks
        plt.close(fig)

        fig, axes = out.plot(show=False, header=False, split="sequence + wave")
        first_axis = axes.flatten()[0] if hasattr(axes, "flatten") else axes
        assert wave.getdata().description in first_axis.get_title()
        plt.close(fig)
