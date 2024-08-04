"""Classes wrapping data containers of the underlying ZOS-API."""

import logging
import numbers
import weakref

import numpy as np

from ..utilities.com import raise_if_disconnected
from ..utilities.misc import is_iterable

logger = logging.getLogger(__name__)

# NOTE (sjr) It is important, in the classes below, for us to copy as much info as possible from
#            the COM object to this Python object, such that the latter can still be used (as part
#            of Output and Solution instances) after the connection to the ZOS-API is closed (which
#            renders the COM object invalid / unusable).


class DataSeries:
    """Data container for line series results.

    Holds an array of x-axis values, and a matrix of 1D y-axis results. This matrix can also just be a single
    column vector, if the analysis which produced this object only generates a single 1D array of results.
    """

    def __init__(self, TheSeries, output):
        """Construct the series."""
        self.__TheSeries = TheSeries
        self.__xdata = np.array(self.TheSeries.XData.Data)
        self.__ydata = np.array(self.TheSeries.YData.Data)
        self.__num_series = int(self.TheSeries.NumSeries)
        self.__xlabel = str(self.TheSeries.XLabel)
        self.__ylabel = str(output.TheResults.MetaData.FeatureDescription)
        self.__name = str(self.TheSeries.Description)
        self.__series_labels = tuple(str(label) for label in self.TheSeries.SeriesLabels)
        self.__output_ref = weakref.ref(output)

    def __getitem__(self, key: str | int):
        """Retrieve the data column by named key or index.

        Parameters
        ----------
        key : str | int
            The name of the data column (as defined in :attr:`.DataSeries.keys`),
            or the direct integer index of the column.
        """
        if isinstance(key, str):
            if output := self.__output_ref():
                if col_metadata := output.column_metadata.get(key):
                    key = col_metadata.index
                else:
                    raise KeyError()
            else:
                raise RuntimeError()

        key = int(key)
        if key >= self.num_series:
            raise ValueError()

        return self.y[:, key]

    @property
    @raise_if_disconnected
    def TheSeries(self):
        """The underlying ZOS-API series data object.

        Type: ``ZOSAPI.Analysis.Data.IAR_DataSeries``
        """
        return self.__TheSeries

    @property
    def description(self):
        """String describing what this data series represents."""
        return f"{self.ylabel}, {self.name}"

    @property
    def keys(self) -> tuple[str]:
        """The alias 'names' of each column of the :attr:`.DataSeries.y` data.

        These can be used to query this DataSeries object like a dict, i.e. get the column data
        corresponding to the name of a column.
        """
        if output := self.__output_ref():
            return tuple(output.column_metadata.keys())

        return tuple()

    @property
    def name(self):
        """Name of the data series."""
        return self.__name

    @property
    def num_series(self):
        """Number of data columns in the y-data."""
        return self.__num_series

    @property
    def series_labels(self):
        """Description labels for each data column."""
        return self.__series_labels

    @property
    def x(self):
        """The x-axis data as a :class:`numpy.ndarray`."""
        return self.__xdata

    @property
    def y(self):
        """The full y-axis data (all columns) as a :class:`numpy.ndarray`."""
        return self.__ydata

    @property
    def xlabel(self):
        """Description label for the x-axis data."""
        return self.__xlabel

    @property
    def ylabel(self):
        """Description label for the y-axis data."""
        return self.__ylabel

    def plot(
        self,
        fig=None,
        autofilter=True,
        ignore=None,
        show_title: bool | str = True,
        tight_autoscale=True,
        grid_alpha=0.5,
    ):
        """Automated plotting for the data-series.

        Parameters
        ----------
        fig : :class:`matplotlib.Figure`, default = None
            An optional existing figure handle to use for plotting.

        autofilter : bool, default = True
            Whether to use the column metadata for the series to filter out any columns, order
            the columns as appropriate, and use different axes when necessary. Defaults to True.
            Switch this off to simply plot all the data that the series contains on a single
            axis of the figure (not recommended).

        ignore : Sequence[int | str], default = None
            An optional sequence of ints and / or strings (can be mixed) denoting which
            columns to avoid plotting. Any strings should correspond to the exact column
            name aliases as per :attr:`.DataSeries.keys`.

        show_title : bool | str, default = True
            Show the title as :attr:`.DataSeries.name` if true. Can also set this to a string
            to use a custom title instead. Set this to false to omit the title.

        tight_autoscale : bool, default = True
            Passed to the ``tight`` argument of :meth:`matplotlib.axes.Axes.autoscale`. Defaults
            to True such that the margins are set to zero when applying limits scaling.

        grid_alpha : float, default = 0.5
            Alpha value of the grid (0 = fully transparent, 1 = opaque). Defaults to 0.5.

        Returns
        -------
        fig : :class:`matplotlib.Figure`
            The figure handle on which the plotting took place. If ``fig`` was given as an argument
            then this will be the same object, with the modifications from this method applied to it,
            otherwise it will be a new Figure instance.
        """
        import matplotlib.pyplot as plt

        from .output import MultiSeriesOutput

        output: MultiSeriesOutput = self.__output_ref()
        if output is None:
            raise RuntimeError()

        metadata_map = output.column_metadata

        if not ignore:
            ignore = ()
        if not is_iterable(ignore):
            ignore = (ignore,)

        convert_to_index = lambda x: (
            int(x)
            if isinstance(x, numbers.Integral)
            else (metadata_map[xs].index if (xs := str(x)) in metadata_map else xs)
        )
        # TODO (sjr) This silently ignores any strings in ignore which are invalid, add
        #            prior step to notify of these
        ignore = tuple(
            filter(lambda x: not isinstance(x, str), (convert_to_index(x) for x in ignore))
        )

        # Let's make sure the primary column (if there is one) is the first trace to be plotted
        column_metadata = sorted(
            (
                cm
                for cm in metadata_map.values()
                if cm.index not in ignore and (not cm.autoplot_ignore if autofilter else True)
            ),
            key=lambda cm: (-cm.primary, cm.index),
        )

        naxes = 1 + (max(cm.autoplot_yaxis for cm in column_metadata) if column_metadata else 0)
        if naxes > 2:  # TODO (sjr) Need to plot on sub-plots if this is the case
            raise NotImplementedError()

        if fig is None:
            fig = plt.figure()

        def _make_label(ylabel, idx):
            label = ""
            if output.label:
                label += output.label + " ("
            if ylabel:
                label += ylabel
            else:
                label += self.series_labels[idx]
            if output.label:
                label += ")"
            return label

        # TODO (sjr) Need to implement some smart way of applying colors and styles to the lines
        #            plotted below. Probably need to do add some stuff to metadata map for this.

        x = self.x
        if column_metadata:
            for cm in filter(lambda cm_: cm_.autoplot_yaxis == 0, column_metadata):
                y = self.y[:, cm.index]
                plt.plot(x, y, label=_make_label(cm.label, cm.index))

            if naxes > 1:
                ax1 = plt.gca()
                ax2 = plt.twinx()

                for cm in filter(lambda cm_: cm_.autoplot_yaxis == 1, column_metadata):
                    y = self.y[:, cm.index]
                    ax2.plot(x, y, label=_make_label(cm.label, cm.index))

                plt.sca(ax1)
        else:
            logger.warn(
                "No column metadata are defined yet for analyses of type %s, defaulting to dumb plotting",
                output.analysis_type.name,
            )
            for i in range(self.num_series):
                y = self.y[:, i]
                plt.plot(x, y, label=_make_label(None, i))

        plt.xlabel(self.xlabel)
        plt.ylabel(self.ylabel)
        if show_title:
            if isinstance(show_title, str):
                plt.title(show_title)
            else:
                plt.title(self.name)

        plt.grid(which="both", axis="both", alpha=grid_alpha)
        plt.legend()
        plt.autoscale(enable=True, tight=tight_autoscale)

        return fig


class DataGrid:
    """Data container for grid results."""

    def __init__(self, TheGrid, output):
        """Construct the grid."""
        self.__TheGrid = TheGrid
        self.__values = np.array(self.TheGrid.Values)

        self.__dx = float(self.TheGrid.Dx)
        self.__dy = float(self.TheGrid.Dy)
        self.__nx = int(self.TheGrid.Nx)
        self.__ny = int(self.TheGrid.Ny)
        self.__xmin = float(self.TheGrid.MinX)
        self.__xmax = self.xmin + (self.nx - 1) * self.dx
        self.__ymin = float(self.TheGrid.MinY)
        self.__ymax = self.ymin + (self.ny - 1) * self.dy

        self.__xlabel = str(self.TheGrid.XLabel)
        self.__ylabel = str(self.TheGrid.YLabel)
        self.__zlabel = str(output.TheResults.MetaData.FeatureDescription)
        self.__name = str(self.TheGrid.Description)
        self.__output_ref = weakref.ref(output)

    @property
    @raise_if_disconnected
    def TheGrid(self):
        """The underlying ZOS-API grid data object.

        Type: ``ZOSAPI.Analysis.Data.IAR_DataGrid``
        """
        return self.__TheGrid

    @property
    def description(self):
        """String describing what this data grid represents."""
        return f"{self.zlabel}, {self.__name}"

    @property
    def dx(self):
        """Grid spacing in x-direction."""
        return self.__dx

    @property
    def dy(self):
        """Grid spacing in y-direction."""
        return self.__dy

    @property
    def extent(self):
        """Extent of the grid as a :class:`numpy.ndarray`.

        Equal to: [xmin, xmax, ymin, ymax].
        """
        return np.array([self.xmin, self.xmax, self.ymin, self.ymax])

    @property
    def mesh(self):
        """A mesh-grid of the underlying grid data coordinates."""
        return np.mgrid[self.xmin : self.xmax : self.nx * 1j, self.ymin : self.ymax : self.ny * 1j]

    @property
    def name(self):
        """Name of the data series."""
        return self.__name

    @property
    def nx(self):
        """Number of elements along x-direction."""
        return self.__nx

    @property
    def ny(self):
        """Number of elements along y-direction."""
        return self.__ny

    @property
    def shape(self):
        """Resolution of the grid, equivalent to (nx, ny)."""
        return self.nx, self.ny

    @property
    def xlabel(self):
        """Description label for the x-axis data."""
        return self.__xlabel

    @property
    def ylabel(self):
        """Description label for the y-axis data."""
        return self.__ylabel

    @property
    def zlabel(self):
        """Description label for the z-axis data (i.e. the results)."""
        return self.__zlabel

    @property
    def xmin(self):
        """Smallest grid coordinate along x-axis."""
        return self.__xmin

    @property
    def xmax(self):
        """Largest grid coordinate along x-axis."""
        return self.__xmax

    @property
    def ymin(self):
        """Smallest grid coordinate along y-axis."""
        return self.__ymin

    @property
    def ymax(self):
        """Largest grid coordinate along y-axis."""
        return self.__ymax

    @property
    def Z(self):
        """The results as a 2D :class:`numpy.ndarray`."""
        return self.__values

    def plot(self, fig=None, norm=None, cmap=None):
        """Automated plotting of the data grid.

        Parameters
        ----------
        fig : :class:`matplotlib.Figure`, default = None
            An optional existing figure handle to use for plotting.

        norm : Normalize, default = None
            Normalization instance to pass to ``imshow``.

        cmap : str | Colormap, default = None
            Colormap to pass to ``imshow``.

        Returns
        -------
        fig : :class:`matplotlib.Figure`
            The figure handle on which the plotting took place. If ``fig`` was given as an argument
            then this will be the same object, with the modifications from this method applied to it,
            otherwise it will be a new Figure instance.
        """
        import matplotlib.pyplot as plt

        if fig is None:
            fig = plt.Figure()

        surf = plt.imshow(self.Z, extent=self.extent, origin="lower", norm=norm, cmap=cmap)
        plt.colorbar(surf, label=self.zlabel)

        plt.xlabel(self.xlabel)
        plt.ylabel(self.ylabel)
        if output := self.__output_ref():
            if output.label:
                plt.title(output.label)

        return fig
