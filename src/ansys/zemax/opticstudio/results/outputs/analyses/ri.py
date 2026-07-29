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

"""Relative Illumination output classes."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Literal, Optional, Union

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity, Unit
from ...._typing import TypeVar
from ....enums.analyses import AnalysisType
from ....sysdata.wavelength import WavelengthData
from ....utilities._type_aliases import (
    DoubleArrayQuantityTy,
    DoubleOrStructArrayQuantityTy,
    RealQuantityTy,
    StructArrayQuantityTy,
)
from ....utilities.plotting import (
    auto_process_figure,
    get_fig_ax,
    has_dark_background,
)
from ....utilities.reqs import requires_package
from ....utilities.units import to_quantity
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure


@dataclass(frozen=True, eq=False)
class RelativeIlluminationExecMetadata(BaseExecMetadata):
    """Relative illumination analysis execution metadata."""

    wave: WavelengthData
    scan_type: Literal["+y", "+x", "-y", "-x", "+Elevation", "-Elevation", "+Azimuth", "-Azimuth"]
    ray_density: int
    field_density: int
    used_pol: bool
    remove_vignetting: bool
    field_units: PlainUnit
    max_field_x: RealQuantityTy
    max_field_y: RealQuantityTy
    field_normalization_type: Literal["radial", "rectangular"]

    _title_base_levels: ClassVar[int] = 0

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "wave": "Wavelength",
        "scan_type": "Scan Type",
        "ray_density": "Ray Density",
        "field_density": "Field Density",
        "used_pol": "Polarization",
        "remove_vignetting": "Remove Vignetting Factor",
        "field_units": "Field Units",
        "max_field_x": "Max Field X",
        "max_field_y": "Max Field Y",
        "field_normalization_type": "Field Normalization Type",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "wave": lambda v: v.description,
        "scan_type": lambda v: str(v).replace("elevation", "Elevation").replace("azimuth", "Azimuth"),
        "field_normalization_type": lambda v: str(v).capitalize(),
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "scan_type",
        "ray_density",
        "field_density",
        "field_units",
        "max_field_x",
        "max_field_y",
        "field_normalization_type",
    )


T_RelativeIlluminationMetadata = TypeVar(
    "T_RelativeIlluminationMetadata",
    bound=RelativeIlluminationExecMetadata,
    default=RelativeIlluminationExecMetadata,
)


class RelativeIlluminationOutput(AnalysisOutput[RelativeIlluminationExecMetadata]):
    """Relative Illumination output results."""

    __ylabel = "Relative Illumination"

    def __init__(self, TheResult, metadata: RelativeIlluminationExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(TheResult, AnalysisType.RelativeIllumination, metadata, *args, **kwargs)

        assert len(self.TheResults.DataSeries) == 1, "Expected exactly one data series in the results."

        dtypes = np.dtype([("ri", float), ("effective_fnum", float)])

        series = self.TheResults.DataSeries[0]
        self._x: DoubleArrayQuantityTy = Quantity(np.array(series.XData.Data), self.units_x)
        num_points = self._x.m.size

        if series.YData.Rows != num_points:
            raise RuntimeError(
                f"Unexpected Relative Illumination YData row count: expected {num_points}, " f"got {series.YData.Rows}."
            )
        if series.YData.Cols != 2:
            raise RuntimeError(
                f"Unexpected Relative Illumination YData column count: expected 2, got {series.YData.Cols}."
            )

        y = np.zeros(num_points, dtype=dtypes)
        ydata = np.array(series.YData.Data)
        if ydata.shape != (num_points, 2):
            raise RuntimeError(
                f"Unexpected Relative Illumination YData shape after conversion: "
                f"expected {(num_points, 2)}, got {ydata.shape}."
            )

        y["ri"][:] = ydata[:, 0]
        y["effective_fnum"][:] = ydata[:, 1]

        self._y: DoubleOrStructArrayQuantityTy = Quantity(y, self.units_y)

    def __getitem__(self, key: str) -> DoubleOrStructArrayQuantityTy:
        """Get a specific data series by name."""
        if isinstance(key, str):
            key = key.lower()
            if key == "ri":
                return self.ri
            elif key == "effective_fnum":
                return self.effective_fnum
            else:
                raise KeyError(f"Invalid key '{key}'. Valid keys are: 'ri', 'effective_fnum'.")
        else:
            raise TypeError(f"Invalid key type: {type(key)}. Key must be a string.")

    @property
    def ri(self) -> DoubleOrStructArrayQuantityTy:
        """An array mapping field names to relative illumination data."""
        return self.y["ri"]  # pyright: ignore[reportIndexIssue]

    @property
    def effective_fnum(self) -> DoubleOrStructArrayQuantityTy:
        """An array mapping field names to effective f-number data."""
        return self.y["effective_fnum"]  # pyright: ignore[reportIndexIssue]

    @property
    def labels(self) -> list[str]:
        """A list of labels for each result series."""
        own_label = f" [{self.name}]" if self.name else ""
        return [self.ylabel + own_label]

    @property
    def description(self) -> str:
        """A brief description of what this relative illumination output represents."""
        return super().description

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The field values."""
        return to_quantity(self._x.copy(), self.units_x)  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        scan_type = self.metadata.scan_type
        if scan_type in ("+x", "-x"):
            res = "X Field"
        elif scan_type in ("+y", "-y"):
            res = "Y Field"
        elif scan_type in ("+Elevation", "-Elevation"):
            res = "Elevation"
        elif scan_type in ("+Azimuth", "-Azimuth"):
            res = "Azimuth"
        else:
            raise ValueError(f"Invalid scan type: '{self.metadata.scan_type}'")
        return f"{res} [{self.units_x}]"

    @property
    def y(self) -> StructArrayQuantityTy:
        """The relative illumination values as a structured :class:`numpy.ndarray`."""
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x (field) data."""
        return self.metadata.field_units

    @property
    def units_y(self) -> PlainUnit:
        """Units of the y (Relative Illumination) data."""
        return Unit("")

    def _pre_cycle_or_scan_plot_hook(self, param_name: str):
        fig, ax = get_fig_ax()
        ax = fig.gca()

        # Specify inf zorder to ensure the vertical line is plotted above any data points
        ax.axvline(0, color="w" if has_dark_background() else "k", linestyle="--", zorder=np.inf)
        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        return fig

    def __cycle_or_scan_plot_hook_base(self, fig: "Figure", color: tuple[float, float, float, float]):
        ax = fig.gca()
        ri = self.get("ri")
        if ri is None:
            raise KeyError("Relative illumination series 'ri' is not available for plotting.")
        ax.plot(self.x.m, ri.m, color=color)

    def _cycle_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamCycleSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def _scan_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamScanSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def get(self, key: Literal["ri", "effective_fnum"]) -> DoubleOrStructArrayQuantityTy | None:
        """Retrieve a data series by name, returning None if not found.

        Parameters
        ----------
        key : {"ri", "effective_fnum"}
            The name of the data series to retrieve. ``"ri"`` returns the relative
            illumination data; ``"effective_fnum"`` returns the effective f-number data.

        Returns
        -------
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`] | None
            The requested data series, or None if the key is not found.
        """
        try:
            return self[key]
        except KeyError:
            return None

    def keys(self) -> tuple[str, ...]:
        """Retrieve the entry names of the structured array :attr:`.RelativeIlluminationOutput.y`."""
        return self._y.m.dtype.names or ()

    @requires_package("scipy", opt_group="scientific")
    def make_spline(self, key: Literal["ri", "effective_fnum"], **kwargs):
        """Construct an interpolating B-spline for the results corresponding to `key`.

        Parameters
        ----------
        key : {"ri", "effective_fnum"}
            The name of the data series to interpolate. ``"ri"`` constructs a spline over
            the relative illumination data; ``"effective_fnum"`` over the effective f-number data.

        kwargs : Keyword Arguments
            Optional arguments to forward to :func:`scipy.interpolate.make_interp_spline`.

        Returns
        -------
        bspline : :class:`scipy.interpolate.BSpline`
            A BSpline object constructed from the specified data.
        """
        from scipy.interpolate import BSpline, make_interp_spline

        axis = 0
        spl: BSpline = make_interp_spline(self.x.m, self[key].m, axis=axis, **kwargs)
        return spl

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        cmap: Optional[Union[str, "Colormap"]] = None,
        tight_autoscale: bool = True,
        logy: bool = False,
        **_,
    ) -> tuple["Figure", "Axes"]:
        """Plot the relative illumination output results on a single figure.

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

        logy : bool
            Whether to use a log-scale on the y-axis.

            Default: False

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself. This is sampled to choose
            the line color for the plotted relative illumination curve.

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
        from matplotlib.lines import Line2D
        import matplotlib.pyplot as plt

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        plot_func = ax.plot
        if logy:
            plot_func = ax.semilogy

        cmap_ = plt.get_cmap(cmap, int(len(self.keys()) / 2))

        plot_func(self.x.m, self.ri.m, color=cmap_(0), ls="-")
        legend_elements = []
        legend_elements.extend((Line2D([0], [0], color=cmap_(0), lw=2, linestyle="-", label="RI"),))

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        ax.legend(handles=legend_elements)

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        if logy:
            ax.set_ylim(bottom=0.1)
        else:
            ax.set_ylim(ymin=0, ymax=1)

        ax.autoscale(enable=True, axis="x", tight=tight_autoscale)

        return fig, ax
