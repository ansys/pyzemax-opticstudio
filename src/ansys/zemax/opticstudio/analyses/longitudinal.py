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
