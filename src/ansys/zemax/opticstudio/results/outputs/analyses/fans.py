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

"""Aberration fan output classes."""

from dataclasses import dataclass
import itertools
import logging
import math
from typing import TYPE_CHECKING, ClassVar, Literal, Optional, Sequence, Union, cast, overload

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity, Unit
from ...._typing import TypeVar
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field, FieldData
from ....sysdata.wavelength import Wavelength, WavelengthData
from ....utilities._type_aliases import (
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    RealQuantityTy,
    StructArrayQuantityTy,
)
from ....utilities.misc import is_iterable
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

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class BaseFanExecMetadata(BaseExecMetadata):
    """Base metadata for Fan analysis executions."""

    fields: dict[str, FieldData]
    """The fields used in the fan analysis."""
    waves: dict[str, WavelengthData]
    """The wavelengths used in the fan analysis."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "waves": "Wavelengths",
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("fields",)


T_FanExecMetaData = TypeVar("T_FanExecMetaData", bound=BaseFanExecMetadata, default=BaseFanExecMetadata)


class BaseFanOutput(AnalysisOutput[T_FanExecMetaData]):
    """Base class for aberration fan analysis executions."""

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: T_FanExecMetaData,
        *args,
        **kwargs,
    ):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)
        num_fields = len(self.metadata.fields)
        num_waves = len(self.metadata.waves)

        dtypes = []
        for field in self.metadata.fields:
            for wave in self.metadata.waves:
                dtypes.append((f"{field}_{wave}_tan", float))
                dtypes.append((f"{field}_{wave}_sag", float))
        dtypes = np.dtype(dtypes)

        assert len(self.TheResults.DataSeries) == 2 * num_fields

        self._x = np.array(self.TheResults.DataSeries[0].XData.Data)
        num_points = self._x.size
        y = np.zeros(num_points, dtype=dtypes)

        for field, plane, Series in zip(
            itertools.chain.from_iterable((v, v) for v in self.metadata.fields),
            ("tan", "sag") * num_fields,
            self.TheResults.DataSeries,
        ):
            assert np.allclose(self._x, np.array(Series.XData.Data))
            assert Series.YData.Rows == num_points

            ydata = np.array(Series.YData.Data)
            for i, wave in enumerate(self.metadata.waves):
                y[f"{field}_{wave}_{plane}"][:] = ydata[:, i]

            # For single wavelength mode all other data columns should be NaNs,
            # so do a sanity check for that here
            for i in range(num_waves, Series.NumSeries):
                assert np.isnan(ydata[:, i]).all()

        self._y: StructArrayQuantityTy = Quantity(y, self.units_y)

    @overload
    def __getitem__(self, key: tuple[Field | str, Wavelength | str]) -> DoubleArrayQuantityTy: ...
    @overload
    def __getitem__(self, key: Field | Wavelength) -> StructArrayQuantityTy: ...
    @overload
    def __getitem__(self, key: str) -> DoubleArrayQuantityTy: ...

    def __getitem__(self, key):
        """Get fan data array(s) by field, wavelength, or name.

        Parameters
        ----------
        key : tuple[:class:`Field` | str, :class:`Wavelength` | str] | :class:`Field` | :class:`Wavelength` | str
            The key to access the fan data array(s). This can be a tuple of (field, wavelength),
            a single field, a single wavelength, or an identifying name.

        Returns
        -------
        data : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The requested data array(s) with appropriate units. If the key is a :class:`.Field` or :class:`.Wavelength`
            object then then returned array will be a structured array containing all data columns for the given field
            or wavelength, respectively.

        Raises
        ------
        KeyError
            If the specified key does not correspond to any existing data array(s) in the output.

        TypeError
            If the key is not of an expected type or format.

        ValueError
            If the key is a tuple but contains None for either the field or wavelength, which likely indicates that
            one of the 'get_field' or 'get_wavelength' methods was used with no valid input.
        """
        y = self.y

        if is_iterable(key):
            if len(key) != 2:
                raise TypeError(
                    "Expected key to be a tuple of the (field, wavelength), a single "
                    "field, a single wavelength, or an identifying name."
                )

            maybe_field, maybe_wave = key
            if maybe_field is None or maybe_wave is None:
                raise ValueError(
                    "Neither field nor wavelength in the key tuple can be None. This likely indicates "
                    "that you used one of the 'get_field' or 'get_wavelength' methods with no valid input."
                )
            if isinstance(maybe_field, Field):
                field = maybe_field.name
            else:
                field = maybe_field
            if isinstance(maybe_wave, Wavelength):
                wave = maybe_wave.name
            else:
                wave = maybe_wave

            if field not in self.metadata.fields:
                raise KeyError(f"No output exists for field named '{field}'")
            if wave not in self.metadata.waves:
                raise KeyError(f"No output exists for wavelength named '{wave}'")

            ym = y.m
            y_tan, y_sag = ym[f"{field}_{wave}_tan"], ym[f"{field}_{wave}_sag"]
            return Quantity(np.array([y_tan, y_sag]), self.units_y)

        if isinstance(key, Field):
            field = key.name
            if field not in self.metadata.fields:
                raise KeyError(f"No output exists for field named '{field}'")

            dtypes = np.dtype([(name.replace(f"{field}_", ""), float) for name in self.keys() if field in name])
            arr = np.zeros(self._x.size, dtype=dtypes)
            for name in dtypes.names:  # pyright: ignore[reportOptionalIterable]
                arr[name][:] = y.m[f"{field}_{name}"]
            return Quantity(arr, self.units_y)

        if isinstance(key, Wavelength):
            wave = key.name
            if wave not in self.metadata.waves:
                raise KeyError(f"No output exists for wavelength named '{wave}'")

            dtypes = np.dtype([(name.replace(f"{wave}_", ""), float) for name in self.keys() if wave in name])
            arr = np.zeros(self._x.size, dtype=dtypes)
            for name in dtypes.names:  # pyright: ignore[reportOptionalIterable]
                arr[name][:] = y.m[name.replace("_", f"_{wave}_")]
            return Quantity(arr, self.units_y)

        if not isinstance(key, str):
            raise TypeError(
                "Expected key to be a tuple of the (field, wavelength), a single "
                "field, a single wavelength, or an identifying name."
            )

        return y[key]  # pyright: ignore[reportIndexIssue]

    @property
    def labels(self) -> list[str]:
        """A list of labels for each wavelength."""
        own_label = f" [{self.name}]" if self.name else ""
        return [wave.description + own_label for wave in self.metadata.waves.values()]

    @property
    def header(self) -> str:
        """Header text for the fan output."""
        return super().header + "\n\n" + self.title

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return "Pupil"

    @property
    def x(self) -> DoubleArrayTy:
        """The normalized pupil coordinate values."""
        return self._x.copy()

    @property
    def y(self) -> StructArrayQuantityTy:
        """The aberration data as a structured :class:`numpy.ndarray`."""
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        return self.keys()

    @overload
    def get(self, key: tuple[Field | str | None, Wavelength | str | None]) -> DoubleArrayQuantityTy | None: ...
    @overload
    def get(self, key: Field | Wavelength) -> StructArrayQuantityTy | None: ...
    @overload
    def get(self, key: str) -> DoubleArrayQuantityTy | None: ...

    def get(self, key):
        """Retrieve the fan data for a given field, wavelength combination, or other identifier.

        Parameters
        ----------
        key : tuple[:class:`Field` | str, :class:`Wavelength` | str] | :class:`Field` | :class:`Wavelength` | str
            The key to access the fan data array(s). This can be a tuple of (field, wavelength),
            a single field, a single wavelength, or an identifying name.

        Returns
        -------
        data : :class:`pint.Quantity`[:class:`numpy.ndarray`] | None
            The requested data array(s) with appropriate units. If the key is a :class:`.Field` or :class:`.Wavelength`
            object then then returned array will be a structured array containing all data columns for the given field
            or wavelength, respectively.

            If the specified key does not correspond to any existing data in the output, then None is returned.
        """
        try:
            return self[key]
        except KeyError:
            return None

    def has_field_data(self, field: Field | str) -> bool:
        """Check whether the output holds aberration data for the specified field / field-name.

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

    def has_wave_data(self, wave: Wavelength | str) -> bool:
        """Check whether the output holds aberration data for the specified wavelength / wave-name.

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

        return wave in self.metadata.waves

    def keys(self) -> tuple[str, ...]:
        """Retrieve the entry names of the structured array :attr:`BaseFanOutput.y`."""
        return self._y.m.dtype.names or ()

    @requires_package("scipy", opt_group="scientific")
    def make_spline(self, key: tuple[Field | str, Wavelength | str] | str, **kwargs):
        """Construct an interpolating B-spline for the results corresponding to `key`.

        Parameters
        ----------
        key : tuple[:class:`.Field` | str, :class:`.Wavelength` | str] | str
            This can be: a tuple of the field (or field name) and wavelength (or wavelength
            name), or a string identifying the array column.

        kwargs : Keyword Arguments
            Optional arguments to forward to :func:`scipy.interpolate.make_interp_spline`.

        Returns
        -------
        bspline : :class:`scipy.interpolate.BSpline`
            A BSpline object constructed from the specified data.
        """
        from scipy.interpolate import BSpline, make_interp_spline

        if isinstance(key, (Field, Wavelength)):
            raise NotImplementedError(
                f"Constructing splines for structured data arrays not yet supported. Call "
                "this method in a loop over the fields, wavelengths instead if needed."
            )

        if ax := kwargs.pop("axis", None):
            logger.warning("Ignoring 'axis=%s' argument as this is determined automatically.", ax)

        spl: BSpline = make_interp_spline(self._x, self[key].m, axis=1 if is_iterable(key) else 0, **kwargs)
        return spl

    def _pre_cycle_or_scan_plot_hook(self, param_name: str):
        from matplotlib.axes import Axes
        from matplotlib.lines import Line2D

        has_twin_axes = isinstance(self.ylabel, tuple)
        field_names = tuple(self.metadata.fields.keys())
        N = len(field_names)
        cols = math.ceil(math.sqrt(N))
        rows = math.ceil(N / cols)

        fig, axes = get_fig_ax(nrows=rows, ncols=cols, squeeze=False)
        for ax in axes.flatten()[N:]:  # pyright: ignore[reportAttributeAccessIssue]
            fig.delaxes(ax)

        for idx in range(N):
            ax = cast(Axes, axes[divmod(idx, cols)])  # type: ignore
            field_name = field_names[idx]

            ax.set_xlabel(self.xlabel)
            ylabel = self.ylabel
            if has_twin_axes:  # For Ray Aberration Fan plots
                ylabel_t, ylabel_s = ylabel
                ax.set_ylabel(ylabel_t)
                ax_s = ax.twinx()
                ax_s.set_ylabel(ylabel_s)
                ax_s.grid(False)
                ax_s.set_title(" ")
            else:
                ax.set_ylabel(ylabel)

            ax.set_title(f"{self.metadata.fields[field_name].description} vs {param_name}")

        def_color = "w" if has_dark_background() else "k"
        fig.legend(
            handles=[
                Line2D([0], [0], color=def_color, lw=2, linestyle="-", label="  Tangential"),
                Line2D([0], [0], color=def_color, lw=2, linestyle="--", label="  Sagittal"),
            ]
        )

        w, h = fig.get_size_inches()
        fig.set_size_inches(rows * w, cols * h)

        return fig

    def __cycle_or_scan_plot_hook_base(self, fig: "Figure", color: tuple[float, float, float, float]):
        has_twin_axes = isinstance(self.ylabel, tuple)
        field_names = tuple(self.metadata.fields.keys())
        N = len(field_names)
        wave_name = next(iter(self.metadata.waves.keys()))

        for idx in range(N):
            ax = fig.axes[idx]
            ax_s = fig.axes[idx + N] if has_twin_axes else ax
            field_name = field_names[idx]

            ax.plot(self._x, self._y.m[f"{field_name}_{wave_name}_tan"], color=color, ls="-")
            ax_s.plot(self._x, self._y.m[f"{field_name}_{wave_name}_sag"], color=color, ls="--")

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
    ) -> tuple["Figure", Union["Axes", Sequence["Axes"]]]:
        """Plot the OPD fan output results on a single figure.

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

        axes : :class:`matplotlib.axes.Axes` | Sequence[:class:`matplotlib.axes.Axes`]
            The corresponding axes object(s).
        """
        from matplotlib.axes import Axes
        from matplotlib.lines import Line2D
        import matplotlib.pyplot as plt

        field_names = tuple(self.metadata.fields.keys())
        wave_names = tuple(self.metadata.waves.keys())

        N = len(field_names)
        cols = math.ceil(math.sqrt(N))
        rows = math.ceil(N / cols)

        fig, axes = get_fig_ax(fig, nrows=rows, ncols=cols, squeeze=False)
        assert is_iterable(axes)

        for ax in axes.flatten()[N:]:  # pyright: ignore[reportAttributeAccessIssue]
            fig.delaxes(ax)

        cmap_ = plt.get_cmap(cmap, len(wave_names))
        colors = [cmap_(i) for i in range(cmap_.N)]

        for idx in range(N):
            ax = cast(Axes, axes[divmod(idx, cols)])  # type: ignore

            ax.set_xlabel(self.xlabel)
            ylabel = self.ylabel
            if isinstance(ylabel, tuple):  # For Ray Aberration Fan plots
                ylabel_t, ylabel_s = ylabel
                ax.set_ylabel(ylabel_t)
                ax2 = ax.twinx()
                ax2.set_ylabel(ylabel_s)
                ax2.grid(False)
            else:
                ax2 = None
                ax.set_ylabel(ylabel)

            field_name = field_names[idx]
            for wave_name, color in zip(wave_names, colors):
                ax.plot(self._x, self._y.m[f"{field_name}_{wave_name}_tan"], color=color, ls="-")
                if ax2 is None:
                    ax_s = ax
                else:
                    ax_s = ax2
                ax_s.plot(self._x, self._y.m[f"{field_name}_{wave_name}_sag"], color=color, ls="--")

            ax.set_title(self.metadata.fields[field_name].description)

            ax.autoscale(enable=True, tight=tight_autoscale)

        legend_elements = []
        for label, color in zip(self.labels, colors):
            legend_elements.extend(
                (
                    Line2D([0], [0], color=color, lw=3, label=label),
                    Line2D([0], [0], color=color, lw=2, linestyle="-", label="  Tangential"),
                    Line2D([0], [0], color=color, lw=2, linestyle="--", label="  Sagittal"),
                )
            )
        fig.legend(handles=legend_elements)

        w, h = fig.get_size_inches()
        fig.set_size_inches(rows * w, cols * h)

        if N == 1:
            return fig, axes[0, 0]  # type: ignore
        return fig, axes  # type: ignore


##### Optical Path Difference #####


@dataclass(frozen=True, eq=False)
class OpdFanExecMetadata(BaseFanExecMetadata):
    """OPD Fan analysis execution metadata."""

    surf_info: BasicEditorRowInfo
    """Information about the surface at which the OPD fan was evaluated."""

    _name_formatter = {
        **BaseFanExecMetadata._name_formatter,
        "surf_info": "Surface",
    }

    _exclude_from_title = (
        *BaseFanExecMetadata._exclude_from_title,
        "surf_info",
    )

    _title_base_levels: ClassVar[int] = 1


class OpticalPathFanOutput(BaseFanOutput[OpdFanExecMetadata]):
    """Analysis results class for OPD Fan analysis executions."""

    def __init__(self, TheResults, metadata: OpdFanExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.OpticalPathFan,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of the output."""
        return "Optical Path Difference versus Pupil Coordinates " f"at Surface: {self.metadata.surf_info.label}"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return "OPD [Waves]"


##### Pupil Aberration #####


@dataclass(frozen=True, eq=False)
class PupilAberrFanExecMetadata(BaseFanExecMetadata):
    """Pupil Aberration Fan analysis execution metadata."""

    _title_base_levels: ClassVar[int] = 1


class PupilAberrationFanOutput(BaseFanOutput[PupilAberrFanExecMetadata]):
    """Analysis results class for Pupil Aberration Fan analysis executions."""

    def __init__(self, TheResults, metadata: PupilAberrFanExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.PupilAberrationFan,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of the output."""
        return "Pupil Aberration versus Pupil Coordinates"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return "Pupil Aberration [%]"


##### Ray Aberration #####


@dataclass(frozen=True, eq=False)
class RayFanExecMetadata(BaseFanExecMetadata):
    """Ray Aberration Fan analysis execution metadata."""

    surf_info: BasicEditorRowInfo
    """Information about the surface at which the ray fan was evaluated."""
    tangential: Literal["x", "y"]
    """The tangential component of the ray fan, either 'x' or 'y'."""
    sagittal: Literal["x", "y"]
    """The sagittal component of the ray fan, either 'x' or 'y'."""

    _name_formatter = {
        **BaseFanExecMetadata._name_formatter,
        "surf_info": "Surface",
        "tangential": "Tangential Component",
        "sagittal": "Sagittal Component",
    }

    _exclude_from_title = (
        *BaseFanExecMetadata._exclude_from_title,
        "surf_info",
    )

    _title_base_levels: ClassVar[int] = 1


class RayFanOutput(BaseFanOutput[RayFanExecMetadata]):
    """Analysis results class for OPD Fan analysis executions."""

    def __init__(self, TheResults, metadata: RayFanExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type=AnalysisType.RayFan, metadata=metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """A brief description of the output."""
        return "Ray Aberration versus Pupil Coordinates " f"at Surface: {self.metadata.surf_info.label}"

    @property
    def ylabel(self) -> tuple[str, str]:  # pyright: ignore[reportIncompatibleMethodOverride]
        """Labels for the y-axes."""
        return (f"e{self.metadata.tangential} (tan)", f"e{self.metadata.sagittal} (sag)")

    @property
    def units_y(self) -> Unit:
        """Units of the y data."""
        return Unit("um")


##### Full Field Aberration #####


@dataclass(frozen=True, eq=False)
class FullFieldAberrationExecMetadata(BaseExecMetadata):
    """Full Field Aberration analysis execution metadata."""

    field: dict[str, FieldData]
    """The fields used in the full field aberration analysis."""
    wave: dict[str, WavelengthData]
    """The wavelengths used in the full field aberration analysis."""
    field_shape: str
    """The shape of the field used in the full field aberration analysis."""
    display: str
    """The display mode for the full field aberration analysis."""
    aberration_type: str | None
    """The type of aberration analyzed, if applicable."""
    aberration_number: int | None
    """The number of the aberration analyzed, if applicable."""
    field_units: PlainUnit
    """The units of the field used in the full field aberration analysis."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "wave": "Wavelength",
        "field_shape": "Field Shape",
        "aberration_type": "Aberration Type",
        "aberration_number": "Aberration Number",
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "field",
        "field_shape",
        "field_units",
        "aberration_type",
        "aberration_number",
    )

    _exclude_from_auto_str = ("field_units",)


class FullFieldAberrationOutput(AnalysisOutput[FullFieldAberrationExecMetadata]):
    """Analysis results class for Full Field Aberration analysis executions."""

    __xlabel = "X-Field"
    __ylabel = "Y-Field"
    __zlabel = "Aberration"

    def __init__(self, TheResults, metadata: FullFieldAberrationExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, AnalysisType.FullFieldAberration, metadata, *args, **kwargs)

        Grids = tuple(self.TheResults.DataGrids)
        if len(Grids) == 0:
            raise RuntimeError("Full Field Aberration output did not contain any data grids.")

        self.__components = self._component_labels(len(Grids))
        self.__active_component: str | None = None

        Grid = Grids[0]

        self.__dx: RealQuantityTy = Quantity(float(Grid.Dx), self.units_x)
        self.__dy: RealQuantityTy = Quantity(float(Grid.Dy), self.units_y)
        self.__nx = int(Grid.Nx)
        self.__ny = int(Grid.Ny)
        self.__xmin: RealQuantityTy = Quantity(float(Grid.MinX), self.units_x)
        self.__xmax: RealQuantityTy = cast(RealQuantityTy, self.__xmin + (self.nx - 1) * self.dx)
        self.__ymin: RealQuantityTy = Quantity(float(Grid.MinY), self.units_y)
        self.__ymax: RealQuantityTy = cast(RealQuantityTy, self.__ymin + (self.ny - 1) * self.dy)
        self.__z_by_component: dict[str, DoubleArrayTy] = {}

        for component, Grid in zip(self.__components, Grids):
            assert int(Grid.Nx) == self.nx
            assert int(Grid.Ny) == self.ny
            assert np.isclose(float(Grid.Dx), self.dx.m)
            assert np.isclose(float(Grid.Dy), self.dy.m)
            assert np.isclose(float(Grid.MinX), self.xmin.m)
            assert np.isclose(float(Grid.MinY), self.ymin.m)
            self.__z_by_component[component] = np.array(Grid.Values)

    def __setstate__(self, state):
        """Restore the state of the object."""
        super().__setstate__(state)

        if isinstance(self.__components, list):
            self.__components = tuple(self.__components)

    @staticmethod
    def _component_labels(num_grids: int) -> tuple[str, ...]:
        if num_grids == 1:
            return ("value",)
        if num_grids == 2:
            return ("magnitude", "angle")
        return tuple(f"component_{i + 1}" for i in range(num_grids))

    def _resolve_component(self, component: str | int | None = None) -> str:
        if component is None:
            return self.__active_component or self.components[0]

        if isinstance(component, int):
            return self.components[component]

        if component not in self.__z_by_component:
            raise KeyError(
                f"No Full Field Aberration component named '{component}'. Expected one of: {self.components}"
            )

        return component

    @property
    def description(self) -> str:
        """A brief description of the output."""
        abtype_str = self.metadata.aberration_type or f"Zernike {self.metadata.aberration_number}"
        return f"Full Field Aberration ({abtype_str}) " f"versus Field Coordinates ({self.metadata.field_shape})"

    @property
    def dx(self) -> RealQuantityTy:
        """Field grid spacing in x-direction."""
        return self.__dx

    @property
    def dy(self) -> RealQuantityTy:
        """Field grid spacing in y-direction."""
        return self.__dy

    @property
    def components(self) -> tuple[str, ...]:
        """Names of the data grid components contained in this output."""
        return self.__components

    @property
    def extent(self) -> DoubleArrayQuantityTy:
        """Extent of the field grid as a :class:`numpy.ndarray`."""
        return Quantity(np.array([self.xmin.m, self.xmax.m, self.ymin.m, self.ymax.m]), self.metadata.field_units)

    @property
    def grid(self) -> DoubleArrayQuantityTy:
        """An alias to :attr:`.FullFieldAberrationOutput.mesh`."""
        return self.mesh

    @property
    def mesh(self) -> DoubleArrayQuantityTy:
        """A mesh-grid of the underlying field grid data coordinates."""
        return Quantity(
            np.mgrid[self.xmin.m : self.xmax.m : self.nx * 1j, self.ymin.m : self.ymax.m : self.ny * 1j],
            self.metadata.field_units,
        )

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
        """Resolution of the field grid, equivalent to ``(nx, ny)``."""
        return self.nx, self.ny

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The x-field values of the grid."""
        return Quantity(np.linspace(self.xmin.m, self.xmax.m, self.nx), self.units_x)

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """The y-field values of the grid."""
        return Quantity(np.linspace(self.ymin.m, self.ymax.m, self.ny), self.units_y)

    @property
    def z(self) -> DoubleArrayTy:
        """The primary full field aberration data as a 2D :class:`numpy.ndarray`."""
        return self.get()

    @property
    def all_z(self) -> dict[str, DoubleArrayTy]:
        """All full field aberration data components as 2D :class:`numpy.ndarray` objects."""
        return self.__z_by_component.copy()

    @property
    def magnitude(self) -> DoubleArrayTy:
        """The magnitude component for vector-valued aberration outputs."""
        return self.get("magnitude")

    @property
    def angle(self) -> DoubleArrayTy:
        """The angle component for vector-valued aberration outputs."""
        return self.get("angle")

    @property
    def z_masked(self) -> np.ma.MaskedArray:
        """The aberration data, with NaNs masked, as a :class:`numpy.ma.MaskedArray`."""
        return np.ma.masked_invalid(self.z)

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return self.__xlabel

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel

    @property
    def zlabel(self) -> str:
        """Label for the z-axis."""
        component = self._resolve_component()
        if component != "value":
            return f"{self.__zlabel} {component.replace('_', ' ').title()}"
        return self.__zlabel

    @property
    def xmin(self) -> RealQuantityTy:
        """Smallest field grid coordinate along x-axis."""
        return self.__xmin

    @property
    def xmax(self) -> RealQuantityTy:
        """Largest field grid coordinate along x-axis."""
        return self.__xmax

    @property
    def ymin(self) -> RealQuantityTy:
        """Smallest field grid coordinate along y-axis."""
        return self.__ymin

    @property
    def ymax(self) -> RealQuantityTy:
        """Largest field grid coordinate along y-axis."""
        return self.__ymax

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x-axis data."""
        return self.metadata.field_units

    @property
    def units_y(self) -> PlainUnit:
        """Units of the y-axis data."""
        return self.metadata.field_units

    @property
    def units_z(self) -> PlainUnit:
        """Units of the computed aberration data."""
        return Unit("")

    def get(self, component: str | int | None = None) -> DoubleArrayTy:
        """Get the aberration data for a named component.

        Parameters
        ----------
        component : str | int | None
            The component of the aberration data to access. Can be specified by name or index.
            If None, the default component is used.

            Default: None

        Returns
        -------
        out : :class:`~numpy.ndarray`
            The aberration data.
        """
        return self.__z_by_component[self._resolve_component(component)]

    @requires_package("scipy", opt_group="scientific")
    def make_grid_interp(self, component: str | int | None = None, **kwargs):
        """Construct an interpolator on the full-field aberration grid space.

        Parameters
        ----------
        component : str | int | None
            The component of the aberration data to interpolate. Can be specified by name or index.
            If None, the default component is used.

            Default: None

        kwargs : Keyword Arguments
            Optional arguments to forward to :class:`scipy.interpolate.RegularGridInterpolator`.

        Returns
        -------
        interp : :class:`scipy.interpolate.RegularGridInterpolator`
            The grid interpolator object constructed from the wavefront error data.
        """
        from scipy.interpolate import RegularGridInterpolator

        z = np.ma.masked_invalid(self.get(component)).filled(0)
        return RegularGridInterpolator([self.x.m, self.y.m], z, **kwargs)

    @overload
    def plot(  # pyright: ignore[reportOverlappingOverload]
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        plot_type: Literal["image", "contour", "contourf"] = "image",
        component: str | int | None = None,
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
        component: str | int | None = None,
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
        component: str | int | None = None,
        log: bool = False,
        cmap: Optional[Union[str, "Colormap"]] = None,
        **_,
    ):
        """Plot the Full Field Aberration output results on a single figure.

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

        component : str | int | None
            The component of the aberration data to plot. Can be specified by name or index.
            If None, the default component is used.

            Default: None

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

        ax : :class:`matplotlib.Axes` | :class:`mpl_toolkits.mplot3d.Axes3D`
            The corresponding axes object(s).
        """
        from matplotlib.axes import Axes

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        previous_component = self.__active_component
        active_component = self._resolve_component(component)
        self.__active_component = active_component
        try:
            ax, _ = auto_plot_output_2D_data(self, ax, plot_type=plot_type, log=log, cmap=cmap)
            zlabel = self.zlabel
        finally:
            self.__active_component = previous_component

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        if title == True:
            title = self.title if len(self.components) == 1 else f"{self.title} - {zlabel}"
        if title:
            ax.set_title(title)

        return fig, ax

    @auto_process_plotter()
    def pvplot(
        self,
        plotter: Optional["Plotter"] = None,
        title: str | bool = True,
        component: str | int | None = None,
        cmap: Optional[Union[str, "Colormap"]] = None,
        show_edges: bool = False,
        show_scalar_bar: bool = True,
        lighting: bool = True,
        off_screen: bool = False,
        show: bool = True,
        add_logo: bool = True,
        jupyter_backend: Optional["JupyterBackendOptions"] = None,
        **kwargs,
    ) -> "Plotter":
        """Plot the Full Field Aberration results as a 3D surface using PyVista.

        Parameters
        ----------
        plotter : :class:`pyvista.Plotter` | None
            An existing PyVista plotter to add the mesh to. If ``None``, a new plotter
            will be created.

            Default: None

        title : str | bool
            A custom Axes title string, or flag indicating whether to use default title.

            Default: True, such that the default title is used.

        component : str | int | None
            The component of the aberration data to plot. Can be specified by name or index.
            If None, the default component is used.

            Default: None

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

        off_screen : bool
            Whether to create the plotter in off-screen mode.

            Default: False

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

        previous_component = self.__active_component
        active_component = self._resolve_component(component)
        self.__active_component = active_component
        try:
            plotter = auto_plot_pv_mesh_data(
                self,
                plotter,
                cmap=cmap,
                show_edges=show_edges,
                show_scalar_bar=show_scalar_bar,
                lighting=lighting,
                **kwargs,
            )
            zlabel = self.zlabel
            plotter.show_grid(
                xtitle=self.xlabel,
                ytitle=self.ylabel,
                ztitle=zlabel,
            )  # pyright: ignore[reportCallIssue]
        finally:
            self.__active_component = previous_component

        if title == True:
            title = self.title if len(self.components) == 1 else f"{self.title} - {zlabel}"
        if title:
            plotter.add_title(title, font_size=10)

        return plotter
