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

"""Test analyses which have no underlying settings interface in the ZOS-API."""

import logging

import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import (
    assert_count_log_level,
    assert_max_log_level,
    assert_no_nan_or_inf,
    evaluate_lazy_settings,
)

# Note: Once derived analysis and results classes have been added for any analyses
# which currently have no settings interface in the ZOS-API, these tests should be
# altered to take account of this.


def test_verify_xdia_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open(zmx.AnalysisType.ExtendedDiffractionImageAnalysis) as an:
        assert an.is_open

        setting_names = ("wave", "EXD_WAVE", "EXD_FIELD", "field")

        for name in setting_names:
            with pytest.raises(AttributeError, match=f"'{name}'"):
                getattr(an.settings_view, name)

        an.settings(wave=opsys.primary_wavelength, field=1)
        assert an.settings_view.wave == opsys.primary_wavelength
        assert an.settings_view.EXD_WAVE == opsys.primary_wavelength
        assert an.settings_view.field == 1
        assert an.settings_view.EXD_FIELD == 1

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.WARNING)
    assert_count_log_level(caplog.records, logging.WARNING, 1)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"wave": 1, "field": 1},
        {"wave": "opsys.primary_wavelength", "field": "opsys.system_data.fields.maximum_mag"},
        {"EXD_WAVE": 1, "EXD_FIELD": "opsys.system_data.fields.minimum_mag"},
        {"wave": "all", "displaysize": 0.075, "filesize": 0.02},
    ),
)
def test_exec_xdia(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run(zmx.AnalysisType.ExtendedDiffractionImageAnalysis, **settings)

    assert isinstance(out, zmx.results.outputs.analyses.generic.SingleGridOutput)

    assert out.grid.z.shape == out.grid.shape
    assert_no_nan_or_inf(out.grid.z)

    assert_max_log_level(caplog.records, logging.WARNING)
    assert_count_log_level(caplog.records, logging.WARNING, 1)
