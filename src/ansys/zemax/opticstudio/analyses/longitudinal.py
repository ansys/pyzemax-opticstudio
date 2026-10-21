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
        """Initialize the Longitudinal Aberration analysis."""
        super().__init__(AnalysisType.LongitudinalAberration, opsys, **kwargs)

    @Task._wraps_run
    def run(self, name: str | None = None, *, show_progress: bool = False, **_) -> LongitudinalAberrationOutput:
        """Execute the Longitudinal Aberration analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        Returns
        -------
        out : :class:`.LongitudinalAberrationOutput`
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
