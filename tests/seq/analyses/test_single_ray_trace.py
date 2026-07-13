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

"""Test sequential single ray trace analyses."""

import logging

import numpy as np
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.results.outputs.analyses.seqsrt import (
    SingleRayTraceCosinesParaxialRaySegment,
    SingleRayTraceCosinesRealRaySegment,
    SingleRayTraceTangentsRaySegment,
    SingleRayTraceYmUmYcUcRaySegment,
    StructuredSingleRayTraceRayData,
)
from ansys.zemax.opticstudio.sysdata.field import Field
from ansys.zemax.opticstudio.sysdata.wavelength import Wavelength

from ...utils import assert_max_log_level, evaluate_lazy_settings


def test_verify_single_ray_trace_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_single_ray_trace() as an:
        assert an.is_open

        assert an.field is None
        assert an.wave is opsys.primary_wavelength
        assert an.use_global is False
        assert an.ray_trace_type == "DirectionCosines"
        assert an.hx == 0.0
        assert an.hy == 0.0
        assert an.px == 0.0
        assert an.py == 1.0

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"field": "arbitrary", "hx": 0.0, "hy": 0.5, "px": 0.5, "py": 0.5},
        {"wave": 1, "field": "opsys.fields.maximum_y", "use_global": True, "ray_trace_type": "TangentAngle"},
        {"wave": "opsys.wavelengths.maximum", "field": "opsys.fields.minimum_mag", "px": -1, "py": 0},
        {"ray_trace_type": "YmUmYcUc"},
    ),
)
def test_exec_single_ray_trace(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_single_ray_trace(**settings)

    assert out.analysis_type == zmx.AnalysisType.RayTrace

    expect_wave = settings.get("wave", opsys.primary_wavelength)
    if not isinstance(expect_wave, Wavelength):
        expect_wave = opsys.wavelengths[expect_wave]
    assert isinstance(expect_wave, Wavelength)
    assert out.metadata.wavelength == expect_wave.getdata()

    if "field" in settings and settings["field"] != "arbitrary":
        expect_field = settings["field"]
        if not isinstance(expect_field, Field):
            expect_field = opsys.fields[expect_field]
        assert isinstance(expect_field, Field)
        assert out.metadata.field == expect_field.getdata()

        assert out.metadata.hx is None
        assert out.metadata.hy is None
    else:
        assert out.metadata.field is None

        assert out.metadata.hx == settings.get("hx", 0.0)
        assert out.metadata.hy == settings.get("hy", 0.0)

    assert out.metadata.in_global_coords == settings.get("use_global", False)
    assert out.metadata.ray_trace_type == settings.get("ray_trace_type", "DirectionCosines")
    assert out.metadata.lens_units == opsys.lens_units

    if settings.get("ray_trace_type", "DirectionCosines") == "YmUmYcUc":
        assert out.metadata.px is None
        assert out.metadata.py is None

        mc_data = out.marginal_chief_data
        assert isinstance(mc_data, StructuredSingleRayTraceRayData)
        assert mc_data.segment_type == SingleRayTraceYmUmYcUcRaySegment

        with pytest.raises(AttributeError):
            _ = out.real_ray_data
            _ = out.paraxial_ray_data

        for k in mc_data._units_map:
            q = getattr(mc_data, k)
            assert isinstance(q, zmx.Quantity)
            assert isinstance(q.m, np.ndarray)

        assert isinstance(mc_data.surf, np.ndarray)
    else:
        assert out.metadata.px == settings.get("px", 0.0)
        assert out.metadata.py == settings.get("py", 1.0)

        real_data = out.real_ray_data
        assert isinstance(real_data, StructuredSingleRayTraceRayData)
        if settings.get("ray_trace_type", "DirectionCosines") == "DirectionCosines":
            assert real_data.segment_type == SingleRayTraceCosinesRealRaySegment
        else:
            assert real_data.segment_type == SingleRayTraceTangentsRaySegment

        parax_data = out.paraxial_ray_data
        assert isinstance(parax_data, StructuredSingleRayTraceRayData)
        if settings.get("ray_trace_type", "DirectionCosines") == "DirectionCosines":
            assert parax_data.segment_type == SingleRayTraceCosinesParaxialRaySegment
        else:
            assert parax_data.segment_type == SingleRayTraceTangentsRaySegment

        with pytest.raises(AttributeError):
            _ = out.marginal_chief_data

        for k in real_data._units_map:
            q = getattr(real_data, k)
            assert isinstance(q, zmx.Quantity)
            assert isinstance(q.m, np.ndarray)

        assert isinstance(real_data.surf, np.ndarray)
        assert isinstance(parax_data.surf, np.ndarray)

        assert out.real_ray_data.tabulate().row_count == opsys.num_surfaces

    # Execution time should be well under 50 ms for this analysis
    assert out.metadata.exec_time < zmx.Quantity("50ms")

    assert_max_log_level(caplog.records, logging.INFO)
