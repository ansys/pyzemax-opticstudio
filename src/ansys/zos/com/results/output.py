"""Objects holding the results from analyses."""

import logging
import warnings

from ..enums.analyses import AnalysisType
from ..utilities.com import raise_if_disconnected
from ..utilities.data_mapping import get_result_column_mappings
from .containers import DataGrid, DataSeries

logger = logging.getLogger(__name__)


class BaseOutput:
    """Base class for storing analysis results."""

    def __init__(self, TheResults, analysis_type: AnalysisType, key=None, label=None):
        """Construct the output."""
        if key is None and label:
            key = label
        elif label is None and key:
            label = key

        self.__key = key
        self.__label = str(label) if label else None

        self.__TheResults = TheResults
        self.__analysis_type = analysis_type

    @property
    def analysis_type(self):
        """The analysis type which produced this output."""
        return self.__analysis_type

    @property
    @raise_if_disconnected
    def TheResults(self):
        """The underlying ZOS-API results object.

        Type: ``ZOSAPI.Analysis.Data.IAR_``
        """
        return self.__TheResults

    @property
    def key(self):
        """The key that was given to the output object on creation."""
        return self.__key

    @property
    def label(self):
        """The label that was given to the output object on creation."""
        return self.__label


class MultiSeriesOutput(BaseOutput):
    """Output specialization for analysis results holding multiple :class:`.DataSeries`."""

    def __init__(self, TheResults, analysis_type: AnalysisType, key=None, label=None):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, key, label)

        # TODO (sjr) Change this to dict[<Something>, DataSeries], where <Something> is an
        #            object (string?) identifying the individual series. E.g., this will often
        #            be a Field or Wavelength. Will probably need some meta-data map of analysis
        #            type to map to whatever this key type should be.
        self._series = tuple(DataSeries(series, self) for series in self.TheResults.DataSeries)

        # TODO (sjr) Given above, might merge this with some more general analysis results metadata
        #            type - including info other than the data column metadata.
        self.__column_metadata = get_result_column_mappings(self.analysis_type)

    @property
    def column_metadata(self):
        """A dict mapping names of results data entries to the meta-data associated with these."""
        return self.__column_metadata

    @property
    def series(self) -> tuple[DataSeries]:
        """A tuple consisting of all :class:`.DataSeries` objects produced from the results."""
        return self._series

    def get(self, key) -> DataSeries:
        """Get the :class:`.DataSeries` for the given `key` (can also be an index)."""
        try:
            key = int(key)
        except ValueError:
            # TODO (sjr) Here is where we can try converting to the ID type
            raise NotImplementedError()

        return self.series[key]

    def plot(self, fig=None, **kwargs):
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

        for series in self._series:
            series.plot(fig, show_title=False, **kwargs)

        return fig


class SingleSeriesOutput(MultiSeriesOutput):
    """Output specialization for analysis results holding a single :class:`.DataSeries`."""

    def __init__(self, TheResults, analysis_type: AnalysisType, key=None, label=None):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, key, label)

    @property
    def series(self) -> DataSeries:
        """The :class:`.DataSeries` object produced from the results."""
        return self._series[0]

    def get(self, key=None) -> DataSeries:
        """Get the :class:`.DataSeries`."""
        if key is not None:
            warnings.warn("Keys / indices passed to SingleSeriesOutput.get will be ignored.")
        return self.series


class MultiGridOutput(BaseOutput):
    """Output specialization for analysis results holding multiple :class:`.DataGrid`."""

    def __init__(self, TheResults, analysis_type: AnalysisType, key=None, label=None):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, key, label)

        # TODO (sjr) Change this to dict[<Something>, DataGrid], where <Something> is an
        #            object (string?) identifying the individual grid. E.g., this will often
        #            be a Field or Wavelength. Will probably need some meta-data map of analysis
        #            type to map to whatever this key type should be.
        self._grids = tuple(DataGrid(series, self) for series in self.TheResults.DataGrids)

    @property
    def grids(self) -> tuple[DataGrid]:
        """A tuple consisting of all :class:`.DataSeries` objects produced from the results."""
        return self._grids

    def get(self, key) -> DataGrid:
        """Get the :class:`.DataGrid` for the given `key` (can also be an index)."""
        try:
            key = int(key)
        except ValueError:
            # TODO (sjr) Here is where we can try converting to the ID type
            raise NotImplementedError()

        return self.grids[key]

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
        for grid in self._grids:
            figs.append(grid.plot(**kwargs))

        return figs


class SingleGridOutput(MultiGridOutput):
    """Output specialization for analysis results holding a single :class:`.DataGrid`."""

    def __init__(self, TheResults, analysis_type: AnalysisType, key=None, label=None):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, key, label)

    @property
    def grid(self) -> DataGrid:
        """The :class:`.DataSeries` object produced from the results."""
        return self._grids[0]

    def get(self, key=None) -> DataGrid:
        """Get the :class:`.DataGrid`."""
        if key is not None:
            warnings.warn("Keys / indices passed to SingleGridOutput.get will be ignored.")
        return self.grid


def make_output(TheResults, analysis_type: AnalysisType, key=None, label=None):
    """Construct the appropriate output specialization based on the data `TheResults` holds.

    This should never need to be called manually, :meth:`.Analysis.run` will call this to automatically
    determine the correct output object to make on completion of the analysis execution.
    """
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
            logger.warn(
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
            logger.warn(
                "Found results with %d grids, but with other data included. No specialization "
                "yet exists for such an output, so a Grid type output will be used. You can then "
                "access any other, non-grid, data via the TheResults property.",
                n_grids,
            )
        if n_grids > 1:
            return MultiGridOutput(*args)
        return SingleGridOutput(*args)

    # TODO (sjr) Implement other specializations and handle here

    logger.warn(
        "An output specialization for results with the number of data properties shown "
        "below does not yet exist. Defaulting to a BaseOutput object.\n%s",
        num_data,
    )
    return BaseOutput(*args)
