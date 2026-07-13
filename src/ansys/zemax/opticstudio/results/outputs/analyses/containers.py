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

"""Classes wrapping data containers of the underlying ZOS-API."""

import logging
from typing import TYPE_CHECKING, Any, Literal, Sequence

import numpy as np

from ....utilities._type_aliases import DoubleArrayTy
from ....utilities.misc import is_iterable
from ....utilities.net import raise_if_disconnected
from ....utilities.plotting import auto_plot_output_2D_data, auto_process_figure, get_fig_ax

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

logger = logging.getLogger(__name__)


class DataSeries:
    """Data container for line series results.

    Holds an array of x-axis values, and a matrix of 1D y-axis results. This matrix can also just be a single
    column vector, if the analysis which produced this object only generates a single 1D array of results.
    """

    def __init__(self, TheSeries, description: str):
        """Construct the series."""
        self.__TheSeries = TheSeries
        self.__xdata: DoubleArrayTy = np.array(self.TheSeries.XData.Data)
        self.__ydata: DoubleArrayTy = np.array(self.TheSeries.YData.Data)
        self.__num_series: int = int(self.TheSeries.NumSeries)
        self.__xlabel = str(self.TheSeries.XLabel)
        self.__ylabel = description
        self.__name = str(self.TheSeries.Description)
        self.__series_labels = tuple(str(label) for label in self.TheSeries.SeriesLabels)

    def __getstate__(self):
        """Copy object state with underlying API attributes removed."""
        state = self.__dict__.copy()

        api_attrs = tuple(filter(lambda name: "The" in name, state.keys()))
        for attr_name in api_attrs:
            del state[attr_name]

        return state

    def __setstate__(self, state):
        """Restore instance attributes."""
        self.__dict__.update(state)
        self.__TheSeries = None

    def __getitem__(self, key: str | int) -> DoubleArrayTy:
        """Retrieve the data column by named key or index.

        Parameters
        ----------
        key : str | int
            The name of the data column (as defined in :attr:`.DataSeries.keys`),
            or the direct integer index of the column.
        """
        try:
            key = self.series_labels.index(key)
        except ValueError:
            pass

        key = int(key)
        if key >= self.num_series:
            raise ValueError()

        return self.y[:, key]

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        return self.series_labels

    @property
    def description(self) -> str:
        """String describing what this data series represents."""
        return f"{self.ylabel}, {self.name}"

    @property
    def name(self) -> str:
        """Name of the data series."""
        return self.__name

    @property
    def num_series(self) -> int:
        """Number of data columns in the y-data."""
        return self.__num_series

    @property
    def series_labels(self) -> tuple[str, ...]:
        """Description labels for each data column."""
        return self.__series_labels

    @property
    def x(self) -> DoubleArrayTy:
        """The x-axis data as a :class:`numpy.ndarray`."""
        return self.__xdata

    @property
    def y(self) -> DoubleArrayTy:
        """The full y-axis data (all columns) as a :class:`numpy.ndarray`."""
        return self.__ydata

    @property
    def xlabel(self) -> str:
        """Description label for the x-axis data."""
        return self.__xlabel

    @property
    def ylabel(self) -> str:
        """Description label for the y-axis data."""
        return self.__ylabel

    @property
    @raise_if_disconnected
    def TheSeries(self) -> Any:
        """The underlying ZOS-API series data object.

        Type: ``ZOSAPI.Analysis.Data.IAR_DataSeries``
        """
        return self.__TheSeries

    @auto_process_figure()
    def plot(
        self,
        fig=None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        only_columns: Sequence[int] | None = None,
        append_label: str | None = None,
        tight_autoscale: bool = True,
        **_,
    ) -> tuple["Figure", "Axes"]:
        """Automated plotting for the data-series.

        Parameters
        ----------
        fig : :class:`matplotlib.Figure` | None
            A pre-existing figure to plot the results onto. The current axis of this figure will
            be used.

            Default: None, such that a new figure is created.

        header : str | bool
            A custom Figure super-title, or flag indicating whether to use default header.

            Default: True, such that the default header is used.

        title : str | bool
            A custom Axes title string, or flag indicating whether to use default title.

            Default: True, such that the default title is used.

        show : bool
            Whether to display the resulting figure. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots will automatically
            be shown anyway after the execution of a cell.

            Default: True

        only_columns : Sequence[int] | None
            A list of column indices to plot. By default, all columns are plotted.

            Default: None, such that all columns are plotted.

        append_label : str | None
            An optional string to append to the end of each data series label in the legend. This
            can be useful to differentiate data series when plotting only a subset of the columns, or
            when plotting multiple :class:`.DataSeries` objects on the same axes.

            Default: None, such that the original labels are not modified.

        tight_autoscale : bool
            See the `tight` argument in :meth:`matplotlib.Axes.autoscale`.

            Default: True

        Returns
        -------
        fig : :class:`matplotlib.Figure`
            The figure object.

        ax : :class:`matplotlib.Axes`
            The corresponding axes object(s).
        """
        from matplotlib.axes import Axes
        from matplotlib.figure import Figure

        fig, ax = get_fig_ax(fig)
        assert isinstance(fig, Figure)
        assert isinstance(ax, Axes)

        if only_columns is None:
            only_columns_ = range(self.num_series)
        else:
            if not is_iterable(only_columns):
                only_columns_ = (only_columns,)
            else:
                only_columns_ = only_columns

        if not append_label:
            append_label = ""
        else:
            append_label = f" ({append_label})"

        x = self.x
        for i in range(self.num_series):
            if i in only_columns_:
                y = self.y[:, i]
                ax.plot(x, y, label=self.series_labels[i] + append_label)

        if self.xlabel and self.xlabel.casefold() != "none":
            ax.set_xlabel(self.xlabel)
        if self.ylabel and self.ylabel.casefold() != "none":
            ax.set_ylabel(self.ylabel)

        if title == True:
            title = self.name
        if title:
            ax.set_title(title)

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

    def __getstate__(self):
        """Copy object state with underlying API attributes removed."""
        state = self.__dict__.copy()

        api_attrs = tuple(filter(lambda name: "The" in name, state.keys()))
        for attr_name in api_attrs:
            del state[attr_name]

        return state

    def __setstate__(self, state):
        """Restore instance attributes."""
        self.__dict__.update(state)
        self.__TheGrid = None

    @property
    def description(self) -> str:
        """String describing what this data grid represents."""
        return f"{self.zlabel}, {self.__name}"

    @property
    def dx(self) -> float:
        """Grid spacing in x-direction."""
        return self.__dx

    @property
    def dy(self) -> float:
        """Grid spacing in y-direction."""
        return self.__dy

    @property
    def extent(self) -> DoubleArrayTy:
        """Extent of the grid as a :class:`numpy.ndarray`.

        Equal to: [xmin, xmax, ymin, ymax].
        """
        return np.array([self.xmin, self.xmax, self.ymin, self.ymax])

    @property
    def mesh(self) -> DoubleArrayTy:
        """A mesh-grid of the underlying grid data coordinates."""
        return np.mgrid[self.xmin : self.xmax : self.nx * 1j, self.ymin : self.ymax : self.ny * 1j]

    @property
    def name(self) -> str:
        """Name of the data series."""
        return self.__name

    @property
    def nx(self) -> int:
        """Number of elements along x-direction."""
        return self.__nx

    @property
    def ny(self) -> int:
        """Number of elements along y-direction."""
        return self.__ny

    @property
    def shape(self) -> tuple[int, int]:
        """Resolution of the grid, equivalent to (nx, ny)."""
        return self.nx, self.ny

    @property
    def xlabel(self) -> str:
        """Description label for the x-axis data."""
        return self.__xlabel

    @property
    def ylabel(self) -> str:
        """Description label for the y-axis data."""
        return self.__ylabel

    @property
    def zlabel(self) -> str:
        """Description label for the z-axis data (i.e. the results)."""
        return self.__zlabel

    @property
    def xmin(self) -> float:
        """Smallest grid coordinate along x-axis."""
        return self.__xmin

    @property
    def xmax(self) -> float:
        """Largest grid coordinate along x-axis."""
        return self.__xmax

    @property
    def ymin(self) -> float:
        """Smallest grid coordinate along y-axis."""
        return self.__ymin

    @property
    def ymax(self) -> float:
        """Largest grid coordinate along y-axis."""
        return self.__ymax

    @property
    def z(self) -> DoubleArrayTy:
        """The results as a 2D :class:`numpy.ndarray`."""
        return self.__values

    @property
    @raise_if_disconnected
    def TheGrid(self) -> Any:
        """The underlying ZOS-API grid data object.

        Type: ``ZOSAPI.Analysis.Data.IAR_DataGrid``
        """
        return self.__TheGrid

    @auto_process_figure()
    def plot(
        self,
        fig=None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        plot_type: Literal["image", "surface", "contour", "contourf"] = "image",
        log: bool = False,
        cmap: str | None = None,
        **_,
    ) -> tuple["Figure", "Axes"]:
        """Automated plotting of the data grid.

        Parameters
        ----------
        fig : :class:`matplotlib.Figure` | None
            A pre-existing figure to plot the results onto. The current axis of this figure will
            be used.

            Default: None, such that a new figure is created.

        header : str | bool
            A custom Figure super-title, or flag indicating whether to use default header.

            Default: True, such that the default header is used.

        title : str | bool
            A custom Axes title string, or flag indicating whether to use default title.

            Default: True, such that the default title is used.

        show : bool
            Whether to display the resulting figure. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots will automatically
            be shown anyway after the execution of a cell.

            Default: True

        plot_type : Literal["image", "surface", "contour", "contourf"]
            Type of plot to display.

            Default: "image", such that :func:`matplotlib.pyplot.imshow` is used.

        log : bool
            Whether to apply a logarithmic normalization to the data values before plotting.

            Default: False

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        Returns
        -------
        fig : :class:`matplotlib.Figure`
            The figure object.

        ax : :class:`matplotlib.Axes`
            The corresponding axes object(s).

        """
        from matplotlib.axes import Axes

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        ax, _ = auto_plot_output_2D_data(self, ax, plot_type=plot_type, log=log, cmap=cmap)

        if self.xlabel and self.xlabel.casefold() != "none":
            ax.set_xlabel(self.xlabel)
        if self.ylabel and self.ylabel.casefold() != "none":
            ax.set_ylabel(self.ylabel)

        if title == True:
            title = self.name
        if title:
            ax.set_title(title)

        return fig, ax
