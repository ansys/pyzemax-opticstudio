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

"""Sequential single ray trace results."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Generic, Literal, Optional, Union, overload

import numpy as np
from pint.facets.plain import PlainUnit
from rich.table import Table as _rich_Table

from .... import Quantity, Unit
from ...._typing import TypeVar
from ....enums.analyses import AnalysisType
from ....env import tighten_log_level
from ....sysdata.field import FieldData
from ....sysdata.wavelength import WavelengthData
from ....utilities._type_aliases import (
    AnyArrayTy,
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    DoubleQuantityTy,
    Int32ArrayTy,
    StructArrayTy,
)
from ....utilities.arrays import rich_tabulate_array
from ....utilities.data import BaseFrozenData
from ....utilities.plotting import auto_process_figure, get_fig_ax, get_fig_ax3d
from ....utilities.strings import quoted
from ....utilities.units import to_quantity, value_magnitude
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure
    from mpl_toolkits.mplot3d import Axes3D


@dataclass(frozen=True, eq=False)
class BaseSingleRayTraceRaySegment(BaseFrozenData):
    """Base class for ray segment data in a single ray trace."""

    surf: np.int32
    """The surface number of the ray segment."""


@dataclass(frozen=True, eq=False)
class SingleRayTraceCosinesRealRaySegment(BaseSingleRayTraceRaySegment):
    """Data for a single ray segment in a real ray trace."""

    x: DoubleQuantityTy
    """The x-coordinate of the ray segment."""
    y: DoubleQuantityTy
    """The y-coordinate of the ray segment."""
    z: DoubleQuantityTy
    """The z-coordinate of the ray segment."""
    l: np.float64
    """The direction cosine along the x-axis."""
    m: np.float64
    """The direction cosine along the y-axis."""
    n: np.float64
    """The direction cosine along the z-axis."""
    xnorm: np.float64
    """The x-normal component of the surface normal."""
    ynorm: np.float64
    """The y-normal component of the surface normal."""
    znorm: np.float64
    """The z-normal component of the surface normal."""
    angle: DoubleQuantityTy
    """The angle of incidence of the ray segment."""
    path_length: DoubleQuantityTy
    """The path length of the ray segment."""


@dataclass(frozen=True, eq=False)
class SingleRayTraceCosinesParaxialRaySegment(BaseSingleRayTraceRaySegment):
    """Data for a single ray segment in a paraxial ray trace."""

    x: DoubleQuantityTy
    """The x-coordinate of the ray segment."""
    y: DoubleQuantityTy
    """The y-coordinate of the ray segment."""
    z: DoubleQuantityTy
    """The z-coordinate of the ray segment."""
    l: np.float64
    """The direction cosine along the x-axis."""
    m: np.float64
    """The direction cosine along the y-axis."""
    n: np.float64
    """The direction cosine along the z-axis."""


@dataclass(frozen=True, eq=False)
class SingleRayTraceTangentsRaySegment(BaseSingleRayTraceRaySegment):
    """Data for a single ray segment in a tangent angle ray trace."""

    x: DoubleQuantityTy
    """The x-coordinate of the ray segment."""
    y: DoubleQuantityTy
    """The y-coordinate of the ray segment."""
    z: DoubleQuantityTy
    """The z-coordinate of the ray segment."""
    tan_x: np.float64
    """The tangent of the angle along the x-axis."""
    tan_y: np.float64
    """The tangent of the angle along the y-axis."""


@dataclass(frozen=True, eq=False)
class SingleRayTraceYmUmYcUcRaySegment(BaseSingleRayTraceRaySegment):
    """Data for a single ray segment in a YmUmYcUc ray trace."""

    Ym: DoubleQuantityTy
    """The Y-marginal coordinate of the ray segment."""
    Um: np.float64
    """The U-marginal coordinate of the ray segment."""
    Yc: DoubleQuantityTy
    """The Y-chief coordinate of the ray segment."""
    Uc: np.float64
    """The U-chief coordinate of the ray segment."""


T_Segment = TypeVar("T_Segment", bound=BaseSingleRayTraceRaySegment)


class StructuredSingleRayTraceRayData(Generic[T_Segment], np.ndarray):  # pyright: ignore[reportGeneralTypeIssues]
    """Structured array class for real ray data in a single ray trace."""

    def __new__(cls, input_array: StructArrayTy, segment_type: type[T_Segment], units_map: dict[str, PlainUnit]):
        """Construct the structured data."""
        obj = np.asarray(input_array).view(cls)
        obj._units_map = units_map
        obj._segment_type = segment_type
        return obj

    def __array_finalize__(self, obj):
        """Finalize array creation."""
        if obj is not None:
            self._units_map: dict[str, PlainUnit] = getattr(obj, "_units_map", {})
            self._segment_type: type[T_Segment] = getattr(
                obj, "_segment_type", BaseSingleRayTraceRaySegment
            )  # pyright: ignore[reportAttributeAccessIssue]

    # fmt: off
    @overload
    def __getitem__(self, key: int) -> T_Segment: ...
    @overload
    def __getitem__(self, key: slice) -> "StructuredSingleRayTraceRayData": ...
    @overload
    def __getitem__(self, key: AnyArrayTy) -> "StructuredSingleRayTraceRayData": ...
    @overload
    def __getitem__(self, key: Literal["surf"]) -> Int32ArrayTy: ...
    @overload
    def __getitem__(self, key: Literal["x", "y", "z", "angle", "path_length", "Ym", "Yc"]) -> DoubleArrayQuantityTy: ... # noqa: E501
    @overload
    def __getitem__(self, key: Literal["l", "m", "n", "xnorm", "ynorm", "znorm", "tan_x", "tan_y", "Um", "Uc"]) -> DoubleArrayTy: ... # noqa: E501
    # fmt: on

    def __getitem__(self, key):  # type: ignore
        """Get an item from the structured ray data.

        Parameters
        ----------
        key : int | slice | array-like | {"surf", "x", "y", "z", "angle", "path_length", "Ym", "Yc",
            "l", "m", "n", "xnorm", "ynorm", "znorm", "tan_x", "tan_y", "Um", "Uc"}
            The index, slice, or field name to retrieve from the structured ray data.

        Returns
        -------
        :class:`.BaseSingleRayTraceRaySegment` | :class:`.StructuredSingleRayTraceRayData`
            | pint.Quantity | :class:`numpy.ndarray`
            The ray segment or array corresponding to the specified key.
        """
        x = super().__getitem__(key)

        if isinstance(key, int):
            return self.segment_type(
                *(
                    to_quantity(v, self._units_map[name]) if name in self._units_map else v
                    for v, name in zip(x, self.dtype.names)  # pyright: ignore[reportArgumentType]
                )
            )
        if isinstance(key, str):
            x = np.asarray(x)  # make sure it just becomes a standard numpy array object now
            # If the column is a physical quantity with units, construct
            # a Quantity around the array-view that we retrieved...
            if units := self._units_map.get(key):
                return Quantity(x, units)
        # ... otherwise just return the array-view directly
        return x

    @property
    def surf(self) -> Int32ArrayTy:
        """The surface number for each ray segment."""
        return self["surf"]

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The x-coordinate of the ray at each surface."""
        return self["x"]

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """The y-coordinate of the ray at each surface."""
        return self["y"]

    @property
    def z(self) -> DoubleArrayQuantityTy:
        """The z-coordinate of the ray at each surface."""
        return self["z"]

    @property
    def l(self) -> DoubleArrayTy:
        """The direction cosine of the ray in the x-direction at each surface."""
        return self["l"]

    @property
    def m(self) -> DoubleArrayTy:
        """The direction cosine of the ray in the y-direction at each surface."""
        return self["m"]

    @property
    def n(self) -> DoubleArrayTy:
        """The direction cosine of the ray in the z-direction at each surface."""
        return self["n"]

    @property
    def tan_x(self) -> DoubleArrayTy:
        """The tangent of the angle of the ray in the x-direction at each surface."""
        return self["tan_x"]

    @property
    def tan_y(self) -> DoubleArrayTy:
        """The tangent of the angle of the ray in the y-direction at each surface."""
        return self["tan_y"]

    @property
    def xnorm(self) -> DoubleArrayTy:
        """The normalized x-coordinate of the ray at each surface."""
        return self["xnorm"]

    @property
    def ynorm(self) -> DoubleArrayTy:
        """The normalized y-coordinate of the ray at each surface."""
        return self["ynorm"]

    @property
    def znorm(self) -> DoubleArrayTy:
        """The normalized z-coordinate of the ray at each surface."""
        return self["znorm"]

    @property
    def angle(self) -> DoubleArrayQuantityTy:
        """The angle of the ray with respect to the surface normal at each surface."""
        return self["angle"]

    @property
    def path_length(self) -> DoubleArrayQuantityTy:
        """The path length of the ray from the object to each surface."""
        return self["path_length"]

    @property
    def Ym(self) -> DoubleArrayQuantityTy:
        """The Ym coordinate of the ray at each surface."""
        return self["Ym"]

    @property
    def Um(self) -> DoubleArrayTy:
        """The Um coordinate of the ray at each surface."""
        return self["Um"]

    @property
    def Yc(self) -> DoubleArrayQuantityTy:
        """The Yc coordinate of the ray at each surface."""
        return self["Yc"]

    @property
    def Uc(self) -> DoubleArrayTy:
        """The Uc coordinate of the ray at each surface."""
        return self["Uc"]

    @property
    def num_segments(self) -> int:
        """The number of ray segments (i.e. surfaces intersected) in the ray trace."""
        return self.size

    @property
    def segment_type(self) -> type[T_Segment]:
        """The dataclass type representing each segment."""
        return self._segment_type

    def get_units(self, key: Literal["x", "y", "z", "angle", "path_length", "Ym", "Yc"]) -> PlainUnit | None:
        """Get the units for a given field, if it is a physical quantity.

        Parameters
        ----------
        key : str
            The name of the field to retrieve units for.

        Returns
        -------
        out : :class:`pint.Unit` | None
            The units of the specified field, or ``None`` if the field is not a physical quantity.
        """
        return self._units_map.get(key)

    def tabulate(self, title: str | None = None, show: bool = True, double_fmt: str = ".5g", **kwargs) -> _rich_Table:
        """Create a rich table from the ray data.

        See :func:`.rich_tabulate_array` for details on parameters and return value.
        """
        return rich_tabulate_array(self, title=title, show=show, double_fmt=double_fmt, **kwargs)


@dataclass(frozen=True, eq=False)
class SingleRayTraceExecMetadata(BaseExecMetadata):
    """Execution metadata for a single ray trace analysis execution."""

    field: FieldData | None
    """The field used for the analysis.

    This is ``None`` if an arbitrary field point was selected via hx, hy when running the analysis."""
    wavelength: WavelengthData
    """The wavelength used for the analysis."""
    in_global_coords: bool
    """Whether ray data are expressed in global coordinates."""
    ray_trace_type: Literal["DirectionCosines", "TangentAngle", "YmUmYcUc"]
    """The type of ray trace performed."""
    hx: float | None
    """The horizontal field coordinate used for the analysis, if applicable."""
    hy: float | None
    """The vertical field coordinate used for the analysis, if applicable."""
    px: float | None
    """The horizontal pupil coordinate used for the analysis, if applicable."""
    py: float | None
    """The vertical pupil coordinate used for the analysis, if applicable."""
    lens_units: PlainUnit
    """The lens units of the underlying system that the analysis was executed on."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "in_global_coords": "In Global Coordinates",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "ray_trace_type": quoted,
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "field",
        "in_global_coords",
        "ray_trace_type",
        "hx",
        "hy",
        "px",
        "py",
        "lens_units",
    )

    _exclude_from_auto_str = ("lens_units",)


class SingleRayTraceOutput(AnalysisOutput[SingleRayTraceExecMetadata]):
    """Analysis results class for sequential single ray trace executions."""

    def __init__(self, TheResults, metadata: SingleRayTraceExecMetadata, *args, **kwargs):
        """Initialize the results object."""
        super().__init__(TheResults, AnalysisType.RayTrace, metadata, *args, **kwargs)

        with tighten_log_level("WARNING"):
            text = self.retrieve_results_text()

        surf_colcvt = lambda s: 0 if s.strip() == "OBJ" else int(s)

        lines = text.splitlines()
        ri = next(i for i, line in enumerate(lines) if line.startswith("OBJ"))
        rf = ri + next((i for i, line in enumerate(lines[ri:]) if not line.strip()), len(lines[ri:]))

        real_dtypes: list[tuple[str, type]] = [("surf", int)]
        if self.metadata.ray_trace_type == "DirectionCosines" or self.metadata.ray_trace_type == "TangentAngle":
            real_dtypes.extend([("x", float), ("y", float), ("z", float)])
            if self.metadata.ray_trace_type == "DirectionCosines":
                real_dtypes.extend(
                    [
                        ("l", float),
                        ("m", float),
                        ("n", float),
                        ("xnorm", float),
                        ("ynorm", float),
                        ("znorm", float),
                        ("angle", float),
                        ("path_length", float),
                    ]
                )
            else:  # "TangentAngle"
                real_dtypes.extend([("tan_x", float), ("tan_y", float)])
        else:  # "YmUmYcUc"
            real_dtypes.extend([("Ym", float), ("Um", float), ("Yc", float), ("Uc", float)])

        if any(len(line.split()) > len(real_dtypes) for line in lines[ri:rf]):
            real_dtypes.append(("comment", str))
            for i, line in enumerate(lines[ri:rf]):
                if len(line.split()) < len(real_dtypes):
                    lines[ri + i] += "\t-"

        lens_units = self.metadata.lens_units

        real_data: StructArrayTy = np.genfromtxt(lines[ri:rf], dtype=real_dtypes, converters={0: surf_colcvt})
        if self.metadata.ray_trace_type == "YmUmYcUc":
            units_map = {"Ym": lens_units, "Yc": lens_units}
            self._marginal_chief_data = StructuredSingleRayTraceRayData(
                real_data, SingleRayTraceYmUmYcUcRaySegment, units_map=units_map
            )
        else:
            rdata_units_map = {
                "x": lens_units,
                "y": lens_units,
                "z": lens_units,
            }
            if self.metadata.ray_trace_type == "DirectionCosines":
                rdata_units_map.update(
                    {
                        "angle": Unit("deg"),
                        "path_length": lens_units,
                    }
                )
            self._real_data = StructuredSingleRayTraceRayData(
                real_data,
                (
                    SingleRayTraceCosinesRealRaySegment
                    if self.metadata.ray_trace_type == "DirectionCosines"
                    else SingleRayTraceTangentsRaySegment
                ),
                units_map=rdata_units_map,
            )

            pi = rf + next(i for i, line in enumerate(lines[rf:]) if line.startswith("OBJ"))
            pf = pi + next((i for i, line in enumerate(lines[pi:]) if not line.strip()), len(lines[pi:]))

            parax_dtypes: list[tuple[str, type]] = [("surf", int)]
            if self.metadata.ray_trace_type == "DirectionCosines" or self.metadata.ray_trace_type == "TangentAngle":
                parax_dtypes.extend([("x", float), ("y", float), ("z", float)])
                if self.metadata.ray_trace_type == "DirectionCosines":
                    parax_dtypes.extend([("l", float), ("m", float), ("n", float)])
                else:  # "TangentAngle"
                    parax_dtypes.extend([("tan_x", float), ("tan_y", float)])

            if any(len(line.split()) > len(parax_dtypes) for line in lines[pi:pf]):
                parax_dtypes.append(("comment", str))
                for i, line in enumerate(lines[pi:pf]):
                    if len(line.split()) < len(parax_dtypes):
                        lines[pi + i] += "\t-"

            parax_data: StructArrayTy = np.genfromtxt(lines[pi:pf], dtype=parax_dtypes, converters={0: surf_colcvt})

            pdata_units_map = {
                "x": lens_units,
                "y": lens_units,
                "z": lens_units,
            }
            self._parax_data = StructuredSingleRayTraceRayData(
                parax_data,
                (
                    SingleRayTraceCosinesParaxialRaySegment
                    if self.metadata.ray_trace_type == "DirectionCosines"
                    else SingleRayTraceTangentsRaySegment
                ),
                units_map=pdata_units_map,
            )

    def __setstate__(self, state):
        """Restore the state of the object, ensuring that the ray data arrays are properly reconstructed."""
        super().__setstate__(state)

        lens_units = self.metadata.lens_units
        if self.metadata.ray_trace_type == "YmUmYcUc":
            units_map = {"Ym": lens_units, "Yc": lens_units}
            if not isinstance(self._marginal_chief_data, StructuredSingleRayTraceRayData):
                self._marginal_chief_data = StructuredSingleRayTraceRayData(
                    self._marginal_chief_data,
                    SingleRayTraceYmUmYcUcRaySegment,
                    units_map=units_map,
                )
            if not hasattr(self._marginal_chief_data, "_segment_type"):
                self._marginal_chief_data._segment_type = SingleRayTraceYmUmYcUcRaySegment
            if not hasattr(self._marginal_chief_data, "_units_map"):
                self._marginal_chief_data._units_map = units_map
        else:
            units_map = {
                "x": lens_units,
                "y": lens_units,
                "z": lens_units,
                "angle": Unit("deg"),
                "path_length": lens_units,
            }
            if not isinstance(self._real_data, StructuredSingleRayTraceRayData):
                self._real_data = StructuredSingleRayTraceRayData(
                    self._real_data,
                    (
                        SingleRayTraceCosinesRealRaySegment
                        if self.metadata.ray_trace_type == "DirectionCosines"
                        else SingleRayTraceTangentsRaySegment
                    ),
                    units_map=units_map,
                )
            if not hasattr(self._real_data, "_segment_type"):
                self._real_data._segment_type = (
                    SingleRayTraceCosinesRealRaySegment
                    if self.metadata.ray_trace_type == "DirectionCosines"
                    else SingleRayTraceTangentsRaySegment
                )
            if not hasattr(self._real_data, "_units_map"):
                self._real_data._units_map = units_map

            if not isinstance(self._parax_data, StructuredSingleRayTraceRayData):
                self._parax_data = StructuredSingleRayTraceRayData(
                    self._parax_data,
                    (
                        SingleRayTraceCosinesParaxialRaySegment
                        if self.metadata.ray_trace_type == "DirectionCosines"
                        else SingleRayTraceTangentsRaySegment
                    ),
                    units_map=units_map,
                )
            if not hasattr(self._parax_data, "_segment_type"):
                self._parax_data._segment_type = (
                    SingleRayTraceCosinesParaxialRaySegment
                    if self.metadata.ray_trace_type == "DirectionCosines"
                    else SingleRayTraceTangentsRaySegment
                )
            if not hasattr(self._parax_data, "_units_map"):
                self._parax_data._units_map = units_map

    @property
    def description(self) -> str:
        """Brief description of the single ray trace analysis results."""
        s = "Single Ray Trace: "
        if self.metadata.ray_trace_type == "YmUmYcUc":
            s += " Paraxial marginal and chief rays"
        else:

            def _format_norm_value(value: float | None) -> str:
                if value is None or value == 0:
                    return "0"
                if value == 1:
                    return "1"
                return f"{value:.3f}"

            if self.metadata.field is not None:
                s += f"{self.metadata.field.description}"
            else:
                hx, hy = self.metadata.hx, self.metadata.hy
                s += f"(Hx, Hy) = ({_format_norm_value(hx)}, {_format_norm_value(hy)})"
            px, py = self.metadata.px, self.metadata.py
            s += f" -> (Px, Py) = ({_format_norm_value(px)}, {_format_norm_value(py)})"
        return s

    @property
    def real_ray_data(
        self,
    ) -> StructuredSingleRayTraceRayData[SingleRayTraceCosinesRealRaySegment | SingleRayTraceTangentsRaySegment]:
        """Structured array of real ray data at each surface."""
        if self.metadata.ray_trace_type == "YmUmYcUc":
            raise AttributeError("Real ray data is not available for ray traces of type 'YmUmYcUc'.")
        return self._real_data

    @property
    def paraxial_ray_data(
        self,
    ) -> StructuredSingleRayTraceRayData[SingleRayTraceCosinesParaxialRaySegment | SingleRayTraceTangentsRaySegment]:
        """Structured array of paraxial ray data at each surface."""
        if self.metadata.ray_trace_type == "YmUmYcUc":
            raise AttributeError("Paraxial ray data is not available for ray traces of type 'YmUmYcUc'.")
        return self._parax_data

    @property
    def marginal_chief_data(self) -> StructuredSingleRayTraceRayData[SingleRayTraceYmUmYcUcRaySegment]:
        """Structured array of marginal and chief ray data at each surface."""
        if self.metadata.ray_trace_type != "YmUmYcUc":
            raise AttributeError("Marginal chief ray data is only available for ray traces of type 'YmUmYcUc'.")
        return self._marginal_chief_data

    # fmt: off
    @overload
    def plot(
        self,
        fig: Optional["Figure"] = ...,
        header: str | bool = ...,
        title: str | bool = ...,
        show: bool = ...,
        cmap: Optional[Union[str, "Colormap"]] = ...,
        plot_type: Literal["ray"] = "ray",
        **_,
    ) -> tuple["Figure", "Axes3D"]: ...
    @overload # noqa: E301
    def plot(
        self,
        fig: Optional["Figure"] = ...,
        header: str | bool = ...,
        title: str | bool = ...,
        show: bool = ...,
        cmap: Optional[Union[str, "Colormap"]] = ...,
        plot_type: tuple[str, str] = ...,
        **_,
    ) -> tuple["Figure", "Axes"]: ...
    # fmt: on

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        cmap: Optional[Union[str, "Colormap"]] = None,
        plot_type: Literal["ray"] | tuple[str, str] = "ray",
        **_,
    ):
        """Plot the line segments on a 3D axis, or any combination of ray data fields on a 2D axis.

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

        plot_type : "ray" | tuple[str, str]
            The type of plot to generate. If "ray", a 3D plot of both the real (solid) and paraxial (dashed)
            ray paths is generated. Otherwise, if a tuple of field names, a 2D plot of the specified fields
            against each other is generated (first element of the tuple is x-axis, second element is y-axis).

        Returns
        -------
        fig : :class:`matplotlib.figure.Figure`
            The figure object.

        ax : :class:`matplotlib.Axes3D` | :class:`matplotlib.axes.Axes`
            The corresponding axes object.
        """
        from matplotlib.axes import Axes
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d.art3d import Line3DCollection

        if self.metadata.ray_trace_type == "YmUmYcUc":
            raise NotImplementedError("Plotting of ray traces of type 'YmUmYcUc' is not currently supported.")

        if plot_type == "ray":
            if not self.metadata.in_global_coords:
                raise NotImplementedError("Plotting of ray traces in local coordinates is not currently supported.")

            fig, ax = get_fig_ax3d(fig)

            for data in (self.real_ray_data, self.paraxial_ray_data):
                x = data.x
                y = data.y
                z = data.z

                start_index = 1 if np.isinf(z.m[0]) else 0  # check for infinite conjugates
                x = x.m[start_index:]
                y = y.m[start_index:]
                z = z.m[start_index:]

                points = np.array([z, x, y]).T.reshape(-1, 1, 3)
                segments = np.concatenate([points[:-1], points[1:]], axis=1)

                linestyle = "solid" if data is self.real_ray_data else "dashed"
                lc = Line3DCollection(
                    segments, colors=plt.get_cmap(cmap)(np.linspace(0, 1, len(segments))), linestyles=linestyle
                )
                ax.add_collection(lc)

                zb_l, zb_u = ax.get_xlim()
                xb_l, xb_u = ax.get_ylim()
                yb_l, yb_u = ax.get_zlim()
                ax.set_xlim(min(zb_l, z.min()), max(zb_u, z.max()))
                ax.set_ylim(min(xb_l, x.min()), max(xb_u, x.max()))
                ax.set_zlim(min(yb_l, y.min()), max(yb_u, y.max()))

                ax.set_xlabel(f"Z [{data.get_units('z'):~P}]")
                ax.set_ylabel(f"X [{data.get_units('x'):~P}]")
                ax.set_zlabel(f"Y [{data.get_units('y'):~P}]")
        else:
            x_ax, y_ax = plot_type
            rdata = self.real_ray_data
            names = rdata.dtype.names
            assert names is not None  # for type checker
            if x_ax not in names or y_ax not in names:
                raise ValueError(f"Invalid plot_type {plot_type}. Must be 'ray' or a tuple of names in the ray data.")

            fig, ax = get_fig_ax(fig)
            assert isinstance(ax, Axes)  # for type checker

            x_rdata = rdata[x_ax]  # type: ignore
            y_rdata = rdata[y_ax]  # type: ignore
            ax.plot(value_magnitude(x_rdata), value_magnitude(y_rdata), label="Real")

            parax_names = self.paraxial_ray_data.dtype.names
            assert parax_names is not None  # for type checker
            if x_ax in parax_names and y_ax in parax_names:
                x_pdata = self.paraxial_ray_data[x_ax]  # type: ignore
                y_pdata = self.paraxial_ray_data[y_ax]  # type: ignore
                ax.plot(value_magnitude(x_pdata), value_magnitude(y_pdata), label="Paraxial", linestyle="dashed")

            ax.legend()

            if isinstance(x_rdata, Quantity):
                ax.set_xlabel(f"{x_ax} [{rdata.get_units(x_ax):~P}]")  # pyright: ignore[reportArgumentType]
            else:
                ax.set_xlabel(x_ax)
            if isinstance(y_rdata, Quantity):
                ax.set_ylabel(f"{y_ax} [{rdata.get_units(y_ax):~P}]")  # pyright: ignore[reportArgumentType]
            else:
                ax.set_ylabel(y_ax)

            ax.autoscale(enable=True, tight=True)

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        return fig, ax
