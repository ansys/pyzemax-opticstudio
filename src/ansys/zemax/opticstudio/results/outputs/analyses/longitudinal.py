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

"""Longitudinal aberration output classes."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Optional, Union

import numpy as np

from .... import Quantity, Unit
from ....enums.analyses import AnalysisType
from ....sysdata.wavelength import Wavelength, WavelengthData
from ....utilities._type_aliases import DoubleArrayQuantityTy, DoubleArrayTy, StructArrayQuantityTy
from ....utilities.plotting import auto_process_figure, get_fig_ax, has_dark_background
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure


@dataclass(frozen=True, eq=False)
class LongitudinalAberrationExecMetadata(BaseExecMetadata):
    """Metadata for Longitudinal Aberration analysis executions."""

    waves: dict[str, WavelengthData]
    units: Unit

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "waves": "Wavelengths",
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("waves", "units")

    @property
    def is_afocal_mode(self) -> bool:
        """Whether the output is from an afocal system."""
        return self.units.dimensionality["[length]"] == -1


class LongitudinalAberrationOutput(AnalysisOutput[LongitudinalAberrationExecMetadata]):
    """Analysis results class for Longitudinal Aberration analysis executions."""

    def __init__(self, TheResults, metadata: LongitudinalAberrationExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults,
            AnalysisType.LongitudinalAberration,
            metadata,
            *args,
            **kwargs,
        )

        dtypes = np.dtype([(wave, float) for wave in self.metadata.waves])

        assert len(self.TheResults.DataSeries) == 1
        Series = self.TheResults.DataSeries[0]
        self._x: DoubleArrayTy = np.array(Series.XData.Data)
        num_points = self._x.size

        assert Series.YData.Rows == num_points
        assert Series.YData.Cols == len(self.metadata.waves)
        y = np.zeros(num_points, dtype=dtypes)

        ydata = np.array(Series.YData.Data)
        for i, wave_name in enumerate(dtypes.names):  # pyright: ignore[reportArgumentType]
            y[wave_name][:] = ydata[:, i]

        self._y: StructArrayQuantityTy = Quantity(y, self.units_y)

    def __getitem__(self, key: Wavelength | str) -> DoubleArrayQuantityTy:
        """Get Longitudinal Aberration data by wavelength object or name.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            This can be: a wavelength object or the name of a wavelength.

        Returns
        -------
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The array containing the relevant data, as outlined above.

        Raises
        ------
        KeyError
            If `key` is not a valid wavelength object or name corresponding to the data in this
            output.

        TypeError
            If `key` is not a :class:`.Wavelength` or a string.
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
        return [wave.description + own_label for wave in self.metadata.waves.values()]

    @property
    def description(self) -> str:
        """Description of the output."""
        return "Longitudinal Aberration versus Pupil Height"

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return "Normalized distance to entrance pupil edge"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        if self.metadata.is_afocal_mode:
            return f"Power required to collimate rays [{self.units_y:~P}]"
        return f"Distance from image surface to zonal marginal ray focus [{self.units_y:~P}]"

    @property
    def x(self) -> DoubleArrayTy:
        """The values for the normalized distance to entrance pupil edge."""
        return self._x.copy()

    @property
    def y(self) -> StructArrayQuantityTy:
        """The Longitudinal Aberration data for each wavelength.

        This represents different data in focal, afocal systems:

        - Focal: distance from image surface to the point where the ray crosses the optical axis.
        - Afocal: diopters of power required to bring the rays to collimation.
        """
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def units_y(self) -> Unit:
        """Units of the y data."""
        return self.metadata.units

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        return self.keys()

    def get(self, key: Wavelength | str) -> DoubleArrayQuantityTy | None:
        """Retrieve the Longitudinal Aberration data for a given wavelength or its name.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            This can be: a wavelength object or the name of a wavelength.

        Returns
        -------
        out : :class:`numpy.ndarray` | None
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

        return wave in self.keys()

    def keys(self) -> tuple[str, ...]:
        """Retrieve the entry names of the structured array :attr:`LongitudinalAberrationOutput.y`."""
        return self._y.m.dtype.names or ()

    def _pre_cycle_or_scan_plot_hook(self, param_name: str):
        fig, ax = get_fig_ax()
        ax = fig.gca()

        # Specify inf zorder to ensure the vertical line is plotted above any data points
        ax.axvline(0, color="w" if has_dark_background() else "k", zorder=np.inf)
        ax.set_xlabel(self.ylabel)
        ax.set_ylabel(self.xlabel)

        return fig

    def __cycle_or_scan_plot_hook_base(self, fig: "Figure", color: tuple[float, float, float, float]):
        ax = fig.gca()

        wave_name = self.keys()[0]
        ax.plot(self._y.m[wave_name], self._x, color=color)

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
        """Plot the Longitudinal Aberration output results on a single figure.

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
        cmap_ = plt.get_cmap(cmap, len(keys))
        colors = [cmap_(i) for i in range(cmap_.N)]

        ax_x_max = 0
        for wave_name, label, color in zip(keys, self.labels, colors):
            ax_x_max = max(ax_x_max, np.max(np.abs(self._y.m[wave_name])))
            ax.plot(self._y.m[wave_name], self._x, color=color, label=label)

        ax.axvline(0, color="w" if has_dark_background() else "k")
        ax.set_xlim(-2 * ax_x_max, 2 * ax_x_max)

        ax.set_xlabel(self.ylabel)
        ax.set_ylabel(self.xlabel)
        ax.legend()

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        ax.autoscale(enable=True, axis="y", tight=tight_autoscale)

        return fig, ax
