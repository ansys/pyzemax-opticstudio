# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""RMS output classes."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Literal, Optional, Union, cast, overload

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity, Unit
from ...._typing import TypeVar
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field, FieldData
from ....sysdata.wavelength import Wavelength, WavelengthData
from ....utilities._type_aliases import DoubleArrayQuantityTy, RealQuantityTy, StructArrayQuantityTy
from ....utilities.plotting import (
    auto_plot_output_2D_data,
    auto_plot_pv_mesh_data,
    auto_process_figure,
    auto_process_plotter,
    get_fig_ax,
    has_dark_background,
)
from ....utilities.reqs import requires_package
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure
    from mpl_toolkits.mplot3d import Axes3D
    from pyvista import Plotter
    from pyvista.jupyter import JupyterBackendOptions


@dataclass(frozen=True, eq=False)
class BaseRmsExecMetadata(BaseExecMetadata):
    """Base metadata for RMS analysis executions."""

    data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"]
    """The type of RMS data (e.g., wavefront, spot, xspot, yspot, strehl)."""
    refer_to: Literal["chief", "centroid"]
    """The reference used for the RMS calculation (e.g., chief ray or centroid)."""
    includes_diff_lim: bool
    """Whether the RMS analysis includes diffraction-limited data."""
    used_pol: bool
    """Whether polarization was used in the RMS analysis."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "refer_to": "Reference",
        "includes_diff_lim": "Diff. Lim Data",
        "used_pol": "Polarization",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "data_type": lambda v: v.capitalize(),
        "refer_to": lambda v: v.capitalize(),
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("data_type", "includes_diff_lim")


T_RmsExecMetaData = TypeVar("T_RmsExecMetaData", bound=BaseRmsExecMetadata, default=BaseRmsExecMetadata)


class BaseRmsOutput(AnalysisOutput[T_RmsExecMetaData]):
    """Base class for RMS output analysis executions."""

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: T_RmsExecMetaData,
        *args,
        **kwargs,
    ):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)

        assert len(self.TheResults.DataSeries) == 1
        Series = self.TheResults.DataSeries[0]

        self._x: DoubleArrayQuantityTy = Quantity(np.array(Series.XData.Data), self.units_x)
        num_points = self._x.m.size
        assert Series.YData.Rows == num_points

    def __getitem__(self, key) -> DoubleArrayQuantityTy:
        """Get RMS data array by identifying name."""
        raise NotImplementedError()

    @property
    def has_diff_lim_data(self) -> bool:
        """Whether the output holds RMS response data for the diffraction limited case."""
        return self.metadata.includes_diff_lim

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The field values."""
        return self._x.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        if self.metadata.data_type == "wavefront":
            units = " [Waves]"
        elif self.metadata.data_type == "strehl":
            units = ""
        else:
            units = f" [{self.units_y:~P}]"
        return f"RMS {self.metadata.data_type.capitalize()}" + units

    @property
    def units_y(self) -> PlainUnit:
        """Units of the y (RMS) data."""
        match self.metadata.data_type:
            case "wavefront" | "strehl":
                return Unit("")  # dimensionless
            case "spot" | "xspot" | "yspot":
                return Unit("um")

    @requires_package("scipy", opt_group="scientific")
    def make_spline(self, key, **kwargs):
        """Construct an interpolating B-spline for the results corresponding to ``key``.

        Parameters
        ----------
        key : | str
            Name of a data entry.

        kwargs : Keyword Arguments
            Optional arguments to forward to :func:`scipy.interpolate.make_interp_spline`.

        Returns
        -------
        bspline : :class:`scipy.interpolate.BSpline`
            A BSpline object constructed from the specified data.
        """
        from scipy.interpolate import BSpline, make_interp_spline

        spl = make_interp_spline(self._x.m, self[key].m, **kwargs)
        return cast(BSpline, spl)


@dataclass(frozen=True, eq=False)
class BaseRmsWithFieldKeyExecMetadata(BaseRmsExecMetadata):
    """Base execution metadata for RMS analyses with series by fields."""

    fields: dict[str, FieldData]
    """The fields used in the analysis."""

    _exclude_from_title = (
        *BaseRmsExecMetadata._exclude_from_title,
        "fields",
    )


T_RmsFieldKeyExecMetaData = TypeVar(
    "T_RmsFieldKeyExecMetaData",
    bound=BaseRmsWithFieldKeyExecMetadata,
    default=BaseRmsWithFieldKeyExecMetadata,
)


class BaseRmsFieldKeyOutput(BaseRmsOutput[T_RmsFieldKeyExecMetaData]):
    """Base class for RMS output analysis executions with data series by fields."""

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: T_RmsFieldKeyExecMetaData,
        *args,
        **kwargs,
    ):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)
        has_diff_lim = self.metadata.includes_diff_lim

        dtypes = []
        for field in self.metadata.fields:
            dtypes.append((field, float))
        if has_diff_lim:
            dtypes.append(("diff_lim", float))
        dtypes = np.dtype(dtypes)

        Series = self.TheResults.DataSeries[0]

        assert Series.YData.Cols == len(self.metadata.fields) + int(has_diff_lim)
        y = np.zeros(self._x.m.size, dtype=dtypes)

        ydata = np.array(Series.YData.Data)
        for i, field_name in enumerate(dtypes.names):  # pyright: ignore[reportArgumentType]
            y[field_name][:] = ydata[:, i]

        self._y: StructArrayQuantityTy = Quantity(y, self.units_y)

    def __getitem__(self, key: Field | str) -> DoubleArrayQuantityTy:
        """Get RMS data array by field object or identifying name.

        Parameters
        ----------
        key : :class:`.Field` | str
            This can be: a field object or the name of a field, or "diff_lim"
            for diffraction limited data (if held).

        Returns
        -------
        out : pint.Quantity
            The array containing the relevant data, as outlined above.

        Raises
        ------
        KeyError
            If ``key`` is a string that does not correspond to any valid entry in the output.
        """
        if not isinstance(key, (Field, str)):
            raise TypeError("Expected key to be a Field object or a string.")

        y = self.y

        if isinstance(key, Field):
            return y[key.name]  # pyright: ignore[reportIndexIssue]

        if key in self.keys():
            return y[key]  # pyright: ignore[reportIndexIssue]

        if key.casefold() == "diff_lim":
            if not self.has_diff_lim_data:
                raise KeyError("This RMS vs. Wavelength output does not contain diffraction limited data.")

            return y["diff_lim"]  # pyright: ignore[reportIndexIssue]

        raise KeyError(f"Invalid key string: {key}")

    @property
    def labels(self) -> list[str]:
        """A list of labels for each field."""
        own_label = f" [{self.name}]" if self.name else ""

        labels = []
        for fdata in self.metadata.fields.values():
            labels.append(fdata.description + own_label)
        if self.metadata.includes_diff_lim:
            labels.append("Diff. Lim." + own_label)
        return labels

    @property
    def y(self) -> StructArrayQuantityTy:
        """The RMS data values as a structured :class:`numpy.ndarray`."""
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    def get(self, key: Field | str) -> DoubleArrayQuantityTy | None:
        """Retrieve the RMS data for a given field, or other identifying name.

        Parameters
        ----------
        key : :class:`.Field` | str
            This can be: a field object or the name of a field, or "diff_lim"
            for diffraction limited data (if held).

        Returns
        -------
        out : pint.Quantity
            The array containing the relevant data, as outlined above. If the output does
            not hold data corresponding to ``key``, then ``None`` is returned instead.
        """
        try:
            return self[key]
        except KeyError:
            return None

    def has_field_data(self, field: Field | str) -> bool:
        """Check whether the output holds RMS data for the specified field / field-name.

        Parameters
        ----------
        field : :class:`.Field` | str
            The field object, or name of the field, to query this object for.

        Returns
        -------
        flag : bool
            True if the output holds data for the given field, False otherwise.
        """
        if isinstance(field, Field):
            field = field.name

        return field in self.metadata.fields

    def keys(self) -> tuple[str, ...]:
        """Retrieve the entry names of the structured array :attr:`.BaseRmsFieldKeyOutput.y`."""
        return self._y.m.dtype.names or ()

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        maybe_dl = ("diff_lim",) if self.has_diff_lim_data else ()
        return self.keys() + maybe_dl

    def _pre_cycle_or_scan_plot_hook(self, param_name: str):
        fig, ax = get_fig_ax()
        ax = fig.gca()

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        return fig

    def __cycle_or_scan_plot_hook_base(self, fig: "Figure", color: tuple[float, float, float, float]):
        ax = fig.gca()

        field_name = self.keys()[0]
        ax.plot(self._x.m, self._y.m[field_name], color=color)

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
        """Plot the RMS output results on a single figure.

        Parameters
        ----------
        fig : :class:`matplotlib.figure.Figure` | None
            A pre-existing figure to plot the results onto. The current axis of this figure is used.

            Default: None, such that a new figure is created.

        header : str | bool
            A custom Figure super-title, or flag indicating whether to use default header.

            Default: True, such that the default header is used.

        title : str | bool
            A custom Axes title string, or flag indicating whether to use default title.

            Default: True, such that the default title is used.

        show : bool
            Whether to display the resulting figure. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots are automatically
            shown anyway after the execution of a cell.

            Default: True

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself. This is sampled from
            to plot the individual wavelength data traces.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        tight_autoscale : bool
            See the ``tight`` argument in :meth:`matplotlib.Axes.autoscale`.

            Default: True

        Returns
        -------
        fig : :class:`matplotlib.figure.Figure`
            The figure object.

        ax : :class:`matplotlib.axes.Axes`
            The corresponding axes object(s).
        """
        from matplotlib.axes import Axes
        import matplotlib.pyplot as plt

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        cmap_ = plt.get_cmap(cmap, len(self.keys()) - int(self.has_diff_lim_data))
        colors: list[tuple[float, float, float, float] | str] = [cmap_(i) for i in range(cmap_.N)]
        if self.has_diff_lim_data:
            colors.append("gray")

        for field_name, label, color in zip(self.keys(), self.labels, colors):
            if field_name == "diff_lim":
                ls = "--"
            else:
                ls = "-"
            ax.plot(self._x.m, self._y.m[field_name], color=color, label=label, ls=ls)

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        ax.legend()

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        ax.autoscale(enable=True, tight=tight_autoscale)

        return fig, ax


##### RMS vs Field #####


@dataclass(frozen=True, eq=False)
class RmsFieldExecMetadata(BaseRmsExecMetadata):
    """RMS vs Field analysis execution metadata."""

    waves: dict[str, WavelengthData]
    """The wavelengths used in the analysis."""
    orientation: Literal["-x", "+x", "-y", "+y"]
    """The orientation of the field in the analysis."""

    _name_formatter = {
        **BaseRmsExecMetadata._name_formatter,
        "waves": "Wavelengths",
    }

    _exclude_from_title = (*BaseRmsExecMetadata._exclude_from_title, "waves")

    _title_base_levels: ClassVar[int] = 1


class RmsFieldOutput(BaseRmsOutput[RmsFieldExecMetadata]):
    """Analysis results class for RMS vs Field analysis executions."""

    def __init__(self, TheResults, metadata: RmsFieldExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type=AnalysisType.RMSField, metadata=metadata, *args, **kwargs)
        nwaves = len(self.metadata.waves)
        has_diff_lim = self.metadata.includes_diff_lim

        dtypes = []
        if self.has_poly_data:
            dtypes.append(("poly", float))
        for wave in self.metadata.waves:
            dtypes.append((wave, float))
        if has_diff_lim:
            dtypes.append(("diff_lim", float))
        dtypes = np.dtype(dtypes)

        Series = self.TheResults.DataSeries[0]

        assert Series.YData.Cols == nwaves + int(has_diff_lim) + int(self.has_poly_data)
        y = np.zeros(self._x.m.size, dtype=dtypes)

        ydata = np.array(Series.YData.Data)
        for i, wave_name in enumerate(dtypes.names):  # pyright: ignore[reportArgumentType]
            y[wave_name][:] = ydata[:, i]

        self.__y: StructArrayQuantityTy = Quantity(y, self.units_y)

    def __getitem__(self, key: Wavelength | str) -> DoubleArrayQuantityTy:
        """Get RMS data array by wavelength object or identifying name.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            This can be: a wavelength object, the name of a wavelength, "diff_lim"
            for diffraction limited data (if held), or "poly" for poly-chromatic
            data (if applicable).

        Returns
        -------
        out : pint.Quantity
            The array containing the relevant data, as outlined above.

        Raises
        ------
        KeyError
            If ``key`` is a string that does not correspond to any valid entry in the output.
        TypeError
            If ``key`` is not a :class:`.Wavelength` object or a string.
        """
        if not isinstance(key, (Wavelength, str)):
            raise TypeError("Expected key to be a Wavelength object or a string.")

        y = self.y

        if isinstance(key, Wavelength):
            return y[key.name]  # pyright: ignore[reportIndexIssue]

        if key in self.keys():
            return y[key]  # pyright: ignore[reportIndexIssue]

        if key.casefold() == "diff_lim":
            if not self.has_diff_lim_data:
                raise KeyError("This RMS vs. Field output does not contain diffraction limited data.")

            return y["diff_lim"]  # pyright: ignore[reportIndexIssue]
        if key.casefold() == "poly":
            if not self.has_poly_data:
                raise KeyError("This RMS vs. Field output does not contain polychromatic data.")

            return y["poly"]  # pyright: ignore[reportIndexIssue]

        raise KeyError(f"Invalid key string: {key}")

    @property
    def labels(self) -> list[str]:
        """A list of labels for each wavelength."""
        own_label = f" [{self.name}]" if self.name else ""

        labels = []
        if self.has_poly_data:
            labels.append("Polychromatic" + own_label)
        for wdata in self.metadata.waves.values():
            labels.append(wdata.description + own_label)
        if self.metadata.includes_diff_lim:
            labels.append("Diff. Lim." + own_label)
        return labels

    @property
    def description(self) -> str:
        """A brief description of what this RMS vs Field output represents."""
        return f"RMS {self.metadata.data_type.capitalize()} versus Field Angle"

    @property
    def has_poly_data(self) -> bool:
        """Whether the output holds RMS response data for the polychromatic case."""
        return len(self.metadata.waves) > 1

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return f"{self.metadata.orientation.upper()} Field [{self.units_x:~P}]"

    @property
    def y(self) -> StructArrayQuantityTy:
        """The RMS data values as a structured :class:`numpy.ndarray`."""
        return self.__y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x (field) data."""
        return Unit("degrees")

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        maybe_dl = ("diff_lim",) if self.has_diff_lim_data else ()
        maybe_poly = ("poly",) if self.has_poly_data else ()
        return self.keys() + maybe_dl + maybe_poly

    def _pre_cycle_or_scan_plot_hook(self, param_name: str):
        fig, ax = get_fig_ax()
        ax = fig.gca()

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        return fig

    def __cycle_or_scan_plot_hook_base(self, fig: "Figure", color: tuple[float, float, float, float]):
        ax = fig.gca()

        wave_name = self.keys()[0]
        ax.plot(self._x.m, self.__y.m[wave_name], color=color)

    def _cycle_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamCycleSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def _scan_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamScanSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def get(self, key: Wavelength | str) -> DoubleArrayQuantityTy | None:
        """Retrieve the RMS data for a given wavelength, or other identifying name.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            This can be: a wavelength object, the name of a wavelength, "diff_lim"
            for diffraction limited data (if held), or "poly" for poly-chromatic
            data (if applicable).

        Returns
        -------
        out : pint.Quantity
            The array containing the relevant data, as outlined above. If the output does
            not hold data corresponding to ``key``, then ``None`` is returned instead.
        """
        try:
            return self[key]
        except KeyError:
            return None

    def has_wave_data(self, wave: Wavelength | str) -> bool:
        """Check whether the output holds RMS data for the specified wavelength / wave-name.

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
        """Retrieve the entry names of the structured array :attr:`.RmsFieldOutput.y`."""
        return self.__y.m.dtype.names or ()

    def make_spline(self, key: Wavelength | str, **kwargs):
        """Construct an interpolating B-spline for the results corresponding to ``key``.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            This can be: a wavelength object, the name of a wavelength, "diff_lim"
            for diffraction limited data (if held), or "poly" for poly-chromatic
            data (if applicable).

        kwargs : Keyword Arguments
            Optional arguments to forward to :func:`scipy.interpolate.make_interp_spline`.

        Returns
        -------
        bspline : :class:`scipy.interpolate.BSpline`
            A BSpline object constructed from the specified data.
        """
        return super().make_spline(key, **kwargs)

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
        """Plot the RMS vs Field output results on a single figure.

        Parameters
        ----------
        fig : :class:`matplotlib.figure.Figure` | None
            A pre-existing figure to plot the results onto. The current axis of this figure is used.

            Default: None, such that a new figure is created.

        header : str | bool
            A custom Figure super-title, or flag indicating whether to use default header.

            Default: True, such that the default header is used.

        title : str | bool
            A custom Axes title string, or flag indicating whether to use default title.

            Default: True, such that the default title is used.

        show : bool
            Whether to display the resulting figure. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots are automatically
            shown anyway after the execution of a cell.

            Default: True

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself. This is sampled from
            to plot the individual wavelength data traces.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        tight_autoscale : bool
            See the ``tight`` argument in :meth:`matplotlib.Axes.autoscale`.

            Default: True

        Returns
        -------
        fig : :class:`matplotlib.figure.Figure`
            The figure object.

        ax : :class:`matplotlib.axes.Axes`
            The corresponding axes object(s).
        """
        from matplotlib.axes import Axes
        import matplotlib.pyplot as plt

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        y = self.__y.m
        num_entries = len(self.keys()) - int(self.has_poly_data) - int(self.has_diff_lim_data)
        cmap_ = plt.get_cmap(cmap, num_entries)
        colors = []
        if self.has_poly_data:
            colors.append("w" if has_dark_background() else "k")
        colors.extend([cmap_(i) for i in range(cmap_.N)])
        if self.has_diff_lim_data:
            colors.append("gray")

        default_lw = plt.rcParams["lines.linewidth"]
        for wave_name, label, color in zip(self.keys(), self.labels, colors):
            lw = 2 * default_lw if wave_name == "poly" else default_lw
            if wave_name == "diff_lim":
                ls = "--"
            else:
                ls = "-"
            ax.plot(self._x.m, y[wave_name], color=color, label=label, lw=lw, ls=ls)

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        ax.legend()

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        ax.autoscale(enable=True, tight=tight_autoscale)

        return fig, ax


##### RMS vs Wavelength #####


@dataclass(frozen=True, eq=False)
class RmsWaveExecMetadata(BaseRmsWithFieldKeyExecMetadata):
    """RMS vs Wavelength analysis execution metadata."""

    _title_base_levels: ClassVar[int] = 2


class RmsWavelengthOutput(BaseRmsFieldKeyOutput[RmsWaveExecMetadata]):
    """Analysis results class for RMS vs Wavelength analysis executions."""

    def __init__(self, TheResults, metadata: RmsWaveExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.RMSLambdaDiagram,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this RMS vs Wavelength output represents."""
        return f"RMS {self.metadata.data_type.capitalize()} versus Wavelength"

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return f"Wavelength [{self.units_x:~P}]"

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x (wavelength) data."""
        return Unit("um")


##### RMS vs Focus #####


@dataclass(frozen=True, eq=False)
class RmsFocusExecMetadata(BaseRmsWithFieldKeyExecMetadata):
    """RMS vs Focus analysis execution metadata."""

    waves: dict[str, WavelengthData]
    """The wavelengths used in the analysis."""
    defocus_units: PlainUnit
    """The units of the defocus values used in the RMS vs Focus analysis."""

    _name_formatter = {
        **BaseRmsWithFieldKeyExecMetadata._name_formatter,
        "waves": "Wavelengths",
    }

    _exclude_from_title = (*BaseRmsWithFieldKeyExecMetadata._exclude_from_title, "defocus_units")

    _title_base_levels: ClassVar[int] = 2


class RmsFocusOutput(BaseRmsFieldKeyOutput[RmsFocusExecMetadata]):
    """Analysis results class for RMS vs Focus analysis executions."""

    def __init__(self, TheResults, metadata: RmsFocusExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.RMSFocus,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this RMS vs Focus output represents."""
        dt = self.metadata.data_type.capitalize()
        return f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic RMS {dt} versus Focus"

    @property
    def is_polychromatic(self) -> bool:
        """Whether the output represents polychromatic RMS data."""
        return len(self.metadata.waves) > 1

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return f"Defocus [{self.units_x:~P}]"

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x (defocus) data."""
        return self.metadata.defocus_units


##### RMS vs Field Map #####


@dataclass(frozen=True, eq=False)
class RmsFieldMapExecMetadata(BaseExecMetadata):
    """Metadata for RMS vs Field Map analysis executions."""

    waves: dict[str, WavelengthData]
    """The wavelengths used in the analysis."""
    ref_field: dict[str, FieldData]
    """The reference field used in the analysis."""
    data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"]
    """The type of RMS data (e.g., wavefront, spot, xspot, yspot, strehl)."""
    refer_to: Literal["chief", "centroid"]
    """The reference used for the RMS calculation (e.g., chief ray or centroid)."""
    used_pol: bool
    """Whether polarization was used in the RMS analysis."""
    field_units: PlainUnit
    """The units of the field values used in the analysis."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "waves": "Wavelengths",
        "ref_field": "Reference Field",
        "refer_to": "Reference",
        "used_pol": "Polarization",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "data_type": lambda v: v.capitalize(),
        "refer_to": lambda v: v.capitalize(),
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("data_type", "field_units")


class RmsFieldMapOutput(AnalysisOutput[RmsFieldMapExecMetadata]):
    """Results class for RMS vs Field Map analysis executions."""

    def __init__(
        self,
        TheResults,
        metadata: RmsFieldMapExecMetadata,
        *args,
        **kwargs,
    ):
        """Initialize the output."""
        super().__init__(TheResults, AnalysisType.RMSFieldMap, metadata, *args, **kwargs)

        assert len(self.TheResults.DataGrids) == 1
        Grid = self.TheResults.DataGrids[0]

        self._dx: RealQuantityTy = Quantity(float(Grid.Dx), self.units_x)
        self._dy: RealQuantityTy = Quantity(float(Grid.Dy), self.units_y)
        self._nx: int = int(Grid.Nx)
        self._ny: int = int(Grid.Ny)
        self._xmin: RealQuantityTy = Quantity(float(Grid.MinX), self.units_x)
        self._xmax: RealQuantityTy = cast(RealQuantityTy, self._xmin + (self.nx - 1) * self.dx)
        self._ymin: RealQuantityTy = Quantity(float(Grid.MinY), self.units_y)
        self._ymax: RealQuantityTy = cast(RealQuantityTy, self._ymin + (self.ny - 1) * self.dy)
        self._z: DoubleArrayQuantityTy = Quantity(np.array(Grid.Values), self.units_z)

    @property
    def description(self) -> str:
        """A brief description of what this RMS vs Field Map output represents."""
        dt = self.metadata.data_type.capitalize()
        return f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic RMS {dt} versus Field"

    @property
    def is_polychromatic(self) -> bool:
        """Whether the output represents polychromatic RMS data."""
        return len(self.metadata.waves) > 1

    @property
    def dx(self) -> RealQuantityTy:
        """Grid spacing in x-direction."""
        return self._dx

    @property
    def dy(self) -> RealQuantityTy:
        """Grid spacing in y-direction."""
        return self._dy

    @property
    def extent(self) -> DoubleArrayQuantityTy:
        """Extent of the grid as a quantity-wrapped :class:`numpy.ndarray`.

        Effectively equivalent to: ``[xmin, xmax, ymin, ymax]``.
        """
        return Quantity(np.array([self.xmin.m, self.xmax.m, self.ymin.m, self.ymax.m]), self.units_x)

    @property
    def grid(self) -> DoubleArrayQuantityTy:
        """An alias to :attr:`.FftPsfOutput.mesh`."""
        return self.mesh

    @property
    def mesh(self) -> DoubleArrayQuantityTy:
        """A mesh-grid of the underlying grid data coordinates."""
        return Quantity(
            np.mgrid[self.xmin.m : self.xmax.m : self.nx * 1j, self.ymin.m : self.ymax.m : self.ny * 1j],
            self.units_x,
        )

    @property
    def nx(self) -> int:
        """Number of elements along x-direction."""
        return self._nx

    @property
    def ny(self) -> int:
        """Number of elements along y-direction."""
        return self._ny

    @property
    def shape(self) -> tuple[int, int]:
        """Resolution of the grid, equivalent to ``(nx, ny)``."""
        return self.nx, self.ny

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The x-position values of the grid coordinates."""
        return Quantity(np.linspace(self.xmin.m, self.xmax.m, self.nx), self.units_x)

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """The y-position values of the grid coordinates."""
        return Quantity(np.linspace(self.ymin.m, self.ymax.m, self.ny), self.units_y)

    @property
    def z(self) -> DoubleArrayQuantityTy:
        """The RMS data as a quantity-wrapped 2D :class:`numpy.ndarray`."""
        return self._z

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return f"X-Field [{self.units_x:~P}]"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return f"Y-Field [{self.units_y:~P}]"

    @property
    def zlabel(self) -> str:
        """Label for the z-axis."""
        if self.metadata.data_type == "wavefront":
            units = " [Waves]"
        elif self.metadata.data_type == "strehl":
            units = ""
        else:
            units = f" [{self.units_z:~P}]"
        return f"RMS {self.metadata.data_type.capitalize()}" + units

    @property
    def xmin(self) -> RealQuantityTy:
        """Smallest grid coordinate along x-axis."""
        return self._xmin

    @property
    def xmax(self) -> RealQuantityTy:
        """Largest grid coordinate along x-axis."""
        return self._xmax

    @property
    def ymin(self) -> RealQuantityTy:
        """Smallest grid coordinate along y-axis."""
        return self._ymin

    @property
    def ymax(self) -> RealQuantityTy:
        """Largest grid coordinate along y-axis."""
        return self._ymax

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x coordinate data."""
        return self.metadata.field_units

    @property
    def units_y(self) -> PlainUnit:
        """Units of the y coordinate data."""
        return self.metadata.field_units

    @property
    def units_z(self) -> PlainUnit:
        """Units of the computed RMS data."""
        match self.metadata.data_type:
            case "wavefront" | "strehl":
                return Unit("")  # dimensionless
            case "spot" | "xspot" | "yspot":
                return Unit("um")

    @requires_package("scipy", opt_group="scientific")
    def make_grid_interp(self, **kwargs):
        """Construct an interpolator on the PSF grid space.

        Parameters
        ----------
        kwargs : Keyword Arguments
            Optional arguments to forward to :class:`scipy.interpolate.RegularGridInterpolator`.

        Returns
        -------
        interp : :class:`scipy.interpolate.RegularGridInterpolator`
            The grid interpolator object constructed from the PSF data.
        """
        from scipy.interpolate import RegularGridInterpolator

        return RegularGridInterpolator([self.x.m, self.y.m], self.z.m, **kwargs)

    @overload
    def plot(  # pyright: ignore[reportOverlappingOverload]
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        plot_type: Literal["image", "contour", "contourf"] = "image",
        log: bool = False,
        cmap: Optional[Union[str, "Colormap"]] = None,
        **_,
    ) -> tuple["Figure", "Axes"]: ...

    @overload
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        plot_type: Literal["surface"] = "surface",
        log: bool = False,
        cmap: Optional[Union[str, "Colormap"]] = None,
        **_,
    ) -> tuple["Figure", "Axes3D"]: ...

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        plot_type: Literal["image", "surface", "contour", "contourf"] = "image",
        log: bool = False,
        cmap: Optional[Union[str, "Colormap"]] = None,
        **_,
    ):
        """Plot the RMS output results on a single figure.

        Parameters
        ----------
        fig : :class:`matplotlib.figure.Figure` | None
            A pre-existing figure to plot the results onto. The current axis of this figure is used.

            Default: None, such that a new figure is created.

        header : str | bool
            A custom Figure super-title, or flag indicating whether to use default header.

            Default: True, such that the default header is used.

        title : str | bool
            A custom Axes title string, or flag indicating whether to use default title.

            Default: True, such that the default title is used.

        show : bool
            Whether to display the resulting figure. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots are automatically
            shown anyway after the execution of a cell.

            Default: True

        plot_type : {"image", "surface", "contour", "contourf"}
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
        fig : :class:`matplotlib.figure.Figure`
            The figure object.

        ax : :class:`matplotlib.axes.Axes` | :class:`mpl_toolkits.mplot3d.Axes3D`
            The corresponding axes object(s).
        """
        from matplotlib.axes import Axes

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        ax, _ = auto_plot_output_2D_data(self, ax, plot_type=plot_type, log=log, cmap=cmap)

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        return fig, ax

    @auto_process_plotter()
    def pvplot(
        self,
        plotter: Optional["Plotter"] = None,
        title: str | bool = True,
        cmap: Optional[Union[str, "Colormap"]] = None,
        show_edges: bool = False,
        show_scalar_bar: bool = True,
        lighting: bool = True,
        off_screen: bool | None = None,
        show: bool = True,
        jupyter_backend: Optional["JupyterBackendOptions"] = None,
        **kwargs,
    ) -> "Plotter":
        """Plot the RMS results as a 3D surface using PyVista.

        Parameters
        ----------
        plotter : :class:`pyvista.Plotter` | None
            An existing PyVista plotter to add the mesh to. If ``None``, a new plotter
            is created.

            Default: None

        title : str | bool
            A custom Axes title string, or flag indicating whether to use default title.

            Default: True, such that the default title is used.

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        show_edges : bool
            Whether to show the mesh edges.

            Default: False

        show_scalar_bar : bool
            Whether to display the scalar bar (colorbar).

            Default: True

        lighting : bool
            Whether to enable lighting on the surface.

            Default: True

        off_screen : bool | None
            Whether to create the plotter in off-screen mode. If ``None``, uses PyVista's
            global off-screen setting (for example, set via the ``PYVISTA_OFF_SCREEN``
            environment variable).

            Default: None

        show : bool
            Whether to display the plotter window. Set to ``False`` if you want to
            further customise the plotter before displaying.

            Default: True

        kwargs : Keyword Arguments
            Additional keyword arguments passed to :meth:`pyvista.Plotter.add_mesh`.

        Returns
        -------
        plotter : :class:`pyvista.Plotter`
            The PyVista plotter object.
        """
        import pyvista as pv

        if plotter is None:
            plotter = pv.Plotter(off_screen=off_screen)

        plotter = auto_plot_pv_mesh_data(
            self,
            plotter,
            cmap=cmap,
            show_edges=show_edges,
            show_scalar_bar=show_scalar_bar,
            lighting=lighting,
            **kwargs,
        )
        plotter.show_grid(
            xtitle=self.xlabel,
            ytitle=self.ylabel,
            ztitle=self.zlabel,
        )  # pyright: ignore[reportCallIssue]

        if title == True:
            title = self.title
        if title:
            plotter.add_title(title, font_size=10)

        return plotter
