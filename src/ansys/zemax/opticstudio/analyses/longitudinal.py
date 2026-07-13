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

"""Longitudinal aberration analysis classes."""

from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.longitudinal import (
    LongitudinalAberrationExecMetadata,
    LongitudinalAberrationOutput,
)
from ..task import Task
from .analysis import Analysis


class LongitudinalAberrationAnalysis(Analysis[LongitudinalAberrationOutput]):
    """A sequential mode Longitudinal Aberration analysis."""

    _only_enabled_for = "seq"

    def __init__(self, opsys=None, **kwargs):
        """Construct the analysis."""
        super().__init__(AnalysisType.LongitudinalAberration, opsys, **kwargs)

    @Task._wraps_run
    def run(self, name: str | None = None, *, show_progress: bool = False, **_) -> LongitudinalAberrationOutput:
        """Execute the Longitudinal Aberration analysis with the specified settings.

        Returns
        -------
        out : :class:`LongitudinalAberrationOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(show_progress=show_progress)

        opsys = self.opsys.infer_as("seq")
        lens_units = opsys.lens_units
        meta = LongitudinalAberrationExecMetadata(
            **base_meta.asdict(),
            waves={wav.name: wav.getdata() for wav in opsys.system_data.wavelengths},
            units=1 / lens_units if opsys.system_data.is_afocal else lens_units,
        )
        return LongitudinalAberrationOutput(TheResults, meta, name=name)
