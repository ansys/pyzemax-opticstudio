"""Classes wrapping data containers of the underlying ZOS-API."""

import numbers
import weakref

import numpy as np

from ..utilities.misc import is_iterable


class DataSeries:
    """Data container for line series results.

    Holds an array of x-axis values, and a matrix of 1D y-axis results. This matrix can also just be a single
    column vector, if the analysis which produced this object only generates a single 1D array of results.
    """

    def __init__(self, COM_series, output):
        """Construct the series."""
        self.__COM_series = COM_series
        self.__xdata = np.array(self.COM_series.XData.Data)
        self.__ydata = np.array(self.COM_series.YData.Data)
        self.__output_ref = weakref.ref(output)

    def __getitem__(self, key: str | int):
        """Retrieve the data column by named key or index.

        Parameters
        ----------
        key : str | int
            The name of the data column (as defined in :attr:`.DataSeries.column_names`),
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

        try:
            key = int(key)
        except ValueError:
            pass

        # TODO (sjr) Boundary checks
        return self.y[:, key]

    @property
    def COM_series(self):
        """The underlying ZOS-API series data object."""
        return self.__COM_series

    @property
    def column_names(self) -> tuple[str]:
        """The 'names' of each column of the :attr:`.DataSeries.y` data.

        These can be used to query this DataSeries object like a dict, i.e. get the column data
        corresponding to the name of a column.
        """
        if output := self.__output_ref():
            return tuple(output.column_metadata.keys())

        return tuple()

    @property
    def x(self):
        """The x-axis data as a :class:`numpy.ndarray`."""
        return self.__xdata

    @property
    def y(self):
        """The full y-axis data (all columns) as a :class:`numpy.ndarray`."""
        return self.__ydata

    def plot(self, fig=None, autofilter=True, ignore=None, tight_autoscale=True, grid_alpha=0.5):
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
            names as per :attr:`.DataSeries.column_names`.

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

        from .output import Output

        output: Output = self.__output_ref()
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
        ignore = filter(lambda x: not isinstance(x, str), (convert_to_index(x) for x in ignore))

        # Let's make sure the primary column (if there is one) is the first trace to be plotted
        column_metadata = sorted(
            (
                cm
                for cm in metadata_map.values()
                if cm.index not in ignore and (not cm.autoplot_ignore if autofilter else True)
            ),
            key=lambda cm: (-cm.primary, cm.index),
        )

        # TODO (sjr) Check column_metadata for entries with different autoplot_yaxis values, and
        #            separate these into their own lists. These can then be plotted on different
        #            axes. If there are just two different lists can use plt.twinx(), otherwise
        #            will need to use subplots.

        if fig is None:
            fig = plt.figure()

        x = self.x
        for cm in column_metadata:
            y = self.y[:, cm.index]
            plt.plot(x, y, label=f"{output.label} ({cm.label})")

        plt.grid(which="both", axis="both", alpha=grid_alpha)
        plt.legend()
        plt.autoscale(enable=True, tight=tight_autoscale)

        return fig


class DataGrid:
    """Data container for grid results."""

    def __init__(self, COM_grid):
        """Construct the grid."""
        self.__COM_grid = COM_grid
        self.__values = np.array(self.COM_grid.Values)

        # NOTE (sjr) It is important for us to copy as much info as possible from
        #            the COM object to this Python object, such that the latter
        #            can still be used (as part of Output and Solution instances)
        #            after the connection to the ZOS-API is closed (which renders the
        #            COM object invalid / unusable).
        self.__dx = self.COM_grid.Dx
        self.__dy = self.COM_grid.Dy
        self.__nx = self.COM_grid.Nx
        self.__ny = self.COM_grid.Ny
        self.__xmin = self.COM_grid.MinX
        self.__xmax = self.xmin + (self.nx - 1) * self.dx
        self.__ymin = self.COM_grid.MinY
        self.__ymax = self.ymin + (self.ny - 1) * self.dy

    @property
    def COM_grid(self):
        """The underlying ZOS-API grid data object."""
        return self.__COM_grid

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

    def plot(self, fig=None, label=None, norm=None, cmap=None):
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
        plt.colorbar(surf, label=label)

        return fig
