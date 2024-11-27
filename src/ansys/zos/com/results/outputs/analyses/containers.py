"""Classes wrapping data containers of the underlying ZOS-API."""

import logging
from typing import Iterable

import numpy as np

from ....utilities.com import raise_if_disconnected
from ....utilities.misc import is_iterable
from ....utilities.plotting import auto_process_figure, make_scaled_colorbar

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

    def __init__(self, TheSeries, description: str):
        """Construct the series."""
        self.__TheSeries = TheSeries
        self.__xdata = np.array(self.TheSeries.XData.Data)
        self.__ydata = np.array(self.TheSeries.YData.Data)
        self.__num_series = int(self.TheSeries.NumSeries)
        self.__xlabel = str(self.TheSeries.XLabel)
        self.__ylabel = description
        self.__name = str(self.TheSeries.Description)
        self.__series_labels = tuple(str(label) for label in self.TheSeries.SeriesLabels)

    def __getitem__(self, key: str | int):
        """Retrieve the data column by named key or index.

        Parameters
        ----------
        key : str | int
            The name of the data column (as defined in :attr:`.DataSeries.keys`),
            or the direct integer index of the column.
        """
        try:
            key = self.keys.index(key)
        except ValueError:
            pass

        key = int(key)
        if key >= self.num_series:
            raise ValueError()

        return self.y[:, key]

    def _ipython_key_completions_(self):
        return self.keys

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
        return self.series_labels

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

    @auto_process_figure()
    def plot(
        self,
        fig=None,
        title: str | bool = True,
        show: bool = True,
        only_columns: Iterable[int] = None,
        append_label: str = None,
        tight_autoscale: bool = True,
        grid_alpha: float = 0.5,
        **kwargs,
    ):
        """Automated plotting for the data-series.

        .. note ::

            See :meth:`.Output.plot` for details on the arguments `fig`, `title`, `show`; and
            on the return values.

        Parameters
        ----------
        tight_autoscale : bool
            Passed to the ``tight`` argument of :meth:`matplotlib.axes.Axes.autoscale`.

            Default: True

        grid_alpha : float
            Alpha value of the grid (0 = fully transparent, 1 = opaque).

            Default: 0.5
        """
        import matplotlib.pyplot as plt

        if fig is None:
            fig, ax = plt.subplots()
        else:
            if not isinstance(fig, plt.Figure):
                raise TypeError()
            ax = fig.gca()

        if only_columns is None:
            only_columns = range(self.num_series)
        if not is_iterable(only_columns):
            only_columns = (only_columns,)

        if not append_label:
            append_label = ""
        else:
            append_label = f" ({append_label})"

        x = self.x
        for i in range(self.num_series):
            if i in only_columns:
                y = self.y[:, i]
                ax.plot(x, y, label=self.series_labels[i] + append_label)

        if self.xlabel and self.xlabel.casefold() != "none":
            ax.set_xlabel(self.xlabel)
        if self.ylabel and self.ylabel.casefold() != "none":
            ax.set_ylabel(self.ylabel)

        if title is None or title == True:
            title = self.name
        elif title:
            ax.set_title(title)

        ax.grid(which="both", axis="both", alpha=grid_alpha)
        ax.legend()
        ax.autoscale(enable=True, tight=tight_autoscale)

        return fig, ax


class DataGrid:
    """Data container for grid results."""

    def __init__(self, TheGrid, description: str):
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
        self.__zlabel = description
        self.__name = str(self.TheGrid.Description)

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

    @auto_process_figure()
    def plot(
        self, fig=None, title: str | bool = None, show: bool = True, cmap: str = None, **kwargs
    ):
        """Automated plotting of the data grid.

        .. note ::

            See :meth:`.Output.plot` for details on the arguments `fig`, `title`, `show`; and
            on the return values.

        Parameters
        ----------
        fig : :class:`matplotlib.Figure`, default = None
            An optional existing figure handle to use for plotting.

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
            fig, ax = plt.subplots()
        else:
            if not isinstance(fig, plt.Figure):
                raise TypeError()
            ax = fig.gca()

        surf = ax.imshow(self.Z, extent=self.extent, origin="lower", cmap=cmap)
        make_scaled_colorbar(ax, surf, label=self.zlabel)

        if self.xlabel and self.xlabel.casefold() != "none":
            ax.set_xlabel(self.xlabel)
        if self.ylabel and self.ylabel.casefold() != "none":
            ax.set_ylabel(self.ylabel)

        if title is None or title == True:
            title = self.name
        elif title:
            ax.set_title(title)

        return fig, ax
