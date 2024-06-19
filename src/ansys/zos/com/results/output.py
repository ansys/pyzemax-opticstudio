"""Objects holding the results from analyses."""

from ..enums.analyses import AnalysisType
from ..utilities.data_mapping import get_result_column_mappings
from .containers import DataGrid, DataSeries


class Output:
    """Represents all the data outputs from the execution of an analysis.

    This holds any :class:`.DataSeries`, :class:`.DataGrid` instances which result from
    the output of the analysis.

    One should never need to instantiate an ``Output`` instance directly, they will be created
    and returned when running an analysis (e.g., via :meth:`.Analysis.run`).
    """

    def __init__(self, COM_results, analysis_type: AnalysisType, key=None, label=None):
        """Construct the output."""
        if key is None and label:
            key = label
        elif label is None and key:
            label = key

        self.__key = key
        self.__label = str(label) if label else None

        self.__COM_results = COM_results
        if self.__COM_results.DataGrids:
            self.__grid_data = tuple(DataGrid(grid) for grid in self.__COM_results.DataGrids)
        else:
            self.__grid_data = ()

        if self.__COM_results.DataSeries:
            self.__series_data = tuple(
                DataSeries(series, self) for series in self.__COM_results.DataSeries
            )
        else:
            self.__series_data = ()

        self.__column_metadata = get_result_column_mappings(analysis_type)

    @property
    def COM_results(self):
        """The underlying ZOS-API results object."""
        return self.__COM_results

    @property
    def grids(self) -> tuple[DataGrid]:
        """A tuple consisting of all :class:`.DataGrid` objects produced from the results."""
        return self.__grid_data

    @property
    def key(self):
        """The key that was given to the output object on creation."""
        return self.__key

    @property
    def label(self):
        """The label that was given to the output object on creation."""
        return self.__label

    @property
    def series(self) -> tuple[DataSeries]:
        """A tuple consisting of all :class:`.DataSeries` objects produced from the results."""
        return self.__series_data

    @property
    def column_metadata(self):
        """A dict mapping names of results data entries to the meta-data associated with these."""
        return self.__column_metadata

    def get(self, index=0):
        """Get the data container(s) at the specified index, defaulting to the first container.

        If this output object stores both data series and grids, then a tuple of the corresponding
        :class:`.DataSeries` and :class:`.DataGrid` instances at the ``index`` are returned, respectively.

        Otherwise, just the series or grid instance is returned (depending on what this output
        object stores).

        For many analyses, one can typically just call this method with no argument specified to get the
        data container from the analysis execution.
        """
        dline = dgrid = None
        if index < len(self.series):
            dline = self.series[index]
        if index < len(self.grids):
            dgrid = self.grids[index]

        if dline and dgrid:
            return dline, dgrid

        if dline:
            return dline

        return dgrid

    def plot_series(self, fig=None, **kwargs):
        """Automated plotting for all data-series, i.e. all entries in :attr:`.Output.series`.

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

        for series in self.series:
            series.plot(fig, **kwargs)

        return fig

    def plot_grids(self, **kwargs):
        """Automated plotting for all data-grids, i.e. all entries in :attr:`.Output.grids`.

        Parameters
        ----------
        kwargs : Keyword Arguments
            See :meth:`.DataGrid.plot` for the available arguments to pass on.

        Returns
        -------
        figs : list[:class:`matplotlib.Figure`]
            The figure handles on which the plotting took place.
        """
        kwargs.setdefault("label", self.label)

        figs = []
        for grid in self.grids:
            figs.append(grid.plot(**kwargs))

        return figs
