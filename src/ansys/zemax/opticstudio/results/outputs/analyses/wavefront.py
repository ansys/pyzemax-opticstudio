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

"""Wavefront output classes."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Literal, Optional, Union, overload

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Unit
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....sysdata.field import FieldData
from ....sysdata.wavelength import WavelengthData
from ....utilities._type_aliases import DoubleArrayTy
from ....utilities.plotting import (
    auto_plot_output_2D_data,
    auto_plot_pv_mesh_data,
    auto_process_figure,
    auto_process_plotter,
    get_fig_ax,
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
class WavefrontMapExecMetadata(BaseExecMetadata):
    """Wavefront map analysis execution metadata."""

    surf_info: BasicEditorRowInfo
    """Information about the surface at which the wavefront was evaluated."""
    field: dict[str, FieldData]
    """The field used in the analysis."""
    wave: dict[str, WavelengthData]
    """The wavelength used in the analysis."""
    polarization: Literal["ex", "ey", "ez"]
    """The polarization type used in the analysis."""
    ref_wave: dict[str, WavelengthData]
    """The reference wavelength used in the analysis."""
    used_exit_pupil: bool
    """Whether the exit pupil was used in the analysis."""
    removed_tilt: bool
    """Whether tilt was removed from the wavefront."""
    subaper_xyr: DoubleArrayTy
    """The sub-aperture parameters (Sx, Sy, Sr) used in the analysis."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "surf_info": "Surface",
        "wave": "Wavelength",
        "ref_wave": "Reference Wavelength",
        "used_exit_pupil": "Exit Pupil Shape",
        "subaper_xyr": "Sub-aperture",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "polarization": lambda v: str(v).capitalize(),
        "subaper_xyr": lambda v: f"(Sx, Sy) = ({v[0]:.3f}, {v[1]:.3f}), Sr = {v[2]:.3f}",
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "surf_info",
        "used_exit_pupil",
        "removed_tilt",
        "subaper_xyr",
    )


class WavefrontMapOutput(AnalysisOutput[WavefrontMapExecMetadata]):
    """Analysis results class for wavefront map analysis executions."""

    __xlabel = "X-Pupil"
    __ylabel = "Y-Pupil"
    __zlabel = "Wavefront Error [waves]"

    def __init__(self, TheResults, metadata: WavefrontMapExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, AnalysisType.WavefrontMap, metadata, *args, **kwargs)

        assert len(self.TheResults.DataGrids) == 1
        Grid = self.TheResults.DataGrids[0]

        self.__dx = float(Grid.Dx)
        self.__dy = float(Grid.Dy)
        self.__nx = int(Grid.Nx)
        self.__ny = int(Grid.Ny)
        self.__xmin = float(Grid.MinX)
        self.__xmax = self.__xmin + (self.nx - 1) * self.dx
        self.__ymin = float(Grid.MinY)
        self.__ymax = self.__ymin + (self.ny - 1) * self.dy
        self.__z: DoubleArrayTy = np.array(Grid.Values)

    @property
    def description(self) -> str:
        """A brief description of what this wavefront map output represents."""
        rt = ""
        if self.metadata.removed_tilt:
            rt = ", with tilt removed, "
        ptv = self.compute_peak_to_valley()
        return f"Wavefront error function{rt} at Surface: {self.metadata.surf_info.label}\nPTV: {ptv:.3f} waves"

    @property
    def dx(self) -> float:
        """Pupil grid spacing in x-direction."""
        return self.__dx

    @property
    def dy(self) -> float:
        """Pupil grid spacing in y-direction."""
        return self.__dy

    @property
    def extent(self) -> DoubleArrayTy:
        """Extent of the pupil grid as a :class:`numpy.ndarray`.

        Effectively equivalent to: ``[xmin, xmax, ymin, ymax]``.
        """
        return np.array([self.xmin, self.xmax, self.ymin, self.ymax])

    @property
    def grid(self) -> DoubleArrayTy:
        """An alias to :attr:`.WavefrontMapOutput.mesh`."""
        return self.mesh

    @property
    def mesh(self) -> DoubleArrayTy:
        """A mesh-grid of the underlying pupil grid data coordinates."""
        return np.mgrid[self.xmin : self.xmax : self.nx * 1j, self.ymin : self.ymax : self.ny * 1j]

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
        """Resolution of the pupil grid, equivalent to ``(nx, ny)``."""
        return self.nx, self.ny

    @property
    def x(self) -> DoubleArrayTy:
        """The x-pupil values of the grid."""
        return np.linspace(self.xmin, self.xmax, self.nx)

    @property
    def y(self) -> DoubleArrayTy:
        """The y-pupil values of the grid."""
        return np.linspace(self.ymin, self.ymax, self.ny)

    @property
    def z(self) -> DoubleArrayTy:
        """The wavefront error data as a 2D :class:`numpy.ndarray`."""
        return self.__z

    @property
    def z_masked(self) -> np.ma.MaskedArray:
        """The wavefront error data, with NaNs masked, as a :class:`numpy.ma.MaskedArray`."""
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
        return self.__zlabel

    @property
    def xmin(self) -> float:
        """Smallest pupil grid coordinate along x-axis."""
        return self.__xmin

    @property
    def xmax(self) -> float:
        """Largest pupil grid coordinate along x-axis."""
        return self.__xmax

    @property
    def ymin(self) -> float:
        """Smallest pupil grid coordinate along y-axis."""
        return self.__ymin

    @property
    def ymax(self) -> float:
        """Largest pupil grid coordinate along y-axis."""
        return self.__ymax

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x axis data (dimensionless)."""
        return Unit("")  # dimensionless

    @property
    def units_y(self) -> PlainUnit:
        """Units of the y axis data (dimensionless)."""
        return Unit("")  # dimensionless

    @property
    def units_z(self) -> PlainUnit:
        """Units of the computed wavefront error data (dimensionless)."""
        return Unit("")  # dimensionless

    def compute_peak_to_valley(self) -> float:
        """Compute the peak-to-valley (PTV) wavefront error.

        Returns
        -------
        float
            The peak-to-valley wavefront error.
        """
        z_ma = self.z_masked
        return float(z_ma.max() - z_ma.min())

    @requires_package("scipy", opt_group="scientific")
    def make_grid_interp(self, **kwargs):
        """Construct an interpolator on the wavefront map grid space.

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
        """Plot the wavefront map output results on a single figure.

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
    ):
        """Plot the wavefront map results as a 3D surface using PyVista.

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
