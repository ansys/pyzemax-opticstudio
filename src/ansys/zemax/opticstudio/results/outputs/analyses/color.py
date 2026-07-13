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

"""Color aberration output classes."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Literal, Optional, Union

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity
from ....enums.analyses import AnalysisType
from ....sysdata.wavelength import Wavelength, WavelengthData
from ....utilities._type_aliases import (
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    DoubleOrStructArrayQuantityTy,
)
from ....utilities.plotting import auto_process_figure, get_fig_ax, has_dark_background
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure


@dataclass(frozen=True, eq=False)
class LateralColorExecMetadata(BaseExecMetadata):
    """Metadata for Lateral Color analysis executions."""

    mode: Literal["Shortest-Longest Wavelengths Difference", "Polychromatic"]
    waves: dict[str, WavelengthData]
    units: PlainUnit
    included_airy: bool

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "waves": "Wavelengths",
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("waves", "units", "included_airy")

    @property
    def is_afocal_mode(self) -> bool:
        """Whether the output is from an afocal system."""
        return self.units.dimensionless


class LateralColorOutput(AnalysisOutput[LateralColorExecMetadata]):
    """Analysis results class for Lateral Color analysis executions."""

    def __init__(self, TheResults, metadata: LateralColorExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(TheResults, AnalysisType.LateralColor, metadata, *args, **kwargs)

        if self.metadata.mode == "Polychromatic":
            dtypes = [(wave, float) for wave in self.metadata.waves]
            if self.metadata.included_airy:
                dtypes.extend([("airy+", float), ("airy-", float)])
            num_entries = len(dtypes)
            dtypes = np.dtype(dtypes)
        else:
            if not self.metadata.included_airy:
                dtypes = float
                num_entries = 1
            else:
                dtypes = np.dtype([("lateral", float), ("airy+", float), ("airy-", float)])
                num_entries = 3

        assert len(self.TheResults.DataSeries) == 1
        Series = self.TheResults.DataSeries[0]
        self._x: DoubleArrayTy = np.array(Series.XData.Data)
        num_points = self._x.size

        assert Series.YData.Rows == num_points
        assert Series.YData.Cols == num_entries
        y = np.zeros(num_points, dtype=dtypes)

        ydata = np.array(Series.YData.Data)
        if dtypes == float:
            y[:] = ydata[:, 0]
        else:
            assert isinstance(dtypes, np.dtype)
            assert dtypes.names is not None
            for i, wave_name in enumerate(dtypes.names):
                y[wave_name][:] = ydata[:, i]

        self._y: DoubleOrStructArrayQuantityTy = Quantity(y, self.units_y)

    def __getitem__(self, key: Wavelength | str) -> DoubleArrayQuantityTy:
        """Get Lateral Color, or Airy disk, data by wavelength object or name.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            This can be: a wavelength object or the name of a wavelength, or "airy+" / "airy-" for
            the Airy disk data (if included in the output).

        Returns
        -------
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The array containing the relevant data, as outlined above.

        Raises
        ------
        TypeError
            If the key is not a Wavelength object or a string.
        KeyError
            If the key does not correspond to any data in the output.
        """
        if not isinstance(key, (Wavelength, str)):
            raise TypeError("Expected key to be a Wavelength object or a string.")

        if isinstance(key, Wavelength):
            key = key.name

        return self.y[key]  # pyright: ignore[reportIndexIssue]

    @property
    def labels(self) -> list[str]:
        """A list of labels for each wavelength."""
        own_label = f" [{self.name}]" if self.name else ""

        if self.metadata.mode == "Polychromatic":
            labels = [wave.description + own_label for wave in self.metadata.waves.values()]
        else:
            short_wave, long_wave = self.metadata.waves.values()
            labels = [f"{short_wave.description} - {long_wave.description} difference"]

        return labels

    @property
    def description(self) -> str:
        """Description of the output."""
        return "Lateral Color versus Field Height"

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return "Normalized distance to entrance pupil edge"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        if self.metadata.is_afocal_mode:
            return f"Angle between chief rays [{self.units_y:~P}]"
        return f"Distance between chief rays intercepts [{self.units_y:~P}]"

    @property
    def x(self) -> DoubleArrayTy:
        """The values for the normalized distance to entrance pupil edge."""
        return self._x.copy()

    @property
    def y(self) -> DoubleOrStructArrayQuantityTy:
        """The lateral color data for each wavelength (or extremes), and possible Airy disk data.

        This represents different data in focal, afocal systems:

        - Focal: distance between chief ray intercepts.
        - Afocal: angle between chief rays.
        """
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def units_y(self) -> PlainUnit:
        """Units of the y data."""
        return self.metadata.units

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        return self.keys()

    def get(self, key: Wavelength | str) -> DoubleArrayQuantityTy | None:
        """Retrieve the Lateral Color, or Airy disk, data for a given wavelength or name.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            This can be: a wavelength object or the name of a wavelength, or "airy+" / "airy-" for
            the Airy disk data (if included in the output).

        Returns
        -------
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`] | None
            The array containing the relevant data, as outlined above. If the output does
            not hold data corresponding to `key`, then `None` will be returned instead.
        """
        try:
            return self[key]
        except KeyError:
            return None

    def has_wave_data(self, wave: Wavelength | str) -> bool:
        """Check whether the output holds data for the specified wavelength or its name.

        Parameters
        ----------
        wave : :class:`.Wavelength` | str
            The wave object, or name of the wave, to query this object for.

        Returns
        -------
        flag : bool
            True if the output holds data for the given wave, False otherwise.
        """
        if isinstance(wave, Wavelength):
            wave = wave.name

        return wave in self._y.m.dtype.names  # pyright: ignore[reportOperatorIssue]

    def keys(self) -> tuple[str, ...]:
        """Retrieve the entry names of the structured array :attr:`LateralColorOutput.y`."""
        return self._y.m.dtype.names or ()

    def _pre_cycle_or_scan_plot_hook(self, param_name: str):
        fig, ax = get_fig_ax()
        ax = fig.gca()

        # Specify inf zorder to ensure the vertical line is plotted above any data points
        ax.axvline(0, color="w" if has_dark_background() else "k", zorder=np.inf)
        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        return fig

    def __cycle_or_scan_plot_hook_base(self, fig: "Figure", color: tuple[float, float, float, float]):
        ax = fig.gca()

        keys = self.keys()
        if not keys:
            ax.plot(self._y.m, self._x, color=color)
        else:
            wave_name = keys[0]
            ax.plot(self._y.m[wave_name], self._x, color=color)  # type: ignore

    def _cycle_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamCycleSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def _scan_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamScanSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        cmap: Optional[Union[str, "Colormap"]] = None,
        tight_autoscale: bool = True,
        **_,
    ) -> tuple["Figure", "Axes"]:
        """Plot the Lateral Color output results on a single figure.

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

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself. This will be sampled from
            to plot the individual wavelength data traces.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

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
        import matplotlib.pyplot as plt

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        keys = self.keys()
        if not keys:
            keys = ("__auto_y__",)

        cmap_ = plt.get_cmap(cmap, len(keys) - (2 if self.metadata.included_airy else 0))
        colors: list[tuple[float, float, float, float] | str] = [cmap_(i) for i in range(cmap_.N)]
        if self.metadata.included_airy:
            colors.extend(["w" if has_dark_background() else "k"] * 2)

        default_lw = plt.rcParams["lines.linewidth"]
        ax_x_max = 0
        for entry_name, label, color in zip(keys, self.labels, colors):
            y = self._y.m if entry_name == "__auto_y__" else self._y.m[entry_name]  # type: ignore
            ax_x_max = max(ax_x_max, np.max(np.abs(y)))

            if "airy" in entry_name:
                ls = "--"
                lw = max(1, 0.5 * default_lw)
            else:
                ls = "-"
                lw = default_lw
            ax.plot(y, self._x, color=color, lw=lw, ls=ls, label=label)

        if self.metadata.included_airy:
            ax.fill_betweenx(
                self._x,
                self._y.m["airy+"],  # type: ignore
                self._y.m["airy-"],  # type: ignore
                color="gray",
                alpha=0.5,
                label="Airy Disk",
            )

        ax.set_xlim(-ax_x_max, ax_x_max)

        ax.set_xlabel(self.ylabel)
        ax.set_ylabel(self.xlabel)
        ax.legend()

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        ax.autoscale(enable=True, axis="y", tight=tight_autoscale)

        return fig, ax


@dataclass(frozen=True, eq=False)
class ChromaticFocalShiftExecMetadata(BaseExecMetadata):
    """Metadata for Chromatic Focal Shift analysis executions."""

    ref_wave: WavelengthData
    pupil_zone: float
    units: PlainUnit

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "ref_wave": "Reference Wavelength",
    }

    _exclude_from_auto_str = ("units",)

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("units",)


class ChromaticFocalShiftOutput(AnalysisOutput[ChromaticFocalShiftExecMetadata]):
    """Analysis results class for Chromatic Focal Shift analysis executions."""

    def __init__(self, TheResults, metadata: ChromaticFocalShiftExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(TheResults, AnalysisType.FocalShiftDiagram, metadata, *args, **kwargs)

        assert len(self.TheResults.DataSeries) == 1
        Series = self.TheResults.DataSeries[0]
        self._x: DoubleArrayQuantityTy = Quantity(np.array(Series.XData.Data), self.units_x)
        num_points = self._x.m.size

        assert Series.YData.Rows == num_points
        assert Series.YData.Cols == 1
        y = np.zeros(num_points)
        y[:] = np.array(Series.YData.Data)[:, 0]

        self._y: DoubleArrayQuantityTy = Quantity(y, self.units_y)

    @property
    def description(self) -> str:
        """Description of the output."""
        return "Chromatic Focal Shift"

    @property
    def labels(self) -> list[str]:
        """A list of labels for each result series."""
        own_label = f" [{self.name}]" if self.name else ""
        return [self.description + own_label]

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return f"Focal Shift [{self.units_y:~P}]"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return f"Wavelength [{self.units_x:~P}]"

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The wavelength values."""
        return self._x.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """The focal shift values."""
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x data."""
        return self.metadata.ref_wave.wavelength.units

    @property
    def units_y(self) -> PlainUnit:
        """Units of the y data."""
        return self.metadata.units

    def _pre_cycle_or_scan_plot_hook(self, param_name: str):
        fig, ax = get_fig_ax()
        ax = fig.gca()

        # Specify inf zorder to ensure the vertical line is plotted above any data points
        ax.axvline(0, color="w" if has_dark_background() else "k", zorder=np.inf)
        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        return fig

    def __cycle_or_scan_plot_hook_base(self, fig: "Figure", color: tuple[float, float, float, float]):
        ax = fig.gca()
        ax.plot(self._y.m, self._x.m, color=color)

    def _cycle_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamCycleSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def _scan_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamScanSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        tight_autoscale: bool = False,
        **_,
    ) -> tuple["Figure", "Axes"]:
        """Plot the Chromatic Focal Shift output results on a single figure.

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

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        ax.plot(self._y.m, self._x.m)
        ax.axvline(0, color="w" if has_dark_background() else "k")

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        if tight_autoscale:
            ax.autoscale(enable=True, axis="both", tight=tight_autoscale)
        else:
            max_shift = np.max(np.abs(self._y.m))
            ax.set_xlim(-max_shift, max_shift)
            ax.autoscale(enable=True, axis="y", tight=True)

        return fig, ax
