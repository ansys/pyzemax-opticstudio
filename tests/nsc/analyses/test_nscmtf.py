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

"""Test NSC Geometric MTF analysis."""

import logging
from pathlib import Path

import numpy as np
from numpy.testing import assert_array_equal
import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio._setting_info import _NscDetectorSettingInfo
from ansys.zemax.opticstudio.analyses._mapper import _get_analysis_cls_from_type
from ansys.zemax.opticstudio.analyses.nscmtf import (
    NscGeometricMtfAnalysis,
    _convert_zrd_file,
    _validate_zrd_file,
)
from ansys.zemax.opticstudio.editor_row_base import BasicEditorRowInfo
from ansys.zemax.opticstudio.results.outputs.analyses.mtf import (
    BaseMtfExecMetadata,
    BaseMtfOutput,
    NscGeometricMtfExecMetadata,
    NscGeometricMtfOutput,
)
from ansys.zemax.opticstudio.versioning import AZOSVersion

from ...utils import assert_max_log_level, assert_no_nan_or_inf


def _first_detector(opsys):
    return next(obj for obj in opsys if obj.is_detector)


def test_nsc_geometric_mtf_is_registered_for_dispatch():
    assert _get_analysis_cls_from_type(zmx.AnalysisType.NSCGeometricMtf) is NscGeometricMtfAnalysis
    assert hasattr(zmx.analyses.NscAnalyses, "open_nsc_geometric_mtf")
    assert hasattr(zmx.analyses.NscAnalyses, "run_nsc_geometric_mtf")
    assert hasattr(zmx.typing, "NscGeometricMtfOutput")

    detector_info = NscGeometricMtfAnalysis._setting_metadata["detector"]
    assert isinstance(detector_info, _NscDetectorSettingInfo)
    assert detector_info.name == "Detector"
    assert detector_info.needs_special_setter == "Detector"


def test_nsc_geometric_mtf_zrd_file_validation(tmp_path):
    zrd_file = tmp_path / "trace.ZRD"
    zrd_file.touch()

    class FakeOpsys:
        filepath = tmp_path / "default.zmx"

    assert _validate_zrd_file(tmp_path / "trace", None) == str(zrd_file.resolve())
    assert _convert_zrd_file(tmp_path / "trace", FakeOpsys()) == zrd_file.resolve()
    assert _convert_zrd_file("", FakeOpsys()) is None
    assert _validate_zrd_file(None, None) == ""

    default_zrd_file = tmp_path / "default.ZRD"
    default_zrd_file.touch()
    assert _validate_zrd_file("default", FakeOpsys()) == str(default_zrd_file.resolve())

    with pytest.raises(FileNotFoundError):
        _validate_zrd_file(tmp_path / "missing", None)


def test_verify_nsc_geometric_mtf_default_settings(nsc_sys_for_analyses, caplog):
    opsys = nsc_sys_for_analyses

    with opsys.analyses.open_nsc_geometric_mtf() as an:
        assert an.is_open

        assert an.detector is _first_detector(opsys)
        assert an.zrd_file is None
        assert an.ray_filter == ""
        assert an.max_freq.m == 0

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    ("detector_number", "max_freq"),
    (
        (14, None),
        (15, 50),
        (16, 75),
    ),
)
def test_exec_nsc_geometric_mtf(nsc_sys_for_analyses, detector_number, max_freq, caplog):
    opsys = nsc_sys_for_analyses

    settings = {"detector": opsys[detector_number]}
    if max_freq is not None:
        settings["max_freq"] = max_freq
    detector = settings["detector"]

    opsys.tools.run_nsc_ray_trace(num_rays_per_source=1000, rayfile=False)
    out = opsys.analyses.run_nsc_geometric_mtf(**settings)

    assert isinstance(out, zmx.typing.NscGeometricMtfOutput)
    assert out.analysis_type == zmx.AnalysisType.NSCGeometricMtf
    assert out.units_x == opsys.system_data.units.mtf_units
    assert out.units_y.dimensionless
    assert out.metadata.detector_info.number == detector.number
    assert out.metadata.zrd_file is None
    assert out.metadata.ray_filter == ""

    yq = out.y
    assert yq.units == out.units_y
    y = yq.m

    assert y.dtype.names == (f"{detector.name}_tan", f"{detector.name}_sag")
    tan_data = out.tan.m
    sag_data = out.sag.m
    assert tan_data.dtype.names is None
    assert sag_data.dtype.names is None

    fdata = out.get(detector.name)
    assert isinstance(fdata.m, np.ndarray) and len(fdata.m) == 2
    ftan, fsag = fdata.m
    assert_array_equal(ftan, y[f"{detector.name}_tan"])
    assert_array_equal(fsag, y[f"{detector.name}_sag"])
    assert_array_equal(tan_data, ftan)
    assert_array_equal(sag_data, fsag)
    assert_no_nan_or_inf(ftan)
    assert_no_nan_or_inf(fsag)

    assert_max_log_level(caplog.records, logging.INFO)


def test_nsc_geometric_mtf_output_reuses_mtf_series_framework_contract(tmp_path):
    assert issubclass(NscGeometricMtfOutput, BaseMtfOutput)
    assert issubclass(NscGeometricMtfExecMetadata, BaseMtfExecMetadata)

    detector_info = BasicEditorRowInfo(
        number=4,
        name="N4",
        label='"N4"',
        description="Detector Rectangle 4",
    )
    metadata = NscGeometricMtfExecMetadata(
        zos_version=AZOSVersion("26R1"),
        zos_license="Premium Edition",
        lens_file=Path("test.zmx"),
        system_title="",
        system_author="",
        system_descr="",
        exec_time=zmx.Quantity(0, "s"),
        fields={detector_info.name: detector_info},
        waves={},
        used_pol=False,
        mtf_units=zmx.Unit("1/mm"),
        detector_info=detector_info,
        zrd_file=tmp_path / "trace.ZRD",
        ray_filter="H4",
    )

    assert metadata.fields == {detector_info.name: detector_info}
    assert metadata.waves == {}
    assert metadata.used_pol is False
    assert metadata.mtf_units == zmx.Unit("1/mm")
    assert metadata.detector_info == detector_info
    assert metadata.zrd_file == tmp_path / "trace.ZRD"
    assert metadata.ray_filter == "H4"
