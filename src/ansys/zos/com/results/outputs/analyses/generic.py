"""Generic analysis output classes."""

import logging

from .. import Output
from ....enums.analyses import AnalysisType
from ....utilities.com import raise_if_disconnected
from .containers import DataGrid, DataSeries

logger = logging.getLogger(__name__)


class AnalysisOutput(Output):
    """Base class for storing analysis results."""

    def __init__(self, TheResults, analysis_type: AnalysisType, key: str = None, label: str = None):
        """Construct the output."""
        super().__init__(key=key, label=label)

        self.__TheResults = TheResults
        self.__analysis_type = analysis_type

    @property
    def analysis_type(self) -> AnalysisType:
        """The analysis type which produced this output."""
        return self.__analysis_type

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
            DataSeries(series, str(self.TheResults.MetaData.FeatureDescription))
            for series in self.TheResults.DataSeries
        )

    @property
    def all_series(self) -> tuple[DataSeries]:
        """A tuple consisting of all :class:`.DataSeries` objects produced from the results."""
        return self.__series

    def get(self, index: int) -> DataSeries:
        """Get the :class:`.DataSeries` for the given `index`."""
        return self.all_series[index]

    def plot(self, fig=None, title: str | bool = None, **kwargs):
        """Automated plotting for all data-series, i.e. all entries in :attr:`.MultiSeriesOutput.series`.

        Parameters
        ----------
        fig : :class:`matplotlib.Figure`
            An optional existing figure handle to use for plotting.

        kwargs : Keyword Arguments
            See :meth:`.DataSeries.plot` for the available arguments to pass on.

        Returns
        -------
        fig : :class:`matplotlib.Figure`
            The figure handle on which the plotting took place. If ``fig`` was given as an argument
            then this will be the same object, with the modifications from this method applied to it,
            otherwise it will be a new Figure instance.
        """
        import matplotlib.pyplot as plt

        if fig is None:
            fig = plt.figure()

        for series in self.all_series:
            series.plot(fig, title=title, append_label=self.label, **kwargs)

        return fig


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
        self.__grids = tuple(
            DataGrid(grid, str(self.TheResults.MetaData.FeatureDescription))
            for grid in self.TheResults.DataGrids
        )

    @property
    def all_grids(self) -> tuple[DataGrid]:
        """A tuple consisting of all :class:`.DataSeries` objects produced from the results."""
        return self.__grids

    def get(self, index: int) -> DataGrid:
        """Get the :class:`.DataGrid` for the given `index`."""
        return self.all_grids[index]

    def plot(self, **kwargs):
        """Automated plotting for all data-grids, i.e. all entries in :attr:`.MultiGridOutput.grids`.

        Parameters
        ----------
        kwargs : Keyword Arguments
            See :meth:`.DataGrid.plot` for the available arguments to pass on.

        Returns
        -------
        figs : list[:class:`matplotlib.Figure`]
            The figure handles on which the plotting took place.
        """
        figs = []
        if "title" in kwargs:
            del kwargs["title"]

        for grid in self.all_grids:
            if self.label:
                title = f"{grid.name} ({self.label})"
            else:
                title = grid.name
            figs.append(grid.plot(title=title, **kwargs))

        return figs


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
