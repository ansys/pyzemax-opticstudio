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

"""Surface output classes."""

from abc import abstractmethod
from dataclasses import dataclass
import math
from typing import TYPE_CHECKING, ClassVar, Literal, Optional, Union, cast, overload

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity, Unit
from ...._typing import TypeVar
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....utilities._type_aliases import DoubleArrayQuantityTy, DoubleArrayTy, RealQuantityTy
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


def _convert_option_name(value: str):
    match value.casefold():
        case "minimum_volume":
            return "Minimum Volume"
        case "minimum_rms":
            return "RMS, no offset"
        case "minimum_rms_with_offset":
            return "RMS, with offset"
        case "none":
            return "None"
        case "radius":
            return "Base Radius"
        case "bfs":
            return "Best Fit Sphere"
        case "base_sag":
            return "Base Sag"
        case "composite_sag":
            return "Composite Sag"


@dataclass(frozen=True, eq=False)
class BaseSurfaceExecMetadata(BaseExecMetadata):
    """The base of surface-related analyses."""

    surf_info: BasicEditorRowInfo
    """Information about the surface at which the surface analysis was evaluated."""
    lens_units: PlainUnit
    """The lens units of the underlying system that the analysis was executed on."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "surf_info": "Surface",
    }

    _exclude_from_auto_str = (*BaseExecMetadata._exclude_from_auto_str, "lens_units")


T_SurfaceExecMetaData = TypeVar("T_SurfaceExecMetaData", bound=BaseSurfaceExecMetadata, default=BaseSurfaceExecMetadata)


class BaseSurfaceOutput(AnalysisOutput[T_SurfaceExecMetaData]):
    """Analysis results class for surface phase analysis executions."""

    __xlabel = "X"
    __ylabel = "Y"

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: T_SurfaceExecMetaData,
        *args,
        **kwargs,
    ):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)

        assert len(self.TheResults.DataGrids) == 1
        Grid = self.TheResults.DataGrids[0]

        self.__dx: RealQuantityTy = Quantity(float(Grid.Dx), self.units_x)
        self.__dy: RealQuantityTy = Quantity(float(Grid.Dy), self.units_y)
        self.__nx: int = int(Grid.Nx)
        self.__ny: int = int(Grid.Ny)
        self.__xmin: RealQuantityTy = Quantity(float(Grid.MinX), self.units_x)
        self.__xmax: RealQuantityTy = cast(RealQuantityTy, self.__xmin + (self.nx - 1) * self.dx)
        self.__ymin: RealQuantityTy = Quantity(float(Grid.MinY), self.units_y)
        self.__ymax: RealQuantityTy = cast(RealQuantityTy, self.__ymin + (self.ny - 1) * self.dy)
        self.__z: DoubleArrayTy = np.array(Grid.Values)

    @property
    def dx(self) -> RealQuantityTy:
        """Surface grid spacing in x-direction."""
        return self.__dx

    @property
    def dy(self) -> RealQuantityTy:
        """Surface grid spacing in y-direction."""
        return self.__dy

    @property
    def extent(self) -> DoubleArrayQuantityTy:
        """Extent of the surface grid as a :class:`pint.PlainQuantity`.

        Effectively equivalent to: ``[xmin, xmax, ymin, ymax]``.
        """
        return Quantity(np.array([self.xmin.m, self.xmax.m, self.ymin.m, self.ymax.m]), self.metadata.lens_units)

    @property
    def grid(self) -> DoubleArrayQuantityTy:
        """An alias to :attr:`.SurfacePhase.mesh`."""
        return self.mesh

    @property
    def mesh(self) -> DoubleArrayQuantityTy:
        """A mesh-grid of the underlying surface grid data coordinates."""
        return Quantity(
            np.mgrid[self.xmin.m : self.xmax.m : self.nx * 1j, self.ymin.m : self.ymax.m : self.ny * 1j],
            self.metadata.lens_units,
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
        """Resolution of the surface grid, equivalent to ``(nx, ny)``."""
        return self.nx, self.ny

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The x values of the grid."""
        return Quantity(np.linspace(self.xmin.m, self.xmax.m, self.nx), self.units_x)

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """The y values of the grid."""
        return Quantity(np.linspace(self.ymin.m, self.ymax.m, self.ny), self.units_y)

    @property
    def z(self) -> DoubleArrayQuantityTy:
        """The surface data as a 2D :class:`numpy.ndarray`."""
        return Quantity(self.__z.copy(), self.units_z)

    @property
    def z_masked(self) -> DoubleArrayQuantityTy:
        """The surface data, with NaNs masked, as a :class:`numpy.ma.MaskedArray`."""
        return Quantity(np.ma.masked_invalid(self.__z.copy()), self.units_z)

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return f"{self.__xlabel} [{self.units_x}]"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return f"{self.__ylabel} [{self.units_y}]"

    @property
    def xmin(self) -> RealQuantityTy:
        """Smallest surface grid coordinate along x-axis."""
        return self.__xmin

    @property
    def xmax(self) -> RealQuantityTy:
        """Largest surface grid coordinate along x-axis."""
        return self.__xmax

    @property
    def ymin(self) -> RealQuantityTy:
        """Smallest surface grid coordinate along y-axis."""
        return self.__ymin

    @property
    def ymax(self) -> RealQuantityTy:
        """Largest surface grid coordinate along y-axis."""
        return self.__ymax

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x axis data."""
        return self.metadata.lens_units

    @property
    def units_y(self) -> PlainUnit:
        """Units of the y axis data."""
        return self.metadata.lens_units

    @property
    @abstractmethod
    def units_z(self) -> PlainUnit:
        """Units of the z axis data."""
        raise NotImplementedError("The property units_z is not implemented because it is a base class.")

    @requires_package("scipy", opt_group="scientific")
    def make_grid_interp(self, **kwargs):
        """Construct an interpolating map grid space for the results.

        Parameters
        ----------
        kwargs : Keyword Arguments
            Optional arguments to forward to :class:`scipy.interpolate.RegularGridInterpolator`.

        Returns
        -------
        interp : :class:`scipy.interpolate.RegularGridInterpolator`
            The grid interpolator object constructed from the wavefront error data.
        """
        from scipy.interpolate import RegularGridInterpolator

        return RegularGridInterpolator([self.x, self.y], self.z_masked.filled(0), **kwargs)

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
        """Plot the surface data map output results on a single figure.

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
        """Plot the PSF results as a 3D surface using PyVista.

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
            ztitle=getattr(self, "zlabel", "Z"),
        )  # pyright: ignore[reportCallIssue]

        if title == True:
            title = self.title
        if title:
            plotter.add_title(title, font_size=10)

        return plotter


@dataclass(frozen=True, eq=False)
class BaseCrossExecMetadata(BaseSurfaceExecMetadata):
    """Base of surface-cross-related analyses."""

    angle: RealQuantityTy
    """The angle at which the surface-cross analysis was performed."""

    _name_formatter = {
        **BaseSurfaceExecMetadata._name_formatter,
        "angle": "Angle",
    }


T_SurfaceCrossExecMetaData = TypeVar(
    "T_SurfaceCrossExecMetaData",
    bound=BaseCrossExecMetadata,
    default=BaseCrossExecMetadata,
)


class BaseCrossOutput(AnalysisOutput[T_SurfaceCrossExecMetaData]):
    """Base class for the surface-cross-related-output."""

    __xlabel = "Position"

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: T_SurfaceCrossExecMetaData,
        y_index: int = 0,
        sag_index: int = 1,
        *args,
        **kwargs,
    ):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)

        assert len(self.TheResults.DataSeries) == 1
        Series = self.TheResults.DataSeries[0]

        self._x_coor: DoubleArrayQuantityTy = Quantity(np.array(Series.XData.Data), metadata.lens_units)

        num_points = self._x_coor.m.size

        assert Series.YData.Rows == num_points

        y = np.zeros(num_points, dtype=np.float64)
        val = np.zeros(num_points, dtype=np.float64)

        ydata = np.array(Series.YData.Data)
        y[:] = ydata[:, y_index]
        val[:] = ydata[:, sag_index]

        self._y_coor: DoubleArrayQuantityTy = Quantity(y, metadata.lens_units)
        self._val: DoubleArrayTy = np.array(val)

    @property
    def labels(self) -> list[str]:
        """A list of labels for each result series."""
        own_label = f" [{self.name}]" if self.name else ""
        return [self.ylabel + own_label]

    @property
    def x_coor(self) -> DoubleArrayQuantityTy:
        """Values for the x coordinate."""
        return self._x_coor.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def y_coor(self) -> DoubleArrayQuantityTy:
        """Values for the y coordinate."""
        return self._y_coor.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """Positions for the cross section."""
        xm, ym = self.x_coor.m, self.y_coor.m
        nx, ny = self.x_coor.m.size, self.y_coor.m.size
        x_start: float = xm[0] - xm[nx // 2]
        y_start: float = ym[0] - ym[ny // 2]

        r = math.sqrt(x_start * x_start + y_start * y_start)
        res = np.linspace(-r, r, num=nx)
        return Quantity(res, self.metadata.lens_units)

    @property
    @abstractmethod
    def y(self) -> DoubleArrayQuantityTy:
        """Analysis results, it can be sag, phase, etc."""
        raise NotImplementedError("The property y is not implemented because it is a base class.")

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return f"{self.__xlabel} [{self.units_x}]"

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x axis data."""
        return self.metadata.lens_units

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
        ax.plot(self.x.m, self.y.m, color=color)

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
        cmap: str | None = None,
        tight_autoscale: bool = True,
        **_,
    ) -> tuple["Figure", "Axes"]:
        """Plot the cross section output results on a single figure.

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

        ax.plot(self.x.m, self.y.m)
        ax.axvline(
            color="w" if has_dark_background() else "k",
            linestyle="--",
        )

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        ax.autoscale(enable=True, axis="both", tight=tight_autoscale)

        return fig, ax


##### Surface Sag #####


@dataclass(frozen=True, eq=False)
class SurfaceSagExecMetadata(BaseSurfaceExecMetadata):
    """The surface sag analysis metadata."""

    remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"]
    """The sag component removed from the surface."""
    criterion: Literal["min_volume", "min_rms", "min_rms_with_offset"]
    """The criterion used for the BFS removal (if applied)."""
    consider_off_axis_aperture: bool
    """Whether off-axis aperture was considered."""
    reversed: bool
    """Whether the surface sag BFS minimum volume removal was reversed (if applicable)."""

    _name_formatter = {
        **BaseSurfaceExecMetadata._name_formatter,
        "remove_option": "Remove",
        "criterion": "Criterion",
        "consider_off_axis_aperture": "Off Axis Coordinate",
        "reversed": "Reversed Direction",
    }

    _value_formatter = {
        **BaseSurfaceExecMetadata._value_formatter,
        "data": lambda v: v.capitalize(),
    }

    _title_base_levels: ClassVar[int] = 1
    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "surf_info",
        "remove_option",
        "criterion",
        "reversed",
    )


class SurfaceSagOutput(BaseSurfaceOutput[SurfaceSagExecMetadata]):
    """Surface sag analysis output class."""

    __zlabel = "Surface Sag"

    def __init__(self, TheResults, metadata: SurfaceSagExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type=AnalysisType.SurfaceSag, metadata=metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """A brief description of what this surface sag output represents."""
        surf = f"Surface sag at Surface: {self.metadata.surf_info.label}"
        removed_option = f"Remove: {_convert_option_name(self.metadata.remove_option)}"
        criterion = f"Criterion: {_convert_option_name(self.metadata.criterion)}"
        reverse = f"Reversed: {self.metadata.reversed}"

        if self.metadata.remove_option == "bfs":
            if self.metadata.criterion == "min_volume":
                res = f"{surf}\n{removed_option}\n{criterion}\n{reverse}"
            else:
                res = f"{surf}\n{removed_option}\n{criterion}"
        else:
            res = f"{surf}\n{removed_option}"

        return res

    @property
    def zlabel(self) -> str:
        """Label for the z-axis."""
        return f"{self.__zlabel} [{self.units_z}]"

    @property
    def units_z(self) -> PlainUnit:
        """Units of the surface sag data."""
        return self.metadata.lens_units


@dataclass(frozen=True, eq=False)
class NscSurfaceSagExecMetadata(BaseSurfaceExecMetadata):
    """The surface sag analysis metadata."""

    face: str
    """The face of the object on which the analysis was performed."""
    remove_option: Literal["base", "bfs", "average", "min"] | None
    """The sag component removed from the surface."""
    criterion: Literal["min_volume", "min_rms", "min_rms_with_offset"]
    """The criterion used for the BFS removal (if applied)."""
    reversed: bool
    """Whether the surface sag BFS minimum volume removal was reversed (if applicable)."""

    _name_formatter = {
        **BaseSurfaceExecMetadata._name_formatter,
        "remove_option": "Remove",
        "reversed": "Reversed Direction",
    }

    _title_base_levels: ClassVar[int] = 1
    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "surf_info",
        "face",
        "remove_option",
        "criterion",
        "reversed",
    )


class NscSurfaceSagOutput(BaseSurfaceOutput[NscSurfaceSagExecMetadata]):
    """Surface sag analysis output class."""

    __zlabel = "Surface Sag"

    def __init__(self, TheResults, metadata: NscSurfaceSagExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type=AnalysisType.NSCSurfaceSag, metadata=metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """A brief description of what this surface sag output represents."""
        return f"Surface sag at Object: {self.metadata.surf_info.label}, Face: {self.metadata.face}"

    @property
    def zlabel(self) -> str:
        """Label for the z-axis."""
        return f"{self.__zlabel} [{self.units_z}]"

    @property
    def units_z(self) -> PlainUnit:
        """Units of the surface sag data."""
        return self.metadata.lens_units


##### Surface Sag Cross #####


@dataclass(frozen=True, eq=False)
class SurfaceSagCrossExecMetadata(BaseCrossExecMetadata):
    """The surface sag cross analysis metadata."""

    remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"]
    """The sag component removed from the surface."""
    criterion: Literal["min_volume", "min_rms", "min_rms_with_offset"]
    """The criterion used for the BFS removal (if applied)."""
    consider_off_axis_aperture: bool
    """Whether off-axis aperture was considered."""
    reversed: bool
    """Whether the surface sag BFS minimum volume removal was reversed (if applicable)."""

    _name_formatter = {
        **BaseCrossExecMetadata._name_formatter,
        "remove_option": "Remove",
        "criterion": "Criterion",
        "consider_off_axis_aperture": "Off Axis Coordinate",
        "reversed": "Reversed Direction",
    }

    _value_formatter = {
        **BaseCrossExecMetadata._value_formatter,
        "data": lambda v: v.capitalize(),
    }

    _title_base_levels: ClassVar[int] = 1
    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "surf_info",
        "lens_units",
        "remove_option",
        "criterion",
        "reversed",
    )


class SurfaceSagCrossOutput(BaseCrossOutput[SurfaceSagCrossExecMetadata]):
    """Surface sag cross analysis output class."""

    __ylabel = "Surface Sag"

    def __init__(self, TheResults, metadata: SurfaceSagCrossExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.SurfaceSagCross,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """The surface sag cross section as a :class:`numpy.ndarray`."""
        return Quantity(self._val, self.units_y)

    @property
    def description(self) -> str:
        """A brief description of what this surface sag output represents."""
        surf = f"Surface sag at Surface: {self.metadata.surf_info.label}"
        removed_option = f"Remove: {_convert_option_name(self.metadata.remove_option)}"
        criterion = f"Criterion: {_convert_option_name(self.metadata.criterion)}"
        reverse = f"Reversed: {self.metadata.reversed}"

        if self.metadata.remove_option == "bfs":
            if self.metadata.criterion == "minimum_volume":
                res = f"{surf}\n{removed_option}\n{criterion}\n{reverse}"
            else:
                res = f"{surf}\n{removed_option}\n{criterion}"
        else:
            res = f"{surf}\n{removed_option}"

        return res

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return f"{self.__ylabel} [{self.units_y}]"

    @property
    def units_y(self) -> PlainUnit:
        """Units of the surface sag data."""
        return self.metadata.lens_units


@dataclass(frozen=True, eq=False)
class NscSurfaceSagCrossExecMetadata(BaseCrossExecMetadata):
    """The surface sag analysis metadata."""

    face: str
    """The face of the object on which the analysis was performed."""
    axis: Literal["x", "y"]
    """The axis along which the surface sag cross section was taken."""
    remove_option: Literal["base", "bfs", "average", "min"] | None
    """The sag component removed from the surface."""
    criterion: Literal["min_volume", "min_rms", "min_rms_with_offset"]
    """The criterion used for the BFS removal (if applied)."""
    reversed: bool
    """Whether the surface sag BFS minimum volume removal was reversed (if applicable)."""

    _name_formatter = {
        **BaseCrossExecMetadata._name_formatter,
        "remove_option": "Remove",
        "reversed": "Reversed Direction",
    }

    _title_base_levels: ClassVar[int] = 1
    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "surf_info",
        "face",
        "remove_option",
        "criterion",
        "reversed",
    )


class NscSurfaceSagCrossOutput(BaseCrossOutput[NscSurfaceSagCrossExecMetadata]):
    """Surface sag analysis output class."""

    __ylabel = "Surface Sag"

    def __init__(self, TheResults, metadata: NscSurfaceSagCrossExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.NSCSurfaceSag,
            metadata=metadata,
            y_index=1,
            sag_index=0,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this surface sag output represents."""
        return f"Surface sag at Object: {self.metadata.surf_info.label}, Face: {self.metadata.face}"

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """The surface sag cross section as a :class:`numpy.ndarray`."""
        return Quantity(self._val, self.units_y)

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return f"{self.__ylabel} [{self.units_y}]"

    @property
    def units_y(self) -> PlainUnit:
        """Units of the surface sag data."""
        return self.metadata.lens_units


##### Surface Slope #####


@dataclass(frozen=True, eq=False)
class SurfaceSlopeExecMetadata(BaseSurfaceExecMetadata):
    """The surface slope analysis metadata."""

    remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"]
    """The sag component removed from the surface."""
    criterion: Literal["min_volume", "min_rms", "min_rms_with_offset"]
    """The criterion used for the BFS removal (if applied)."""
    data: Literal["tangential", "sagittal", "x", "y", "modulus"]
    consider_off_axis_aperture: bool
    """Whether off-axis aperture was considered."""
    reversed: bool
    """Whether the surface slope BFS minimum volume removal was reversed (if applicable)."""

    _name_formatter = {
        **BaseSurfaceExecMetadata._name_formatter,
        "data": "Data",
        "remove_option": "Remove",
        "criterion": "Criterion",
        "consider_off_axis_aperture": "Off Axis Coordinate",
        "reversed": "Reversed Direction",
    }

    _value_formatter = {
        **BaseSurfaceExecMetadata._value_formatter,
        "data": lambda v: v.capitalize(),
    }

    _title_base_levels: ClassVar[int] = 1
    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "surf_info",
        "lens_units",
        "remove_option",
        "criterion",
        "reversed",
    )


class SurfaceSlopeOutput(BaseSurfaceOutput[SurfaceSlopeExecMetadata]):
    """Surface slope analysis output class."""

    __zlabel = "Surface Slope"

    def __init__(self, TheResults, metadata: SurfaceSlopeExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type=AnalysisType.SurfaceSlope, metadata=metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """A brief description of what this surface slope output represents."""
        surf = f"Surface slope at Surface: {self.metadata.surf_info.label}"
        removed_option = f"Remove: {_convert_option_name(self.metadata.remove_option)}"
        criterion = f"Criterion: {_convert_option_name(self.metadata.criterion)}"
        reverse = f"Reversed: {self.metadata.reversed}"

        if self.metadata.remove_option == "bfs":
            if self.metadata.criterion == "minimum_volume":
                res = f"{surf}\n{removed_option}\n{criterion}\n{reverse}"
            else:
                res = f"{surf}\n{removed_option}\n{criterion}"
        else:
            res = f"{surf}\n{removed_option}"

        return res

    @property
    def zlabel(self) -> str:
        """Label for the z-axis."""
        return f"{self.__zlabel} [{self.units_z}]"

    @property
    def units_z(self) -> PlainUnit:
        """Units of the surface slope data (dimensionless)."""
        return Unit("")


##### Surface Slope Cross #####


@dataclass(frozen=True, eq=False)
class SurfaceSlopeCrossExecMetadata(BaseCrossExecMetadata):
    """The surface slope cross analysis metadata."""

    remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"]
    """The sag component removed from the surface."""
    criterion: Literal["min_volume", "min_rms", "min_rms_with_offset"]
    """The criterion used for the BFS removal (if applied)."""
    data: Literal["tangential", "sagittal", "x", "y", "modulus"]
    """The type of surface slope data."""
    consider_off_axis_aperture: bool
    """Whether off-axis aperture was considered."""
    reversed: bool
    """Whether the surface sag BFS minimum volume removal was reversed (if applicable)."""

    _name_formatter = {
        **BaseCrossExecMetadata._name_formatter,
        "data": "Data",
        "remove_option": "Remove",
        "criterion": "Criterion",
        "consider_off_axis_aperture": "Off Axis Coordinate",
        "reversed": "Reversed Direction",
    }

    _value_formatter = {
        **BaseCrossExecMetadata._value_formatter,
        "data": lambda v: v.capitalize(),
    }

    _title_base_levels: ClassVar[int] = 1
    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "surf_info",
        "lens_units",
        "remove_option",
        "criterion",
        "reversed",
    )


class SurfaceSlopeCrossOutput(BaseCrossOutput[SurfaceSlopeCrossExecMetadata]):
    """Surface slope cross analysis output class."""

    __ylabel = "Surface Slope"

    def __init__(self, TheResults, metadata: SurfaceSlopeCrossExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.SurfaceSlopeCross,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """The surface slope cross section as a :class:`numpy.ndarray`."""
        return Quantity(self._val, self.units_y)

    @property
    def description(self) -> str:
        """A brief description of what this surface slope output represents."""
        surf = f"Surface slope at Surface: {self.metadata.surf_info.label}"
        removed_option = f"Remove: {_convert_option_name(self.metadata.remove_option)}"
        criterion = f"Criterion: {_convert_option_name(self.metadata.criterion)}"
        reverse = f"Reversed: {self.metadata.reversed}"

        if self.metadata.remove_option == "bfs":
            if self.metadata.criterion == "minimum_volume":
                res = f"{surf}\n{removed_option}\n{criterion}\n{reverse}"
            else:
                res = f"{surf}\n{removed_option}\n{criterion}"
        else:
            res = f"{surf}\n{removed_option}"

        return res

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return f"{self.__ylabel} [{self.units_y}]"

    @property
    def units_y(self) -> PlainUnit:
        """Units of the surface slope data (dimensionless)."""
        return Unit("")


##### Surface Curvature #####


@dataclass(frozen=True, eq=False)
class SurfaceCurvatureExecMetadata(BaseSurfaceExecMetadata):
    """The surface curvature analysis metadata."""

    remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"]
    """The sag component removed from the surface."""
    criterion: Literal["min_volume", "min_rms", "min_rms_with_offset"]
    """The criterion used for the BFS removal (if applicable)."""
    data: Literal["tangential", "sagittal", "x", "y", "modulus"]
    """The type of surface curvature data."""
    consider_off_axis_aperture: bool
    """Whether off-axis aperture was considered."""
    reversed: bool
    """Whether the surface sag BFS minimum volume removal was reversed (if applicable)."""

    _name_formatter = {
        **BaseSurfaceExecMetadata._name_formatter,
        "data": "Data",
        "remove_option": "Remove",
        "criterion": "Criterion",
        "consider_off_axis_aperture": "Off Axis Coordinate",
        "reversed": "Reversed Direction",
    }

    _value_formatter = {
        **BaseSurfaceExecMetadata._value_formatter,
        "data": lambda v: v.capitalize(),
    }

    _title_base_levels: ClassVar[int] = 1
    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "surf_info",
        "lens_units",
        "remove_option",
        "criterion",
        "reversed",
    )


class SurfaceCurvatureOutput(BaseSurfaceOutput[SurfaceCurvatureExecMetadata]):
    """Surface curvature analysis output class."""

    __zlabel = "Surface Curvature"

    def __init__(self, TheResults, metadata: SurfaceCurvatureExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.SurfaceCurvature,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this surface curvature output represents."""
        surf = f"Surface curvature at Surface: {self.metadata.surf_info.label}"
        removed_option = f"Remove: {_convert_option_name(self.metadata.remove_option)}"
        criterion = f"Criterion: {_convert_option_name(self.metadata.criterion)}"
        reverse = f"Reversed: {self.metadata.reversed}"

        if self.metadata.remove_option == "bfs":
            if self.metadata.criterion == "minimum_volume":
                res = f"{surf}\n{removed_option}\n{criterion}\n{reverse}"
            else:
                res = f"{surf}\n{removed_option}\n{criterion}"
        else:
            res = f"{surf}\n{removed_option}"

        return res

    @property
    def zlabel(self) -> str:
        """Label for the z-axis."""
        return f"{self.__zlabel} [{self.units_z}]"

    @property
    def units_z(self) -> PlainUnit:
        """Units of the surface curvature data."""
        return self.metadata.lens_units**-1


##### Surface Curvature Cross #####


@dataclass(frozen=True, eq=False)
class SurfaceCurvatureCrossExecMetadata(BaseCrossExecMetadata):
    """The surface curvature cross analysis metadata."""

    remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"]
    """The sag component removed from the surface."""
    criterion: Literal["min_volume", "min_rms", "min_rms_with_offset"]
    """The criterion used for the BFS removal (if applicable)."""
    data: Literal["tangential", "sagittal", "x", "y", "modulus"]
    """The type of surface curvature data."""
    consider_off_axis_aperture: bool
    """Whether off-axis aperture was considered."""
    reversed: bool
    """Whether the surface sag BFS minimum volume removal was reversed (if applicable)."""

    _name_formatter = {
        **BaseCrossExecMetadata._name_formatter,
        "data": "Data",
        "remove_option": "Remove",
        "criterion": "Criterion",
        "consider_off_axis_aperture": "Off Axis Coordinate",
        "reversed": "Reversed Direction",
    }

    _value_formatter = {
        **BaseCrossExecMetadata._value_formatter,
        "data": lambda v: v.capitalize(),
    }

    _title_base_levels: ClassVar[int] = 1
    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "surf_info",
        "lens_units",
        "remove_option",
        "criterion",
        "reversed",
    )


class SurfaceCurvatureCrossOutput(BaseCrossOutput[SurfaceCurvatureCrossExecMetadata]):
    """Surface curvature cross analysis output class."""

    __ylabel = "Surface Curvature"

    def __init__(self, TheResults, metadata: SurfaceCurvatureCrossExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.SurfaceCurvatureCross,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """The surface curvature cross section as a :class:`numpy.ndarray`."""
        return Quantity(self._val, self.units_y)

    @property
    def description(self) -> str:
        """A brief description of what this surface curvature output represents."""
        surf = f"Surface curvature at Surface: {self.metadata.surf_info.label}"
        removed_option = f"Remove: {_convert_option_name(self.metadata.remove_option)}"
        criterion = f"Criterion: {_convert_option_name(self.metadata.criterion)}"
        reverse = f"Reversed: {self.metadata.reversed}"

        if self.metadata.remove_option == "bfs":
            if self.metadata.criterion == "minimum_volume":
                res = f"{surf}\n{removed_option}\n{criterion}\n{reverse}"
            else:
                res = f"{surf}\n{removed_option}\n{criterion}"
        else:
            res = f"{surf}\n{removed_option}"

        return res

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return f"{self.__ylabel} [{self.units_y}]"

    @property
    def units_y(self) -> PlainUnit:
        """Units of the surface curvature data."""
        return self.metadata.lens_units**-1


##### Surface Phase #####


@dataclass(frozen=True, eq=False)
class SurfacePhaseExecMetadata(BaseSurfaceExecMetadata):
    """The Surface Phase analysis metadata."""

    remove_piston: bool
    """Whether the piston component is removed from the surface phase."""
    remove_tilt_x: bool
    """Whether the tilt in the x-direction is removed from the surface phase."""
    remove_tilt_y: bool
    """Whether the tilt in the y-direction is removed from the surface phase."""
    remove_power: bool
    """Whether the power component is removed from the surface phase."""

    _name_formatter = {
        **BaseSurfaceExecMetadata._name_formatter,
        "remove_piston": "Remove Piston",
        "remove_tilt_x": "Remove Tilt X",
        "remove_tilt_y": "Remove Tilt Y",
        "remove_power": "Remove Power",
    }

    _title_base_levels: ClassVar[int] = 1
    _exclude_from_title: ClassVar[tuple[str, ...]] = ("surf_info", "lens_units")


class SurfacePhaseOutput(BaseSurfaceOutput[SurfacePhaseExecMetadata]):
    """Surface phase analysis output class."""

    __zlabel = "Surface Phase"

    def __init__(self, TheResults, metadata: SurfacePhaseExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type=AnalysisType.SurfacePhase, metadata=metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """A brief description of what this surface phase output represents."""
        return f"Surface phase function at Surface: {self.metadata.surf_info.label}"

    @property
    def zlabel(self) -> str:
        """Label for the z-axis."""
        return f"{self.__zlabel} [{self.units_z}]"

    @property
    def units_z(self) -> PlainUnit:
        """Units of the computed phase error data (dimensionless)."""
        return Unit("")  # dimensionless


##### Surface Phase Cross #####


@dataclass(frozen=True, eq=False)
class SurfacePhaseCrossExecMetadata(BaseCrossExecMetadata):
    """Surface Phase analysis execution metadata."""

    remove_piston: bool
    """Whether the piston component is removed from the surface phase."""
    remove_tilt_x: bool
    """Whether the tilt in the x-direction is removed from the surface phase."""
    remove_tilt_y: bool
    """Whether the tilt in the y-direction is removed from the surface phase."""
    remove_power: bool
    """Whether the power component is removed from the surface phase."""

    _name_formatter = {
        **BaseCrossExecMetadata._name_formatter,
        "remove_piston": "Remove Piston",
        "remove_tilt_x": "Remove Tilt X",
        "remove_tilt_y": "Remove Tilt Y",
        "remove_power": "Remove Power",
    }
    _title_base_levels: ClassVar[int] = 1
    _exclude_from_title: ClassVar[tuple[str, ...]] = ("surf_info", "lens_units")


class SurfacePhaseCrossOutput(BaseCrossOutput[SurfacePhaseCrossExecMetadata]):
    """Surface phase cross analysis output class."""

    __ylabel = "Surface Phase"

    def __init__(self, TheResults, metadata: SurfacePhaseCrossExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.SurfacePhaseCross,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """The surface phase cross section as a :class:`numpy.ndarray`."""
        return Quantity(self._val, self.units_y)

    @property
    def description(self) -> str:
        """A brief description of what this surface phase cross output represents."""
        return f"Surface phase cross at Surface: {self.metadata.surf_info.label}"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return f"{self.__ylabel} [{self.units_y}]"

    @property
    def units_y(self) -> PlainUnit:
        """Units of the computed phase error data (dimensionless)."""
        return Unit("")  # dimensionless


##### Surface Phase Slope #####


@dataclass(frozen=True, eq=False)
class SurfacePhaseSlopeExecMetadata(BaseSurfaceExecMetadata):
    """Surface phase slope analysis execution metadata."""

    _title_base_levels: ClassVar[int] = 1

    remove_piston: bool
    """Whether the piston component is removed from the surface phase."""
    remove_tilt_x: bool
    """Whether the tilt in the x-direction is removed from the surface phase."""
    remove_tilt_y: bool
    """Whether the tilt in the y-direction is removed from the surface phase."""
    remove_power: bool
    """Whether the power component is removed from the surface phase."""

    data: str
    """The type of data represented in the surface phase slope analysis."""

    _name_formatter = {
        **BaseSurfaceExecMetadata._name_formatter,
        "remove_piston": "Remove Piston",
        "remove_tilt_x": "Remove Tilt X",
        "remove_tilt_y": "Remove Tilt Y",
        "remove_power": "Remove Power",
        "data": "Data",
    }

    _value_formatter = {
        **BaseSurfaceExecMetadata._value_formatter,
        "data": lambda v: v.capitalize(),
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("surf_info", "lens_units")


class SurfacePhaseSlopeOutput(BaseSurfaceOutput[SurfacePhaseSlopeExecMetadata]):
    """Surface phase slope analysis output class."""

    __zlabel = "Surface Phase Slope"

    def __init__(self, TheResults, metadata: SurfacePhaseSlopeExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.SurfacePhaseSlope,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this surface phase slope output represents."""
        return f"Surface phase slope function at Surface: {self.metadata.surf_info.label}"

    @property
    def zlabel(self) -> str:
        """Label for the z-axis."""
        return f"{self.__zlabel} [{self.units_z}]"

    @property
    def units_z(self) -> PlainUnit:
        """Units of the computed phase slope data."""
        return self.metadata.lens_units**-1


##### Surface Phase Slope Cross #####


@dataclass(frozen=True, eq=False)
class SurfacePhaseSlopeCrossExecMetadata(BaseCrossExecMetadata):
    """Surface phase slope cross analysis metadata."""

    _title_base_levels: ClassVar[int] = 1

    remove_piston: bool
    """Whether the piston component is removed from the surface phase slope cross."""
    remove_tilt_x: bool
    """Whether the tilt in the x-direction is removed from the surface phase slope cross."""
    remove_tilt_y: bool
    """Whether the tilt in the y-direction is removed from the surface phase slope cross."""
    remove_power: bool
    """Whether the power component is removed from the surface phase slope cross."""

    data: str
    """The type of data represented in the surface phase slope cross analysis."""

    _name_formatter = {
        **BaseCrossExecMetadata._name_formatter,
        "remove_piston": "Remove Piston",
        "remove_tilt_x": "Remove Tilt X",
        "remove_tilt_y": "Remove Tilt Y",
        "remove_power": "Remove Power",
        "data": "Data",
    }

    _value_formatter = {
        **BaseCrossExecMetadata._value_formatter,
        "data": lambda v: v.capitalize(),
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("surf_info", "lens_units")


class SurfacePhaseSlopeCrossOutput(BaseCrossOutput[SurfacePhaseSlopeCrossExecMetadata]):
    """Surface phase slope cross analysis output."""

    __ylabel = "Surface Phase Slope"

    def __init__(self, TheResults, metadata: SurfacePhaseSlopeCrossExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.SurfacePhaseSlopeCross,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """The surface phase slope cross section as a :class:`numpy.ndarray`."""
        return Quantity(self._val, self.units_y)

    @property
    def description(self) -> str:
        """A brief description of what this surface phase cross output represents."""
        return f"Surface phase cross at Surface: {self.metadata.surf_info.label}"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return f"{self.__ylabel} [{self.units_y}]"

    @property
    def units_y(self) -> PlainUnit:
        """Units of the computed phase slope data."""
        return self.metadata.lens_units**-1
