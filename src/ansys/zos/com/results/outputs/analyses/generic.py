"""Generic analysis output classes."""

import logging
import math

import numpy as np

from .. import Output
from .... import Unit
from ....enums.analyses import AnalysisType
from ....utilities.com import raise_if_disconnected
from ....utilities.plotting import auto_process_figure
from .containers import DataGrid, DataSeries

logger = logging.getLogger(__name__)


class AnalysisOutput(Output):
    """Base class for storing analysis results."""

    def __init__(self, TheResults, analysis_type: AnalysisType, key: str = None, label: str = None):
        """Construct the output."""
        super().__init__(key=key, label=label)

        self.__TheResults = TheResults
        self.__analysis_type = analysis_type
        self.__base_descr = str(self.TheResults.MetaData.FeatureDescription)

    @property
    def analysis_type(self) -> AnalysisType:
        """The analysis type which produced this output."""
        return self.__analysis_type

    @property
    def description(self) -> str:
        """A brief description of the analysis output."""
        return self.__base_descr

    @property
    def title(self) -> str:
        """Title of the analysis output, used for automated plotting."""
        return self.__base_descr

    @property
    def units_x(self) -> Unit:
        """Units of the x data."""
        return Unit("")

    @property
    def units_y(self) -> Unit:
        """Units of the y data."""
        return Unit("")

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return "x"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return "y"

    @property
    @raise_if_disconnected
    def TheResults(self):
        """The underlying ZOS-API results object.

        Type: ``ZOSAPI.Analysis.Data.IAR_``
        """
        return self.__TheResults


class MultiSeriesOutput(AnalysisOutput):
    """Output specialization for analysis results holding multiple :class:`.DataSeries`."""

    def __init__(self, TheResults, analysis_type: AnalysisType, key: str = None, label: str = None):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, key, label)
        self.__series = tuple(
            DataSeries(series, self.description) for series in self.TheResults.DataSeries
        )

    @property
    def all_series(self) -> tuple[DataSeries]:
        """A tuple consisting of all :class:`.DataSeries` objects produced from the results."""
        return self.__series

    def get(self, index: int) -> DataSeries:
        """Get the :class:`.DataSeries` for the given `index`."""
        return self.all_series[index]

    @auto_process_figure()
    def plot(self, fig=None, title: str | bool = True, show: bool = True, **kwargs):
        """Automated plotting for all data-series, i.e. all entries in :attr:`.MultiSeriesOutput.series`.

        .. note ::

            See :meth:`.Output.plot` for details on the arguments `fig`, `title`, `show`; and
            on the return values.

        Parameters
        ----------
        kwargs : Keyword Arguments
            See :meth:`.DataSeries.plot` for the available arguments to pass on.
        """
        import matplotlib.pyplot as plt

        if fig is None:
            fig, ax = plt.subplots()
        else:
            if not isinstance(fig, plt.Figure):
                raise TypeError()
            ax = fig.gca()

        for series in self.all_series:
            series.plot(
                fig, title=title, show=False, append_label=self.label, add_logo=False, **kwargs
            )

        return fig, ax


class SingleSeriesOutput(MultiSeriesOutput):
    """Output specialization for analysis results holding a single :class:`.DataSeries`."""

    def __init__(self, TheResults, analysis_type: AnalysisType, key: str = None, label: str = None):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, key, label)

    @property
    def series(self) -> DataSeries:
        """The :class:`.DataSeries` object produced from the results."""
        return self.all_series[0]

    def get(self, *_) -> DataSeries:
        """Get the :class:`.DataSeries`."""
        return self.series


class MultiGridOutput(AnalysisOutput):
    """Output specialization for analysis results holding multiple :class:`.DataGrid`."""

    def __init__(self, TheResults, analysis_type: AnalysisType, key: str = None, label: str = None):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, key, label)
        self.__grids = tuple(DataGrid(grid, self.description) for grid in self.TheResults.DataGrids)

    @property
    def all_grids(self) -> tuple[DataGrid]:
        """A tuple consisting of all :class:`.DataSeries` objects produced from the results."""
        return self.__grids

    def get(self, index: int) -> DataGrid:
        """Get the :class:`.DataGrid` for the given `index`."""
        return self.all_grids[index]

    @auto_process_figure()
    def plot(self, show: bool = True, cmap: str = None, **kwargs):
        """Automated plotting for all data-grids, i.e. all entries in :attr:`.MultiGridOutput.grids`.

        .. note ::

            See :meth:`.Output.plot` for details on the argument `show`; and on the return values.

        Parameters
        ----------
        kwargs : Keyword Arguments
            See :meth:`.DataGrid.plot` for the available arguments to pass on.
        """
        import matplotlib.pyplot as plt

        N = len(self.all_grids)
        cols = math.ceil(math.sqrt(N))
        rows = math.ceil(N / cols)

        fig, axes = plt.subplots(rows, cols, figsize=(5 * cols, 5 * rows))

        if rows == 1:
            axes = np.expand_dims(axes, axis=0)
        if cols == 1:
            axes = np.expand_dims(axes, axis=1)

        if "title" in kwargs:
            del kwargs["title"]

        for idx, grid in enumerate(self.all_grids):
            if self.label:
                title = f"{grid.name} ({self.label})"
            else:
                title = grid.name

            ax = axes[divmod(idx, cols)]
            fig.sca(ax)
            grid.plot(fig=fig, title=title, show=False, add_logo=False, **kwargs)

        for idx in range(N, rows * cols):
            axes[divmod(idx, cols)].axis("off")

        if N == 1:
            axes = axes[0, 0]
        return fig, axes


class SingleGridOutput(MultiGridOutput):
    """Output specialization for analysis results holding a single :class:`.DataGrid`."""

    def __init__(self, TheResults, analysis_type: AnalysisType, key: str = None, label: str = None):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, key, label)

    @property
    def grid(self) -> DataGrid:
        """The :class:`.DataSeries` object produced from the results."""
        return self.all_grids[0]

    def get(self, *_) -> DataGrid:
        """Get the :class:`.DataGrid`."""
        return self.grid


def _make_generic_output(
    TheResults, analysis_type: AnalysisType, key: str = None, label: str = None
):
    """Construct the appropriate generic output specialization based on the data `TheResults` holds."""
    args = (TheResults, analysis_type, key, label)
    num_data = {
        "series": int(TheResults.NumberOfDataSeries),
        "grids": int(TheResults.NumberOfDataGrids),
        "series_rgb": int(TheResults.NumberOfDataSeriesRgb),
        "grids_rgb": int(TheResults.NumberOfDataGridsRgb),
        "scatter": int(TheResults.NumberOfDataScatterPoints),
        "scatter_rgb": int(TheResults.NumberOfDataScatterPointsRgb),
        "ray_data": int(TheResults.NumberOfRayData),
        "crit_ray_data": 1 if TheResults.CriticalRayData is not None else 0,
        "path_an_data": 1 if TheResults.PathAnalysisData is not None else 0,
        "spot_data": 1 if TheResults.SpotData is not None else 0,
        "nsc_single_trace_data": 1 if TheResults.NSCSingleRayTraceData is not None else 0,
    }

    # TODO (sjr) When this is more complete, can convert this into a for-loop over the keys of num_data
    #            and a sequence of Output types for reduced duplication of logic.
    if n_series := num_data.pop("series"):
        if any(num_data.values()):
            logger.warning(
                "Found results with %d series, but with other data included. No specialization "
                "yet exists for such an output, so a Series type output will be used. You can then "
                "access any other, non-series, data via the TheResults property.",
                n_series,
            )
        if n_series > 1:
            return MultiSeriesOutput(*args)
        return SingleSeriesOutput(*args)
    if n_grids := num_data.pop("grids"):
        if any(num_data.values()):
            logger.warning(
                "Found results with %d grids, but with other data included. No specialization "
                "yet exists for such an output, so a Grid type output will be used. You can then "
                "access any other, non-grid, data via the TheResults property.",
                n_grids,
            )
        if n_grids > 1:
            return MultiGridOutput(*args)
        return SingleGridOutput(*args)

    # TODO (sjr) Implement other specializations and handle here

    logger.warning(
        "An output specialization for results with the number of data properties shown "
        "below does not yet exist. Defaulting to a base AnalysisOutput object.\n%s",
        num_data,
    )
    return AnalysisOutput(*args)
