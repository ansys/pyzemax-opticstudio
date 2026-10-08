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

"""MTF output classes."""

from dataclasses import dataclass
import logging
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Literal, Optional, Union, overload

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity, Unit
from ...._typing import TypeVar
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field, FieldData
from ....sysdata.wavelength import WavelengthData
from ....utilities._type_aliases import (
    DoubleArrayQuantityTy,
    DoubleOrStructArrayQuantityTy,
    RealQuantityTy,
    StructArrayQuantityTy,
)
from ....utilities.misc import batched
from ....utilities.plotting import auto_process_figure, get_fig_ax, has_dark_background
from ....utilities.reqs import requires_package
from ....utilities.strings import quoted
from ....utilities.units import to_quantity
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class BaseMtfExecMetadata(BaseExecMetadata):
    """Base metadata for MTF analysis executions."""

    fields: dict[str, FieldData | BasicEditorRowInfo]
    """The fields used in the analysis."""
    waves: dict[str, WavelengthData]
    """The wavelengths used in the analysis."""
    used_pol: bool
    """Whether polarization was used in the analysis."""
    mtf_units: PlainUnit
    """The units of the MTF spatial frequency."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "waves": "Wavelengths",
        "used_pol": "Polarization",
        "mtf_units": "Spatial Frequency Units",
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("fields", "mtf_units")


T_MtfExecMetaData = TypeVar("T_MtfExecMetaData", bound=BaseMtfExecMetadata, default=BaseMtfExecMetadata)


class BaseMtfOutput(AnalysisOutput[T_MtfExecMetaData]):
    """Base class for MTF versus spatial frequency output analysis executions."""

    __xlabel = "Spatial frequency"
    __ylabel = "Modulus of the OTF"

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: BaseMtfExecMetadata,
        *args,
        **kwargs,
    ):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)

        dtypes = []
        if getattr(self.metadata, "includes_diff_lim", False):
            dtypes = [("diff_lim_tan", float), ("diff_lim_sag", float)]
        for field_name in self.metadata.fields:
            dtypes.append((f"{field_name}_tan", float))
            dtypes.append((f"{field_name}_sag", float))
        dtypes = np.dtype(dtypes)
        assert dtypes.names is not None

        self._x: DoubleArrayQuantityTy = Quantity(np.array(self.TheResults.DataSeries[0].XData.Data), self.units_x)
        num_points = self._x.m.size
        y = np.zeros(num_points, dtype=dtypes)

        for (tan, sag), Series in zip(batched(dtypes.names, 2), self.TheResults.DataSeries):
            assert np.allclose(self._x.m, np.array(Series.XData.Data))
            assert Series.YData.Rows == num_points
            assert Series.YData.Cols == 2

            ydata = np.array(Series.YData.Data)
            y[tan][:] = ydata[:, 0]
            y[sag][:] = ydata[:, 1]

        self._y: StructArrayQuantityTy = Quantity(y, self.units_y)

    def __getitem__(self, key: Field | str) -> DoubleOrStructArrayQuantityTy:
        """Get MTF data array(s) by field object or identifying name.

        Parameters
        ----------
        key : :class:`.Field` | str
            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - "tan" for tangential data for each field
                - "sag" for sagittal data for each field

            If a field or field name is given then this will return a tuple consisting
            of two arrays: the first being the tangential data and the second the sagittal
            data. If the name is suffixed with "_tan" then a single array is returned, and
            similarly for "_sag".

            If "tan" or "sag" is given, and this output holds results for multiple fields,
            then a structured array is returned, consisting of the MTF data for each field
            as named entries. Otherwise a single array is returned for outputs holding one
            field.

        Returns
        -------
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The array(s) containing the relevant data, as outlined above.

        Raises
        ------
        KeyError
            If `key` is a string that does not match any of the expected formats, or if it
            is a field object whose name does not match any of the fields in this output.
        TypeError
            If `key` is not a string or a field object.
        ValueError
            If `key` is None. This likely indicates that the 'get_field' method was used with an invalid input.
        """
        if key is None:
            raise ValueError(
                "Key cannot be None. This likely indicates that you used "
                "the 'get_field' method with an invalid input."
            )

        if not isinstance(key, (Field, str)):
            raise TypeError("Expected key to be a Field object or a string.")

        y = self.y

        if isinstance(key, Field):
            key = key.name

        if key in self.metadata.fields:
            ym = y.m
            y_tan, y_sag = ym[f"{key}_tan"], ym[f"{key}_sag"]
            return Quantity(np.array([y_tan, y_sag]), self.units_y)

        if key in self.keys():
            return y[key]  # pyright: ignore[reportIndexIssue]

        if key.casefold() == "tan":
            return self.tan
        if key.casefold() == "sag":
            return self.sag

        raise KeyError(f"Invalid key string: '{key}'")

    @property
    def labels(self) -> list[str]:
        """A list of labels for each field."""
        own_label = f" [{self.name}]" if self.name else ""

        labels = []
        if getattr(self.metadata, "includes_diff_lim", False):
            labels.append("Diff. Lim." + own_label)
        for field_data in self.metadata.fields.values():
            if isinstance(field_data, FieldData):
                labels.append(field_data.description + own_label)
            else:
                labels.append(field_data.name + own_label)
        return labels

    @property
    def is_polychromatic(self) -> bool:
        """Whether the output represents polychromatic MTF data."""
        return len(self.metadata.waves) > 1

    @property
    def sag(self) -> DoubleOrStructArrayQuantityTy:
        """An array mapping field names to sagittal MTF data."""
        dtypes = []
        if getattr(self.metadata, "includes_diff_lim", False):
            dtypes = [("diff_lim", float)]
        for fld in self.metadata.fields:
            dtypes.append((fld, float))

        if len(dtypes) == 1:  # just one field, return a standard array of the data
            name, _ = dtypes[0]
            return self.y[f"{name}_sag"]  # pyright: ignore[reportIndexIssue]

        dtypes = np.dtype(dtypes)
        arr = np.zeros(self._x.m.size, dtype=dtypes)
        for name in dtypes.names:  # pyright: ignore[reportOptionalIterable]
            arr[name][:] = self._y.m[f"{name}_sag"]
        return Quantity(arr, self.units_y)

    @property
    def tan(self) -> DoubleOrStructArrayQuantityTy:
        """An array mapping field names to tangential MTF data."""
        dtypes = []
        if getattr(self.metadata, "includes_diff_lim", False):
            dtypes = [("diff_lim", float)]
        for fld in self.metadata.fields:
            dtypes.append((fld, float))

        if len(dtypes) == 1:  # just one field, return a standard array of the data
            name, _ = dtypes[0]
            return self.y[f"{name}_tan"]  # pyright: ignore[reportIndexIssue]

        dtypes = np.dtype(dtypes)
        arr = np.zeros(self._x.m.size, dtype=dtypes)
        for name in dtypes.names:  # pyright: ignore[reportOptionalIterable]
            arr[name][:] = self._y.m[f"{name}_tan"]
        return Quantity(arr, self.units_y)

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The spatial frequency values."""
        return self._x.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        mtf_u_str = f"{self.metadata.mtf_units:~P}".replace("1/", "cycles/")
        return f"{self.__xlabel} [{mtf_u_str}]"

    @property
    def y(self) -> StructArrayQuantityTy:
        """The Modulus of the OFT (MTF) values as a structured :class:`numpy.ndarray`."""
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x (spatial frequency) data."""
        return self.metadata.mtf_units

    @property
    def units_y(self) -> PlainUnit:
        """Units of the y (MTF) data."""
        if getattr(self.metadata, "mtf_type", None) == "phase":
            return Unit("degrees")
        return Unit("")

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        return tuple(self.metadata.fields.keys()) + ("tan", "sag") + self.keys()

    def _pre_cycle_or_scan_plot_hook(self, param_name: str):
        from matplotlib.lines import Line2D

        fig, ax = get_fig_ax()
        ax = fig.gca()

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        def_color = "w" if has_dark_background() else "k"
        ax.legend(
            handles=[
                Line2D([0], [0], color=def_color, linestyle="-", label="Tangential"),
                Line2D([0], [0], color=def_color, linestyle="--", label="Sagittal"),
            ]
        )

        return fig

    def __cycle_or_scan_plot_hook_base(self, fig: "Figure", color: tuple[float, float, float, float]):
        ax = fig.gca()

        tan, sag = next(batched(self.keys(), 2))
        ax.plot(self._x.m, self._y.m[tan], color=color, ls="-")
        ax.plot(self._x.m, self._y.m[sag], color=color, ls="--")

    def _cycle_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamCycleSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def _scan_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamScanSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def get(self, key: Field | str) -> DoubleOrStructArrayQuantityTy | None:
        """Retrieve the MTF data for a given field, or other identifying name.

        Parameters
        ----------
        key : :class:`.Field` | str
            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - "tan" for tangential data for each field
                - "sag" for sagittal data for each field

            If a field or field name is given then this will return a tuple consisting
            of two arrays: the first being the tangential data and the second the sagittal
            data. If the name is suffixed with "_tan" then a single array is returned, and
            similarly for "_sag".

            If "tan" or "sag" is given, and this output holds results for multiple fields,
            then a structured array is returned, consisting of the MTF data for each field
            as named entries. Otherwise a single array is returned for outputs holding one
            field.

        Returns
        -------
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The array(s) containing the relevant data, as outlined above. If no data is found for
            the given key, then None is returned.
        """
        try:
            return self[key]
        except KeyError:
            return None

    def has_field_data(self, field: Field | str) -> bool:
        """Check whether the output holds MTF data for the specified field / field-name.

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
        """Retrieve the entry names of the structured array :attr:`.BaseMtfOutput.y`."""
        return self._y.m.dtype.names or ()

    @requires_package("scipy", opt_group="scientific")
    def make_spline(self, key: Field | str, **kwargs):
        """Construct an interpolating B-spline for the results corresponding to `key`.

        Parameters
        ----------
        key : :class:`.Field` | str
            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - "tan" for tangential data for each field
                - "sag" for sagittal data for each field

        kwargs : Keyword Arguments
            Optional arguments to forward to :func:`scipy.interpolate.make_interp_spline`.

        Returns
        -------
        bspline : :class:`scipy.interpolate.BSpline`
            A BSpline object constructed from the specified data.
        """
        from scipy.interpolate import BSpline, make_interp_spline

        if isinstance(key, str) and (key.casefold() == "tan" or key.casefold() == "sag"):
            raise NotImplementedError(
                f"Constructing splines for all '{key}' data at once not yet supported. Call "
                "this method in a loop over the fields instead."
            )

        if ax := kwargs.pop("axis", None):
            logger.warning("Ignoring 'axis=%s' argument as this is determined automatically.", ax)

        axis = 0
        if isinstance(key, Field) or (
            isinstance(key, str) and (key in self.metadata.fields or key.casefold() == "diff_lim")
        ):
            # output is two arrays (tan, sag) in this case
            axis = 1

        spl: BSpline = make_interp_spline(self._x.m, self[key].m, axis=axis, **kwargs)
        return spl

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        logx: bool = False,
        logy: bool = False,
        cmap: Optional[Union[str, "Colormap"]] = None,
        tight_autoscale: bool = True,
        **_,
    ) -> tuple["Figure", "Axes"]:
        """Plot the MTF versus spatial frequency output results on a single figure.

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

        logx : bool
            Whether to use a log-scale on the x-axis.

            Default: False

        logy : bool
            Whether to use a log-scale on the y-axis.

            Default: False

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
        from matplotlib.lines import Line2D
        import matplotlib.pyplot as plt

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        plot_func = ax.plot
        if logx and logy:
            plot_func = ax.loglog
        elif logx:
            plot_func = ax.semilogx
        elif logy:
            plot_func = ax.semilogy

        has_diff_lim = getattr(self.metadata, "includes_diff_lim", False)
        cmap_ = plt.get_cmap(cmap, int(len(self.keys()) / 2) - int(has_diff_lim))
        colors = []
        if has_diff_lim:
            colors.append("k")
        colors.extend([cmap_(i) for i in range(cmap_.N)])

        legend_elements = []
        for (tan, sag), label, color in zip(batched(self.keys(), 2), self.labels, colors):
            plot_func(self._x.m, self._y.m[tan], color=color, ls="-")
            plot_func(self._x.m, self._y.m[sag], color=color, ls="--")
            legend_elements.extend(
                (
                    Line2D([0], [0], color=color, lw=3, label=label),
                    Line2D([0], [0], color=color, lw=2, linestyle="-", label="  Tangential"),
                    Line2D([0], [0], color=color, lw=2, linestyle="--", label="  Sagittal"),
                )
            )

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        ax.legend(handles=legend_elements)

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        ax.autoscale(enable=True, tight=tight_autoscale)

        return fig, ax


@dataclass(frozen=True, eq=False)
class BaseThroughFocusMtfExecMetadata(BaseExecMetadata):
    """Base metadata for MTF analysis executions."""

    fields: dict[str, FieldData]
    """The fields used in the analysis."""
    waves: dict[str, WavelengthData]
    """The wavelengths used in the analysis."""
    used_pol: bool
    """Whether polarization was used in the analysis."""
    delta_focus: RealQuantityTy
    """The focus step size used in the analysis."""
    freq: RealQuantityTy
    """The spatial frequency used in the analysis."""
    num_of_steps: int
    """The number of focus steps used in the analysis."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "waves": "Wavelengths",
        "used_pol": "Polarization",
        "delta_focus": "Delta Focus",
        "freq": "Frequency",
        "num_of_steps": "Number of Steps",
    }

    _value_formatter = {
        "freq": lambda v: str(v).replace("/ ", "cycles/"),
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("fields", "delta_focus", "num_of_steps")


T_TfmExecMetaData = TypeVar(
    "T_TfmExecMetaData", bound=BaseThroughFocusMtfExecMetadata, default=BaseThroughFocusMtfExecMetadata
)


class BaseThroughFocusMtfOutput(AnalysisOutput[T_TfmExecMetaData]):
    """Base class for MTF versus focus shift output analysis executions."""

    __xlabel = "Focus Shift"
    __ylabel = "Modulus of the OTF"

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: T_TfmExecMetaData,
        *args,
        **kwargs,
    ):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)

        dtypes = []
        for field_name in self.metadata.fields:
            dtypes.append((f"{field_name}_tan", float))
            dtypes.append((f"{field_name}_sag", float))
        dtypes = np.dtype(dtypes)
        assert dtypes.names is not None

        if len(self.TheResults.DataSeries) == 0:
            raise RuntimeError("No data series found in the results.")

        self._x: DoubleArrayQuantityTy = Quantity(np.array(self.TheResults.DataSeries[0].XData.Data), self.units_x)
        num_points = self._x.m.size
        y = np.zeros(num_points, dtype=dtypes)

        for (tan, sag), Series in zip(batched(dtypes.names, 2), self.TheResults.DataSeries):
            assert np.allclose(self._x.m, np.array(Series.XData.Data))
            assert Series.YData.Rows == num_points
            assert Series.YData.Cols == 2

            ydata = np.array(Series.YData.Data)
            y[tan][:] = ydata[:, 0]
            y[sag][:] = ydata[:, 1]

        self._y: StructArrayQuantityTy = Quantity(y, self.units_y)

    def __getitem__(self, key: Field | str) -> DoubleOrStructArrayQuantityTy:
        """Get Through-Focus MTF data array(s) by field object or identifying name.

        Parameters
        ----------
        key : :class:`.Field` | str
            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - "tan" for tangential data for each field
                - "sag" for sagittal data for each field

            If a field or field name is given then this will return a tuple consisting
            of two arrays: the first being the tangential data and the second the sagittal
            data. If the name is suffixed with "_tan" then a single array is returned, and
            similarly for "_sag".

            If "tan" or "sag" is given, and this output holds results for multiple fields,
            then a structured array is returned, consisting of the MTF data for each field
            as named entries. Otherwise a single array is returned for outputs holding one
            field.

        Returns
        -------
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The array(s) containing the relevant data, as outlined above.

        Raises
        ------
        KeyError
            If `key` is a string that does not match any of the expected formats, or if it
            is a field object whose name does not match any of the fields in this output.
        TypeError
            If `key` is not a string or a field object.
        """
        if not isinstance(key, (Field, str)):
            raise TypeError("Expected key to be a Field object or a string.")

        y = self.y

        if isinstance(key, Field):
            key = key.name

        if key in self.metadata.fields:
            ym = y.m
            y_tan, y_sag = ym[f"{key}_tan"], ym[f"{key}_sag"]
            return Quantity(np.array([y_tan, y_sag]), self.units_y)

        if key in self.keys():
            return y[key]  # pyright: ignore[reportIndexIssue]

        if key.casefold() == "tan":
            return self.tan
        if key.casefold() == "sag":
            return self.sag

        raise KeyError(f"Invalid key string: '{key}'")

    @property
    def labels(self) -> list[str]:
        """A list of labels for each field."""
        own_label = f" [{self.name}]" if self.name else ""

        labels = []
        for field_data in self.metadata.fields.values():
            labels.append(field_data.description + own_label)
        return labels

    @property
    def is_polychromatic(self) -> bool:
        """Whether the output represents polychromatic MTF data."""
        return len(self.metadata.waves) > 1

    @property
    def sag(self) -> DoubleOrStructArrayQuantityTy:
        """An array mapping field names to sagittal MTF data."""
        dtypes = []
        for fld in self.metadata.fields:
            dtypes.append((fld, float))

        if len(dtypes) == 1:  # just one field, return a standard array of the data
            name, _ = dtypes[0]
            return self.y[f"{name}_sag"]  # pyright: ignore[reportIndexIssue]

        dtypes = np.dtype(dtypes)
        arr = np.zeros(self._x.m.size, dtype=dtypes)
        for name in dtypes.names:  # pyright: ignore[reportOptionalIterable]
            arr[name][:] = self._y.m[f"{name}_sag"]
        return Quantity(arr, self.units_y)

    @property
    def tan(self) -> DoubleOrStructArrayQuantityTy:
        """An array mapping field names to tangential MTF data."""
        dtypes = []
        for fld in self.metadata.fields:
            dtypes.append((fld, float))

        if len(dtypes) == 1:  # just one field, return a standard array of the data
            name, _ = dtypes[0]
            return self.y[f"{name}_tan"]  # pyright: ignore[reportIndexIssue]

        dtypes = np.dtype(dtypes)
        arr = np.zeros(self._x.m.size, dtype=dtypes)
        for name in dtypes.names:  # pyright: ignore[reportOptionalIterable]
            arr[name][:] = self._y.m[f"{name}_tan"]
        return Quantity(arr, self.units_y)

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The shift focus values."""
        return self._x.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return f"{self.__xlabel} [{self.units_x}]"

    @property
    def y(self) -> StructArrayQuantityTy:
        """The Modulus of the OFT (MTF) values as a structured :class:`numpy.ndarray`."""
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x (focus shift) data."""
        return self.metadata.delta_focus.u

    @property
    def units_y(self) -> PlainUnit:
        """Units of the y (MTF) data."""
        if getattr(self.metadata, "mtf_type", None) == "phase":
            return Unit("degrees")
        return Unit("")

    def _ipython_key_completions_(self):
        return tuple(self.metadata.fields.keys()) + ("tan", "sag") + self.keys()

    def _pre_cycle_or_scan_plot_hook(self, param_name: str):
        from matplotlib.lines import Line2D

        fig, ax = get_fig_ax()
        ax = fig.gca()

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        def_color = "w" if has_dark_background() else "k"
        ax.legend(
            handles=[
                Line2D([0], [0], color=def_color, linestyle="-", label="Tangential"),
                Line2D([0], [0], color=def_color, linestyle="--", label="Sagittal"),
            ]
        )
        ax.set_title(f"{self.description}, at spatial frequency {self.metadata.freq:~P}, vs {param_name}")

        return fig

    def __cycle_or_scan_plot_hook_base(self, fig: "Figure", color: tuple[float, float, float, float]):
        ax = fig.gca()

        tan, sag = next(batched(self.keys(), 2))
        ax.plot(self._x.m, self._y.m[tan], color=color, ls="-")
        ax.plot(self._x.m, self._y.m[sag], color=color, ls="--")

    def _cycle_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamCycleSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def _scan_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamScanSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def get(self, key: Field | str) -> DoubleOrStructArrayQuantityTy | None:
        """Get Through-Focus MTF data array(s) by field object or identifying name.

        Parameters
        ----------
        key : :class:`.Field` | str
            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - "tan" for tangential data for each field
                - "sag" for sagittal data for each field

            If a field or field name is given then this will return a tuple consisting
            of two arrays: the first being the tangential data and the second the sagittal
            data. If the name is suffixed with "_tan" then a single array is returned, and
            similarly for "_sag".

            If "tan" or "sag" is given, and this output holds results for multiple fields,
            then a structured array is returned, consisting of the MTF data for each field
            as named entries. Otherwise a single array is returned for outputs holding one
            field.

        Returns
        -------
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The array(s) containing the relevant data, as outlined above. If no data is found for
            the given key, then None is returned.
        """
        try:
            return self[key]
        except KeyError:
            return None

    def has_field_data(self, field: Field | str) -> bool:
        """Check whether the output holds MTF data for the specified field / field-name.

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
        """Retrieve the entry names of the structured array :attr:`.BaseThroughFocusMtfOutput.y`."""
        return self._y.m.dtype.names or ()

    @requires_package("scipy", opt_group="scientific")
    def make_spline(self, key: Field | str, **kwargs):
        """Construct an interpolating B-spline for the results corresponding to `key`.

        Parameters
        ----------
        key : :class:`.Field` | str
            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - "tan" for tangential data for each field
                - "sag" for sagittal data for each field

        kwargs : Keyword Arguments
            Optional arguments to forward to :func:`scipy.interpolate.make_interp_spline`.

        Returns
        -------
        bspline : :class:`scipy.interpolate.BSpline`
            A BSpline object constructed from the specified data.
        """
        from scipy.interpolate import BSpline, make_interp_spline

        if isinstance(key, str) and (key.casefold() == "tan" or key.casefold() == "sag"):
            raise NotImplementedError(
                f"Constructing splines for all '{key}' data at once not yet supported. Call "
                "this method in a loop over the fields instead."
            )

        if ax := kwargs.pop("axis", None):
            logger.warning("Ignoring 'axis=%s' argument as this is determined automatically.", ax)

        axis = 0
        if isinstance(key, Field):
            # output is two arrays (tan, sag) in this case
            axis = 1

        spl: BSpline = make_interp_spline(self._x.m, self[key].m, axis=axis, **kwargs)
        return spl

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        logx: bool = False,
        logy: bool = False,
        cmap: Optional[Union[str, "Colormap"]] = None,
        tight_autoscale: bool = True,
        **_,
    ) -> tuple["Figure", "Axes"]:
        """Plot the Through Focus MTF output results on a single figure.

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

        logx : bool
            Whether to use a log-scale on the x-axis.

            Default: False

        logy : bool
            Whether to use a log-scale on the y-axis.

            Default: False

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
        from matplotlib.lines import Line2D
        import matplotlib.pyplot as plt

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        plot_func = ax.plot
        if logx and logy:
            plot_func = ax.loglog
        elif logx:
            plot_func = ax.semilogx
        elif logy:
            plot_func = ax.semilogy

        cmap_ = plt.get_cmap(cmap, int(len(self.keys()) / 2))
        colors = []
        colors.extend([cmap_(i) for i in range(cmap_.N)])

        legend_elements = []
        for (tan, sag), label, color in zip(batched(self.keys(), 2), self.labels, colors):
            plot_func(self._x.m, self._y.m[tan], color=color, ls="-")
            plot_func(self._x.m, self._y.m[sag], color=color, ls="--")
            legend_elements.extend(
                (
                    Line2D([0], [0], color=color, lw=3, label=label),
                    Line2D([0], [0], color=color, lw=2, linestyle="-", label="  Tangential"),
                    Line2D([0], [0], color=color, lw=2, linestyle="--", label="  Sagittal"),
                )
            )

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        ax.legend(handles=legend_elements)

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        ax.autoscale(enable=True, tight=tight_autoscale)

        return fig, ax


@dataclass(frozen=True, eq=False)
class BaseMtfVsFieldExecMetadata(BaseExecMetadata):
    """Base metadata for MTF versus field analysis executions."""

    waves: dict[str, WavelengthData]
    """The wavelengths used in the analysis."""
    used_pol: bool
    """Whether polarization was used in the analysis."""
    scan_type: Literal["+y", "+x", "-y", "-x", "+Elevation", "-Elevation", "+Azimuth", "-Azimuth"]
    """The type of scan performed in the analysis."""
    remove_vignetting: bool
    """Whether vignetting was removed in the analysis."""
    field_density: int
    """The density of the field sampling in the analysis."""
    lens_units: PlainUnit
    """The lens units of the underlying system that the analysis was executed on."""
    freqs: dict[str, RealQuantityTy]
    """The spatial frequencies used in the analysis."""
    field_units: PlainUnit
    """The units used for the field values in the analysis."""
    max_field_r: RealQuantityTy
    """The maximum radial field value in the analysis."""
    max_field_x: RealQuantityTy
    """The maximum X field value in the analysis."""
    max_field_y: RealQuantityTy
    """The maximum Y field value in the analysis."""
    field_normalization_type: Literal["radial", "rectangular"]
    """The type of field normalization used in the analysis."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "waves": "Wavelengths",
        "used_pol": "Polarization",
        "scan_type": "Scan Type",
        "field_density": "Field Density",
        "remove_vignetting": "Remove Vignetting",
        "freqs": "Frequencies",
        "lens_units": "Lens Units",
        "field_units": "Field Units",
        "max_field_r": "Max Field R",
        "max_field_x": "Max Field X",
        "max_field_y": "Max Field Y",
        "field_normalization_type": "Field Normalization Type",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "scan_type": lambda v: str(v).replace("elevation", "Elevation").replace("azimuth", "Azimuth"),
        "freqs": lambda v: ", ".join(f"{key}={val}".replace("/ ", "cycles/") for key, val in v.items()),
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "freqs",
        "lens_units",
        "field_units",
        "max_field_x",
        "max_field_y",
        "max_field_r",
        "field_normalization_type",
    )


T_MtfVsFieldExecMetaData = TypeVar(
    "T_MtfVsFieldExecMetaData",
    bound=BaseMtfVsFieldExecMetadata,
    default=BaseMtfVsFieldExecMetadata,
)


class BaseMtfVsFieldOutput(AnalysisOutput[T_MtfVsFieldExecMetaData]):
    """Base class for MTF versus field output analysis executions."""

    __ylabel = "Modulus of the OTF"

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: BaseMtfVsFieldExecMetadata,
        *args,
        **kwargs,
    ):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)

        dtypes = []
        if getattr(self.metadata, "includes_diff_lim", False):
            dtypes = [("diff_lim_tan", float), ("diff_lim_sag", float)]

        keys = self.metadata.freqs.keys()

        for key in keys:
            val = self.metadata.freqs.get(key, Quantity(0, Unit("1/mm"))).m
            field_name = key
            if val == 0:
                continue
            dtypes.append((f"{field_name}_tan", float))
            dtypes.append((f"{field_name}_sag", float))
        dtypes = np.dtype(dtypes)

        self._x: DoubleArrayQuantityTy = Quantity(np.array(self.TheResults.DataSeries[0].XData.Data), self.units_x)
        num_points = self._x.m.size
        y = np.zeros(num_points, dtype=dtypes)

        p_iter = iter(dtypes.names)  # pyright: ignore[reportCallIssue, reportArgumentType]
        for (tan, sag), Series in zip(zip(p_iter, p_iter), self.TheResults.DataSeries):
            assert np.allclose(self._x.m, np.array(Series.XData.Data))
            assert Series.YData.Rows == num_points
            assert Series.YData.Cols == 2

            ydata = np.array(Series.YData.Data)
            y[tan][:] = ydata[:, 0]
            y[sag][:] = ydata[:, 1]

        self._y: StructArrayQuantityTy = Quantity(y, self.units_y)

    @overload
    def __getitem__(self, key: Literal["tan", "sag"]) -> DoubleOrStructArrayQuantityTy: ...

    @overload
    def __getitem__(
        self, key: Literal["freq_1", "freq_2", "freq_3", "freq_4", "freq_5", "freq_6"]
    ) -> DoubleArrayQuantityTy: ...

    def __getitem__(self, key):
        """Get MTF data array(s) by field object or identifying name.

        Parameters
        ----------
        key : {"freq_1", "freq_2", "freq_3", "freq_4", "freq_5", "freq_6", "tan", "sag"}
            This can be "freq_1" to "freq_6", "tan" for tangential
            data for each frequency, "sag" for sagittal data for each frequency.

            If a frequency is given then this will return a tuple consisting
            of two arrays: the first being the tangential data and the second the sagittal
            data. If the name is suffixed with "_tan" then a single array is returned, and
            similarly for "_sag".

            If "tan" or "sag" is given, and this output holds results for multiple frequencies,
            then a structured array is returned, consisting of the MTF data for each frequency
            as named entries. Otherwise a single array is returned for outputs holding one
            frequency.

        Returns
        -------
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The array(s) containing the relevant data, as outlined above.
        """
        if key is None:
            raise ValueError(
                "Key cannot be None. This likely indicates that you used "
                "the 'get_field' method with an invalid input."
            )

        if not isinstance(key, str):
            raise TypeError("Expected key to be a string.")

        y = self.y

        if key in self.metadata.freqs:
            ym = y.m
            y_tan, y_sag = ym[f"{key}_tan"], ym[f"{key}_sag"]
            return Quantity(np.array([y_tan, y_sag]), self.units_y)

        if key in self.keys():
            return y[key]  # pyright: ignore[reportIndexIssue]

        if key.casefold() == "tan":
            return self.tan
        if key.casefold() == "sag":
            return self.sag

        raise KeyError(f"Invalid key string: '{key}'")

    @property
    def labels(self) -> list[str]:
        """A list of labels for each field."""
        own_label = f" [{self.name}]" if self.name else ""

        labels = []
        if getattr(self.metadata, "includes_diff_lim", False):
            labels.append("Diff. Lim." + own_label)

        for freq_name, freq_data in self.metadata.freqs.items():
            if freq_data == 0:
                continue
            labels.append(f"{freq_name} = {freq_data}{own_label}")

        return labels

    @property
    def sag(self) -> DoubleOrStructArrayQuantityTy:
        """An array mapping field names to sagittal MTF data."""
        dtypes = []
        if getattr(self.metadata, "includes_diff_lim", False):
            dtypes = [("diff_lim", float)]

        for freq_name, freq_data in self.metadata.freqs.items():
            if freq_data == 0:
                continue
            dtypes.append((freq_name, float))

        if len(dtypes) == 1:  # just one field, return a standard array of the data
            name, _ = dtypes[0]
            return self.y[f"{name}_sag"]  # pyright: ignore[reportIndexIssue]

        dtypes = np.dtype(dtypes)
        arr = np.zeros(self._x.m.size, dtype=dtypes)
        for name in dtypes.names:  # pyright: ignore[reportOptionalIterable]
            arr[name][:] = self._y.m[f"{name}_sag"]
        return Quantity(arr, self.units_y)

    @property
    def tan(self) -> DoubleOrStructArrayQuantityTy:
        """An array mapping field names to tangential MTF data."""
        dtypes = []
        if getattr(self.metadata, "includes_diff_lim", False):
            dtypes = [("diff_lim", float)]
        for freq_name, freq_data in self.metadata.freqs.items():
            if freq_data == 0:
                continue
            dtypes.append((freq_name, float))

        if len(dtypes) == 1:  # just one field, return a standard array of the data
            name, _ = dtypes[0]
            return self.y[f"{name}_tan"]  # pyright: ignore[reportIndexIssue]

        dtypes = np.dtype(dtypes)
        arr = np.zeros(self._x.m.size, dtype=dtypes)
        for name in dtypes.names:  # pyright: ignore[reportOptionalIterable]
            arr[name][:] = self._y.m[f"{name}_tan"]
        return Quantity(arr, self.units_y)

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The field values."""
        scan_type = self.metadata.scan_type
        if self.metadata.field_normalization_type == "radial":
            if scan_type in ("+x", "-x", "+y", "-y", "+Elevation", "-Elevation", "+Azimuth", "-Azimuth"):
                field_scale = self.metadata.max_field_r.m
                reverse = scan_type in ("-x", "-y", "-Azimuth", "-Elevation")
            else:
                raise ValueError(f"Invalid scan type: '{scan_type}'")
        elif self.metadata.field_normalization_type == "rectangular":
            if scan_type in ("+x", "-x", "+Azimuth", "-Azimuth"):
                field_scale = self.metadata.max_field_x.m
                reverse = scan_type in ("-x", "-Azimuth")
            elif scan_type in ("+y", "-y", "+Elevation", "-Elevation"):
                field_scale = self.metadata.max_field_y.m
                reverse = scan_type in ("-y", "-Elevation")
            else:
                raise ValueError(f"Invalid scan type: '{scan_type}'")
        else:
            raise ValueError(f"Invalid field normalization type: '{self.metadata.field_normalization_type}'")

        res = self._x.m * field_scale
        if reverse:
            res = -res
        return to_quantity(res, self.units_x)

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
        """The Modulus of the OFT (MTF) values as a structured :class:`numpy.ndarray`."""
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
        """Units of the y (MTF) data."""
        return PlainUnit("")

    @property
    def is_polychromatic(self) -> bool:
        """Whether the output represents polychromatic MTF data."""
        return len(self.metadata.waves) > 1

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        return tuple(self.metadata.fields.keys()) + ("tan", "sag") + self.keys()  # type: ignore[attr-defined]

    def _scan_solution_plot_hook(self, fig, colors: tuple[tuple[float, float, float, float]]):
        """Plot hook method used by :class:`OutputParamScanSolution` for automated plotting."""
        from matplotlib.figure import Figure
        from matplotlib.lines import Line2D

        if not isinstance(fig, Figure):
            raise TypeError()

        ax = fig.gca()

        p_iter = iter(self.keys())
        for (tan, sag), color in zip(zip(p_iter, p_iter), colors):
            ax.plot(self.x.m, self._y.m[tan], color=color, ls="-")
            ax.plot(self.x.m, self._y.m[sag], color=color, ls="--")

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        def_color = "w" if has_dark_background() else "k"
        ax.legend(
            handles=[
                Line2D([0], [0], color=def_color, linestyle="-", label="Tangential"),
                Line2D([0], [0], color=def_color, linestyle="--", label="Sagittal"),
            ]
        )

    @overload
    def get(self, key: Literal["tan", "sag"]) -> DoubleOrStructArrayQuantityTy | None: ...

    @overload
    def get(
        self, key: Literal["freq_1", "freq_2", "freq_3", "freq_4", "freq_5", "freq_6"]
    ) -> DoubleArrayQuantityTy | None: ...

    def get(self, key):
        """Retrieve the MTF data for a given field, or other identifying name.

        Parameters
        ----------
        key : {"freq_1", "freq_2", "freq_3", "freq_4", "freq_5", "freq_6", "tan", "sag"}
            This can be "freq_1" to "freq_6", "tan" for tangential
            data for each frequency, "sag" for sagittal data for each frequency.

            If a frequency is given then this will return a tuple consisting
            of two arrays: the first being the tangential data and the second the sagittal
            data. If the name is suffixed with "_tan" then a single array is returned, and
            similarly for "_sag".

            If "tan" or "sag" is given, and this output holds results for multiple frequencies,
            then a structured array is returned, consisting of the MTF data for each frequency
            as named entries. Otherwise a single array is returned for outputs holding one
            frequency.

        Returns
        -------
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`] | None
            The array(s) containing the relevant data, as outlined above. If the output does
            not hold data corresponding to `key`, then `None` will be returned instead.
        """
        try:
            return self[key]
        except KeyError:
            return None

    def keys(self) -> tuple[str, ...]:
        """Retrieve the entry names of the structured array :attr:`.BaseMtfVsFieldOutput.y`."""
        return self._y.m.dtype.names or ()

    @requires_package("scipy", opt_group="scientific")
    def make_spline(self, key: str, **kwargs):
        """Construct an interpolating B-spline for the results corresponding to `key`.

        Parameters
        ----------
        key : {"freq_1", "freq_2", "freq_3", "freq_4", "freq_5", "freq_6", "tan", "sag"}
            This can be "freq_1" to "freq_6", "tan" for tangential
            data for each frequency, "sag" for sagittal data for each frequency.

        kwargs : Keyword Arguments
            Optional arguments to forward to :func:`scipy.interpolate.make_interp_spline`.

        Returns
        -------
        bspline : :class:`scipy.interpolate.BSpline`
            A BSpline object constructed from the specified data.
        """
        from scipy.interpolate import BSpline, make_interp_spline

        if isinstance(key, str) and key.casefold() in (
            "tan",
            "sag",
        ):
            raise NotImplementedError(
                f"Constructing splines for all '{key}' data at once not yet supported. Call "
                "this method in a loop over the frequencies instead."
            )

        if ax := kwargs.pop("axis", None):
            logger.warning("Ignoring 'axis=%s' argument as this is determined automatically.", ax)

        axis = 0
        if key in self.metadata.freqs.keys():
            # output is two arrays (tan, sag) in this case
            axis = 1

        spl: BSpline = make_interp_spline(
            self.x.m, self[key].m, axis=axis, **kwargs  # pyright: ignore[reportCallIssue, reportArgumentType]
        )
        return spl

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        logx: bool = False,
        logy: bool = False,
        cmap: str | None = None,
        tight_autoscale: bool = True,
        **_,
    ) -> tuple["Figure", "Axes"]:
        """Plot the MTF versus spatial frequency output results on a single figure.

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

        logx : bool
            Whether to use a log-scale on the x-axis.

            Default: False

        logy : bool
            Whether to use a log-scale on the y-axis.

            Default: False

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
        from matplotlib.lines import Line2D
        import matplotlib.pyplot as plt

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        plot_func = ax.plot
        if logx and logy:
            plot_func = ax.loglog
        elif logx:
            plot_func = ax.semilogx
        elif logy:
            plot_func = ax.semilogy

        has_diff_lim = getattr(self.metadata, "includes_diff_lim", False)
        cmap_ = plt.get_cmap(cmap, int(len(self.keys()) / 2) - int(has_diff_lim))
        colors = []
        if has_diff_lim:
            colors.append("k")
        colors.extend([cmap_(i) for i in range(cmap_.N)])
        p_iter = iter(self.keys())
        legend_elements = []
        for (tan, sag), label, color in zip(zip(p_iter, p_iter), self.labels, colors):
            plot_func(self.x.m, self._y.m[tan], color=color, ls="-")
            plot_func(self.x.m, self._y.m[sag], color=color, ls="--")
            legend_elements.extend(
                (
                    Line2D([0], [0], color=color, lw=3, label=label),
                    Line2D([0], [0], color=color, lw=2, linestyle="-", label="  Tangential"),
                    Line2D([0], [0], color=color, lw=2, linestyle="--", label="  Sagittal"),
                )
            )

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        ax.legend(handles=legend_elements)

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        ax.autoscale(enable=True, tight=tight_autoscale)
        ax.set_ylim(bottom=0, top=1)
        if self.metadata.scan_type in ("-x", "-y", "-Elevation", "-Azimuth"):
            ax.set_xlim(left=self.x.m[0], right=self.x.m[-1])

        return fig, ax


##### FFT-MTF #####


@dataclass(frozen=True, eq=False)
class FftMtfExecMetadata(BaseMtfExecMetadata):
    """FFT-MTF analysis execution metadata."""

    surf_info: BasicEditorRowInfo
    """Information about the surface at which the FFT-MTF was evaluated."""
    mtf_type: Literal["modulation", "real", "imag", "phase", "square"]
    """The type of MTF response being analyzed."""
    includes_diff_lim: bool
    """Whether the FFT-MTF analysis results include diffraction limited data."""

    _name_formatter = {
        **BaseMtfExecMetadata._name_formatter,
        "surf_info": "Surface",
        "mtf_type": "Response Type",
        "includes_diff_lim": "Diff. Lim. Data",
    }

    _value_formatter = {
        **BaseMtfExecMetadata._value_formatter,
        "mtf_type": lambda v: v.capitalize(),
    }

    _exclude_from_title = (
        *BaseMtfExecMetadata._exclude_from_title,
        "surf_info",
        "includes_diff_lim",
    )

    _title_base_levels: ClassVar[int] = 1


class FftMtfOutput(BaseMtfOutput[FftMtfExecMetadata]):
    """Analysis results class for FFT-MTF analysis executions."""

    def __init__(self, TheResults, metadata: FftMtfExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type=AnalysisType.FftMtf, metadata=metadata, *args, **kwargs)

    def __getitem__(self, key):  # pyright: ignore[reportIncompatibleMethodOverride]
        """Get MTF data array(s) by field object or identifying name.

        Parameters
        ----------
        key : :class:`.Field` | str
            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - "tan" for tangential data for each field
                - "sag" for sagittal data for each field
                - "diff_lim" for diffraction limited data

            If a field or field name is given then this will return a tuple consisting
            of two arrays: the first being the tangential data and the second the sagittal
            data. If the name is suffixed with "_tan" then a single array is returned, and
            similarly for "_sag".

            If "tan" or "sag" is given, and this output holds results for multiple fields,
            then a structured array is returned, consisting of the MTF data for each field
            as named entries. Otherwise a single array is returned for outputs holding one
            field.

        Returns
        -------
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The array(s) containing the relevant data, as outlined above.

        Raises
        ------
        KeyError
            If `key` is a string that does not match any of the expected formats, or if it
            is a field object whose name does not match any of the fields in this output.
        TypeError
            If `key` is not a string or a field object.
        ValueError
            If `key` is None. This likely indicates that the 'get_field' method was used with an invalid input.
        """
        if isinstance(key, str) and key.casefold() == "diff_lim":
            if not self.has_diff_lim_data:
                raise KeyError("This FFT-MTF output does not contain diffraction limited data.")

            ym = self.y.m
            y_tan, y_sag = ym["diff_lim_tan"], ym["diff_lim_sag"]
            return Quantity(np.array([y_tan, y_sag]), self.units_y)

        return super().__getitem__(key)

    @property
    def description(self) -> str:
        """A brief description of what this FFT-MTF output represents."""
        return (
            f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic MTF "
            f"at Surface: {self.metadata.surf_info.label}"
        )

    @property
    def has_diff_lim_data(self) -> bool:
        """Whether the output holds MTF data for the diffraction limited case."""
        return self.metadata.includes_diff_lim


@dataclass(frozen=True, eq=False)
class FftThroughFocusMtfExecMetadata(BaseThroughFocusMtfExecMetadata):
    """FFT Through Focus MTF analysis execution metadata."""

    mtf_type: Literal["modulation", "real", "imag", "phase", "square"]
    """The type of MTF response being analyzed."""

    _name_formatter = {
        **BaseThroughFocusMtfExecMetadata._name_formatter,
        "mtf_type": "Response Type",
    }

    _value_formatter = {
        **BaseThroughFocusMtfExecMetadata._value_formatter,
        "mtf_type": lambda v: v.capitalize(),
    }

    _exclude_from_title = (*BaseThroughFocusMtfExecMetadata._exclude_from_title,)

    _title_base_levels: ClassVar[int] = 1


class FftThroughFocusMtfOutput(BaseThroughFocusMtfOutput[FftThroughFocusMtfExecMetadata]):
    """Analysis results class for FFT Through Focus MTF analysis executions."""

    def __init__(self, TheResults, metadata: FftThroughFocusMtfExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.FftThroughFocusMtf,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this FFT Through Focus MTF output represents."""
        return f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic MTF"


class FftMtfVsFieldExecMetadata(BaseMtfVsFieldExecMetadata):
    """FFT MTF versus field analysis execution metadata."""

    _title_base_levels: ClassVar[int] = 1


class FftMtfVsFieldOutput(BaseMtfVsFieldOutput[FftMtfVsFieldExecMetadata]):
    """Analysis results class for FFT MTF versus field analysis executions."""

    def __init__(self, TheResults, metadata: FftMtfVsFieldExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.FftMtfvsField,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this FFT MTF versus field output represents."""
        return f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic MTF versus Field"


##### Huygens MTF #####


@dataclass(frozen=True, eq=False)
class HuygensMtfExecMetadata(BaseMtfExecMetadata):
    """Huygens MTF analysis execution metadata."""

    _title_base_levels: ClassVar[int] = 1


class HuygensMtfOutput(BaseMtfOutput[HuygensMtfExecMetadata]):
    """Analysis results class for Huygens MTF analysis executions."""

    def __init__(self, TheResults, metadata: HuygensMtfExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.HuygensMtf,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this Huygens MTF output represents."""
        return f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic Diffraction MTF"


@dataclass(frozen=True, eq=False)
class HuygensThroughFocusMtfExecMetadata(BaseThroughFocusMtfExecMetadata):
    """Huygens Through Focus MTF analysis execution metadata."""

    _exclude_from_title = (*BaseThroughFocusMtfExecMetadata._exclude_from_title,)

    _title_base_levels: ClassVar[int] = 1


class HuygensThroughFocusMtfOutput(BaseThroughFocusMtfOutput[HuygensThroughFocusMtfExecMetadata]):
    """Analysis results class for Huygens Through Focus MTF analysis executions."""

    def __init__(self, TheResults, metadata: HuygensThroughFocusMtfExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.HuygensThroughFocusMtf,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this Huygens Through Focus MTF output represents."""
        return f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic MTF"


class HuygensMtfVsFieldExecMetadata(BaseMtfVsFieldExecMetadata):
    """Huygens MTF versus field analysis execution metadata."""

    image_delta: float
    """The image delta value for the Huygens MTF versus field analysis."""

    _name_formatter = {
        **BaseMtfVsFieldExecMetadata._name_formatter,
        "image_delta": "Image Delta",
    }

    _exclude_from_title = (
        *BaseMtfVsFieldExecMetadata._exclude_from_title,
        "image_delta",
    )

    _title_base_levels: ClassVar[int] = 1


class HuygensMtfVsFieldOutput(BaseMtfVsFieldOutput[HuygensMtfVsFieldExecMetadata]):
    """Analysis results class for Huygens MTF versus field analysis executions."""

    def __init__(self, TheResults, metadata: HuygensMtfVsFieldExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.HuygensMtfvsField,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this Huygens MTF versus field output represents."""
        return f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic Diffraction MTF versus Field"


##### Geometric MTF #####


@dataclass(frozen=True, eq=False)
class GeometricMtfExecMetadata(BaseMtfExecMetadata):
    """Geometric MTF analysis execution metadata."""

    mult_by_diff_lim: bool
    """Whether the geometric MTF is multiplied by the diffraction limit."""
    scattered_rays: bool
    """Whether scattered rays are considered in the geometric MTF analysis."""

    _name_formatter = {
        **BaseMtfExecMetadata._name_formatter,
        "mult_by_diff_lim": "Diff. Lim. Scaled",
        "scattered_rays": "Ray Scattering",
    }

    _exclude_from_title = (
        *BaseMtfExecMetadata._exclude_from_title,
        "mult_by_diff_lim",
    )

    _title_base_levels: ClassVar[int] = 1


class GeometricMtfOutput(BaseMtfOutput[GeometricMtfExecMetadata]):
    """Analysis results class for Geometric MTF analysis executions."""

    def __init__(self, TheResults, metadata: GeometricMtfExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.GeometricMtf,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this Geometric MTF output represents."""
        pre = ""
        if self.metadata.mult_by_diff_lim:
            pre = "Diff. Lim. Scaled "
        return pre + f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic Geometric MTF"


@dataclass(frozen=True, eq=False)
class NscGeometricMtfExecMetadata(BaseMtfExecMetadata):
    """NSC Geometric MTF analysis execution metadata."""

    detector_info: BasicEditorRowInfo
    """Information about the detector used in the NSC Geometric MTF analysis."""
    zrd_file: Optional[Path]
    """Path to the possible ray database file used in the NSC Geometric MTF analysis."""
    ray_filter: str
    """The ray filter applied in the NSC Geometric MTF analysis."""

    _name_formatter = {
        **BaseMtfExecMetadata._name_formatter,
        "detector_info": "Detector",
        "zrd_file": "Ray Database File",
        "ray_filter": "Ray Filter",
    }

    _value_formatter = {
        **BaseMtfExecMetadata._value_formatter,
        "zrd_file": quoted,
    }

    _exclude_from_title = (
        *BaseMtfExecMetadata._exclude_from_title,
        "zrd_file",
        "ray_filter",
    )

    _title_base_levels: ClassVar[int] = 1


class NscGeometricMtfOutput(BaseMtfOutput[NscGeometricMtfExecMetadata]):
    """Analysis results class for NSC Geometric MTF analysis executions."""

    def __init__(self, TheResults, metadata: NscGeometricMtfExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.NSCGeometricMtf,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this NSC Geometric MTF output represents."""
        return "NSC Geometric MTF"


@dataclass(frozen=True, eq=False)
class GeometricThroughFocusMtfExecMetadata(BaseThroughFocusMtfExecMetadata):
    """Geometric Through Focus MTF analysis execution metadata."""

    mult_by_diff_lim: bool
    """Whether the geometric through focus MTF is multiplied by the diffraction limit."""
    scattered_rays: bool
    """Whether scattered rays are considered in the geometric through focus MTF analysis."""

    _name_formatter = {
        **BaseThroughFocusMtfExecMetadata._name_formatter,
        "mult_by_diff_lim": "Diff. Lim. Scaled",
        "scattered_rays": "Ray Scattering",
    }

    _exclude_from_title = (
        *BaseThroughFocusMtfExecMetadata._exclude_from_title,
        "mult_by_diff_lim",
    )

    _title_base_levels: ClassVar[int] = 1


class GeometricThroughFocusMtfOutput(BaseThroughFocusMtfOutput[GeometricThroughFocusMtfExecMetadata]):
    """Analysis results class for Geometric Through Focus MTF analysis executions."""

    def __init__(self, TheResults, metadata: GeometricThroughFocusMtfExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.GeometricThroughFocusMtf,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this Geometric Through Focus MTF output represents."""
        return f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic MTF "


@dataclass(frozen=True, eq=False)
class GeometricMtfVsFieldExecMetadata(BaseMtfVsFieldExecMetadata):
    """Metadata for Geometric MTF vs Field analysis executions."""

    mult_by_diff_lim: bool
    """Whether the geometric MTF vs Field is multiplied by the diffraction limit."""
    scattered_rays: bool
    """Whether scattered rays are considered in the geometric MTF vs Field analysis."""

    _name_formatter = {
        **BaseMtfVsFieldExecMetadata._name_formatter,
        "mult_by_diff_lim": "Diff. Lim. Scaled",
        "scattered_rays": "Ray Scattering",
    }

    _exclude_from_title = (
        *BaseMtfVsFieldExecMetadata._exclude_from_title,
        "mult_by_diff_lim",
    )

    _title_base_levels: ClassVar[int] = 1


class GeometricMtfVsFieldOutput(BaseMtfVsFieldOutput[GeometricMtfVsFieldExecMetadata]):
    """Analysis results class for Geometric MTF vs Field analysis executions."""

    def __init__(self, TheResults, metadata: GeometricMtfVsFieldExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.GeometricMtfvsField,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this Geometric MTF vs Field output represents."""
        assert isinstance(self.metadata, GeometricMtfVsFieldExecMetadata)
        descr_prefix = "Diff. Lim. Scaled " if self.metadata.mult_by_diff_lim else ""
        return (
            f"{descr_prefix}{'Poly' if self.is_polychromatic else 'Mono'}chromatic "
            f"Geometric MTF vs {self.metadata.scan_type.replace('_', ' ').title()} Field"
        )
