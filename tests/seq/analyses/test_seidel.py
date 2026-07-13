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

"""Test Seidel coefficients analyses."""

import logging

import matplotlib
import pytest

import ansys.zemax.opticstudio as zmx

from ...utils import assert_max_log_level, evaluate_lazy_settings

matplotlib.use("Agg")


def test_verify_seidel_coefficients_default_settings(seq_sys_for_analyses, caplog):
    opsys = seq_sys_for_analyses

    with opsys.analyses.open_seidel_coefficients() as an:
        assert an.is_open

        assert an.wave is opsys.primary_wavelength

    assert not an.is_open

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    "settings",
    (
        {},
        {"wave": 1},
        {"wave": "opsys.wavelengths.maximum"},
    ),
)
def test_exec_seidel_coefficients(seq_sys_for_analyses, settings, caplog):
    opsys = seq_sys_for_analyses

    settings = evaluate_lazy_settings(settings, opsys=opsys)

    out = opsys.analyses.run_seidel_coefficients(**settings)

    assert out.analysis_type == zmx.AnalysisType.SeidelCoefficients

    expect_num = len(opsys) - 1  # exclude the Object surface

    assert out.seidel_coefficients.tabulate().row_count == expect_num
    assert out.seidel_coefficients_waves.tabulate().row_count == expect_num
    assert out.transverse_coefficients.tabulate().row_count == expect_num
    assert out.longitudinal_coefficients.tabulate().row_count == expect_num

    # Execution time should be well under 50 ms for this analysis
    assert out.metadata.exec_time < zmx.Quantity("50ms")

    assert_max_log_level(caplog.records, logging.INFO)


@pytest.mark.parametrize(
    ("plot_type", "num_coefficients"),
    (
        ("seidel", 7),
        ("seidel-waves", 7),
        ("transverse", 10),
        ("longitudinal", 10),
    ),
)
def test_seidel_plot_returns_grouped_bars(seq_sys_for_analyses, plot_type, num_coefficients):
    from matplotlib.axes import Axes
    import matplotlib.pyplot as plt
    import numpy as np

    out = seq_sys_for_analyses.analyses.run_seidel_coefficients()

    fig, ax = out.plot(plot_type=plot_type, show=False, header=False)

    assert isinstance(ax, Axes)
    assert len(ax.containers) == num_coefficients

    num_surfaces = len(out.seidel_coefficients["surf"])
    assert sum(len(container) for container in ax.containers) == num_coefficients * (num_surfaces + 1)
    assert [tick.get_text() for tick in ax.get_xticklabels()][-1] == "Sum"
    assert not any(line.get_visible() for line in ax.get_xgridlines())
    assert not any(line.get_visible() for line in ax.get_ygridlines())

    vertical_lines = [line for line in ax.lines if np.isclose(line.get_xdata()[0], line.get_xdata()[-1])]
    assert len(vertical_lines) == len(ax.get_xticks()) - 1

    plt.close(fig)


def test_seidel_plot_honors_custom_title(seq_sys_for_analyses):
    import matplotlib.pyplot as plt

    out = seq_sys_for_analyses.analyses.run_seidel_coefficients()

    fig, ax = out.plot(plot_type="seidel", title="Custom Seidel Title", show=False, header=False)

    assert ax.get_title() == "Custom Seidel Title"

    plt.close(fig)
