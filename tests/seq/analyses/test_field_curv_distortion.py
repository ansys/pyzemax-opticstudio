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

"""Test field curvature and distortion analyses."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.sysdata.wavelength import Wavelength
from ansys.zemax.opticstudio.utilities.misc import batched

from ...utils import (
    assert_max_log_level,
    assert_no_nan_or_inf,
    evaluate_lazy_settings,
    get_expected_waves,
)


def test_verify_field_curv_distortion_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_field_curvature_and_distortion() as an:
        assert an.is_open

        assert an.wave == "all"
        assert an.distortion_type == "ftan-theta"
        assert an.use_relative_distortion is True
        assert an.orientation == "+y"
        assert an.ignore_vignetting is True
        assert an.reference_field is None
        assert an.field_aspect_ratio == 1.0

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {
            "wave": "opsys.primary_wavelength",
            "distortion_type": "ftheta",
            "use_relative_distortion": False,
            "orientation": "-y",
        },
        {
            "distortion_type": "smia-tv",
            "ignore_vignetting": False,
            "reference_field": "opsys.fields.maximum_y",
            "field_aspect_ratio": 1.5,
        },
    ),
)
def test_exec_field_curv_distortion(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_field_curvature_and_distortion(**settings)

    assert out.is_polychromatic == (settings.get("wave", "all") == "all")
    assert out.metadata.distortion_type == settings.get("distortion_type", "ftan-theta")
    assert out.metadata.used_relative_distortion == settings.get("use_relative_distortion", True)
    assert out.metadata.orientation == settings.get("orientation", "+y")
    assert out.metadata.curvature_units == opsys.lens_units
    assert (
        out.metadata.distortion_units == zmx.Unit("%")
        if settings.get("use_relative_distortion", True)
        else opsys.lens_units
    )

    expect_waves = get_expected_waves(settings, opsys=opsys)

    curv = out.curvature
    dist = out.distortion

    assert len(curv.keys()) == 2 * len(expect_waves)
    assert len(dist.keys()) == len(expect_waves)

    for wave, (tan_name, sag_name) in zip(expect_waves, batched(curv.keys(), 2)):
        if isinstance(wave, Wavelength):
            wav_name = wave.name
        else:
            wav_name = wave

        assert tan_name == f"{wav_name}_tan"
        assert sag_name == f"{wav_name}_sag"
        assert_no_nan_or_inf(curv[tan_name].m)
        assert_no_nan_or_inf(curv[sag_name].m)

    for wave, entry_name in zip(expect_waves, dist.keys()):
        if isinstance(wave, Wavelength):
            wav_name = wave.name
        else:
            wav_name = wave

        assert entry_name == wav_name
        assert_no_nan_or_inf(dist[entry_name])

    assert_max_log_level(caplog.records, logging.INFO)
