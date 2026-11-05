# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Owned results from normal and high-sampling physical optics propagation."""

from dataclasses import dataclass
from io import StringIO
import logging
from pathlib import Path
import re
from typing import TYPE_CHECKING, ClassVar, Literal, cast

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity, Unit
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....sysdata.field import FieldData
from ....sysdata.wavelength import WavelengthData
from ....utilities._type_aliases import DoubleArrayQuantityTy, RealQuantityTy
from ....utilities.data import BaseFrozenData
from ....utilities.plotting import (
    auto_plot_output_2D_data,
    auto_plot_pv_mesh_data,
    auto_process_figure,
    auto_process_plotter,
    get_fig_ax,
    get_fig_ax3d,
)
from ....utilities.strings import indent
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure
    from pyvista import Plotter
    from pyvista.jupyter import JupyterBackendOptions

logger = logging.getLogger(__name__)

_NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?"


@dataclass(frozen=True, eq=False)
class PhysicalOpticsPropagationExecMetadata(BaseExecMetadata):
    """Settings and system context for a POP execution."""

    data_type: str
    start_surf: BasicEditorRowInfo | str
    end_surf: BasicEditorRowInfo
    field: dict[str, FieldData]
    wave: dict[str, WavelengthData]
    x_sampling: int
    y_sampling: int
    surface_to_beam: RealQuantityTy
    projection: str
    beam_type: str
    beam_parameters: dict[str, float]
    fiber_type: str | None
    fiber_parameters: dict[str, float] | None
    x_width: RealQuantityTy
    y_width: RealQuantityTy
    used_pol: bool
    separate_xy: bool
    lens_units: PlainUnit
    power_units: PlainUnit
    irradiance_units: PlainUnit

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "start_surf": "Start Surface",
        "end_surf": "End Surface",
        "wave": "Wavelength",
        "used_pol": "Polarization",
        "separate_xy": "Separate X/Y",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "beam_type": lambda v: f"{v.replace('_', ' ').title()}",
        "fiber_type": lambda v: f"{v.replace('_', ' ').title()}" if v is not None else "None",
        "data_type": lambda v: f"{v.replace('_', ' ').title()}",
        "projection": lambda v: f"{v.replace('_', ' ').title()}",
    }

    _exclude_from_auto_str = ("lens_units", "power_units", "irradiance_units")

    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "data_type",
        "start_surf",
        "end_surf",
        "x_sampling",
        "y_sampling",
        "surface_to_beam",
        "projection",
        "beam_parameters",
        "fiber_type",
        "fiber_parameters",
        "x_width",
        "y_width",
        "used_pol",
        "separate_xy",
    )


@dataclass(frozen=True, eq=False)
class PopFiberCouplingData(BaseFrozenData):
    """System transmission, receiver overlap, and their combined coupling efficiency."""

    system: float
    """System transmission efficiency."""
    receiver: float
    """Receiver overlap efficiency."""
    coupling: float
    """Combined coupling efficiency."""


@dataclass(frozen=True, eq=False)
class PopPilotBeamData(BaseFrozenData):
    """Pilot beam size, waist radius, waist-relative position, and Rayleigh range."""

    size: RealQuantityTy
    """Radius of the pilot beam at the given position."""
    waist: RealQuantityTy
    """Radius of the pilot beam waist."""
    position: RealQuantityTy
    """Position of the pilot beam along the propagation axis."""
    rayleigh_range: RealQuantityTy
    """Rayleigh range of the pilot beam."""

    @property
    def description(self) -> str:
        """A brief description of the pilot beam data."""
        size = self.format_value("size", spec=".3f~#P")
        waist = self.format_value("waist", spec=".3f~#P")
        position = self.format_value("position", spec=".3f~#P")
        rayleigh_range = self.format_value("rayleigh_range", spec=".3f~#P")
        return f"w = {size}, w0 = {waist}, z = {position}, zR = {rayleigh_range}"


def _required_match(pattern: str, text: str, description: str) -> re.Match[str]:
    match = re.search(pattern, text)
    if match is None:
        raise ValueError(f"POP text results do not contain {description}.")
    return match


def _parse_grid(text: str):
    size = _required_match(r"Grid size \(X by Y\):\s*(\d+) by (\d+)", text, "the grid dimensions")
    nx, ny = map(int, size.groups())
    spacing = _required_match(
        rf"Point spacing \(X by Y\):\s*({_NUMBER}) by ({_NUMBER})",
        text,
        "the grid point spacing",
    )
    dx, dy = map(float, spacing.groups())
    data = _required_match(rf"(?m)^[ \t]*{_NUMBER}(?:[ \t]+{_NUMBER})+[ \t]*\r?$", text, "a numeric grid")
    try:
        values = np.loadtxt(StringIO(text[data.start() :]), ndmin=2)
    except ValueError as ex:
        raise ValueError("Could not parse the high-sampling POP numeric grid.") from ex
    if values.shape != (ny, nx):
        raise ValueError(f"POP grid has shape {values.shape}; expected {(ny, nx)}.")
    if not np.isfinite(values).all() or not np.isfinite((dx, dy)).all() or dx <= 0 or dy <= 0:
        raise ValueError("POP grid contains non-finite data or invalid point spacing.")
    return values, dx, dy, -nx * dx / 2, -ny * dy / 2


class PhysicalOpticsPropagationOutput(AnalysisOutput[PhysicalOpticsPropagationExecMetadata]):
    """POP grid, beam statistics, fiber coupling, and pilot beam information.

    Data arrays have shape ``(ny, nx)`` and are indexed ``[y, x]``. The ``grid``
    and ``mesh`` properties return X/Y coordinate arrays of shape ``(2, ny, nx)``.
    Coordinates are
    relative to the selected field's chief ray. Phase is in radians, relative
    to OpticStudio's pilot-beam reference surface, not an absolute optical path.
    Beam widths are second-moment widths, not pilot-beam sizes.

    High-sampling grids and reported statistics have the precision of the
    ZOS-API text export. ``TheResults`` is absent for high-sampling executions;
    all parsed properties, text export, plotting, and serialization work without it.
    """

    def __init__(self, TheResults, metadata: PhysicalOpticsPropagationExecMetadata, *, text: str, name=None):
        """Copy the grid and parse statistics while the analysis is still open."""
        super().__init__(TheResults, AnalysisType.PhysicalOpticsPropagation, metadata, name=name)
        self._text = text.lstrip("\ufeff")
        if TheResults is None:
            values, self._dx, self._dy, self._xmin, self._ymin = _parse_grid(self._text)
        else:
            if int(TheResults.NumberOfDataGrids) != 1:
                raise ValueError("Expected exactly one grid from physical optics propagation.")
            grid = TheResults.DataGrids[0]
            values = np.array(grid.Values)
            self._dx, self._dy = float(grid.Dx), float(grid.Dy)
            self._xmin, self._ymin = float(grid.MinX), float(grid.MinY)
            if values.shape != (int(grid.Ny), int(grid.Nx)):
                raise ValueError("The POP grid dimensions do not match its numeric data.")
        self._z: DoubleArrayQuantityTy = Quantity(values, self.units_z)

        widths = re.search(
            rf"Beam Width X\s*=\s*({_NUMBER}),\s*Y\s*=\s*({_NUMBER})",
            self._text,
        )
        if widths is None and not metadata.data_type.startswith("transfer_"):
            raise ValueError("POP text results do not contain the beam widths.")
        self._beam_width_x = Quantity(float(widths[1]), self.units_x) if widths else None
        self._beam_width_y = Quantity(float(widths[2]), self.units_y) if widths else None
        self._peak_irradiance = self._parse_quantity(rf"Peak Irradiance\s*=\s*({_NUMBER})", metadata.irradiance_units)
        self._total_power = self._parse_quantity(rf"Total Power\s*[:=]\s*({_NUMBER})", metadata.power_units)
        self._center_phase = self._parse_quantity(rf"Center Phase\s*=\s*({_NUMBER})", Unit("rad"))
        self._phase_reference_radii: dict[str, RealQuantityTy | None] = {
            axis or "beam": Quantity(float(radius), self.units_x) if radius else None
            for axis, radius in re.findall(
                rf"(?:(x|y) )?phase ref to (?:radius\s+({_NUMBER})|a plane)",
                self._text,
            )
        }
        coupling = re.search(
            rf"Fiber Efficiency:\s*System\s+({_NUMBER}),\s*Receiver\s+({_NUMBER}),\s*Coupling\s+({_NUMBER})",
            self._text,
        )
        self._fiber_coupling = PopFiberCouplingData(*map(float, coupling.groups())) if coupling else None
        self._pilot_beams = {
            axis.casefold() if axis else "beam": PopPilotBeamData(
                *(Quantity(float(value), self.units_x) for value in values)
            )
            for axis, *values in re.findall(
                rf"(?m)^(?:(X|Y) )?Pilot:\s*Size=\s*({_NUMBER}),\s*Waist=\s*({_NUMBER}),"
                rf"\s*Pos=\s*({_NUMBER}),\s*Rayleigh=\s*({_NUMBER})",
                self._text,
            )
        }

    def __str__(self) -> str:
        """Make a string representation of the output."""
        s = super().__str__()
        if pilot_beams := self.pilot_beams:
            if beam := pilot_beams.get("beam"):
                s += f"\n\n    Pilot Beam:\n{indent(beam, ind=" " * 8)}"
            else:
                if beamx := pilot_beams.get("x"):
                    s += f"\n\n    Pilot Beam X:\n{indent(beamx, ind=" " * 8)}"
                if beamy := pilot_beams.get("y"):
                    s += f"\n\n    Pilot Beam Y:\n{indent(beamy, ind=" " * 8)}"
        if fiber_coupling := self.fiber_coupling:
            s += f"\n\n    Fiber Coupling:\n{indent(fiber_coupling, ind=" " * 8)}"

        return s

    def _parse_quantity(self, pattern: str, units: PlainUnit) -> RealQuantityTy | None:
        match = re.search(pattern, self._text)
        return Quantity(float(match[1]), units) if match else None

    @property
    def description(self) -> str:
        """Description of the selected POP data."""
        return f"Physical optics propagation: {self.metadata.data_type.replace('_', ' ').capitalize()}"

    @property
    def title(self) -> str:
        """Title of the POP output."""
        s = super().title
        if peak_irradiance := self.peak_irradiance:
            s += f"\n    Peak irradiance: {peak_irradiance:.3f~#P}"
        if total_power := self.total_power:
            s += f"\n    Total power: {total_power:.3f~#P}"
        if pilot_beams := self.pilot_beams:
            if beam := pilot_beams.get("beam"):
                s += f"\n    Pilot beam: {beam.description}"
            else:
                if beamx := pilot_beams.get("x"):
                    s += f"\n    Pilot beam x: {beamx.description}"
                if beamy := pilot_beams.get("y"):
                    s += f"\n    Pilot beam y: {beamy.description}"
        if (beam_width_x := self.beam_width_x) and (beam_width_y := self.beam_width_y):
            s += f"\n    Beam width (x, y): ({beam_width_x:.3f~#P}, {beam_width_y:.3f~#P})"

        return s

    @property
    def units_x(self) -> PlainUnit:
        """Coordinate units, equal to the system lens units."""
        return self.metadata.lens_units

    @property
    def units_y(self) -> PlainUnit:
        """Coordinate units, equal to the system lens units."""
        return self.metadata.lens_units

    @property
    def units_z(self) -> PlainUnit:
        """Irradiance units, radians for phase, or dimensionless transfer magnitude."""
        if "phase" in self.metadata.data_type:
            return Unit("rad")
        if self.metadata.data_type == "transfer_magnitude":
            return Unit("")
        return self.metadata.irradiance_units

    @property
    def xlabel(self) -> str:
        """X-coordinate label."""
        return f"X position [{self.units_x:~P}]"

    @property
    def ylabel(self) -> str:
        """Y-coordinate label."""
        return f"Y position [{self.units_y:~P}]"

    @property
    def zlabel(self) -> str:
        """Selected data and its units."""
        return f"{self.metadata.data_type.replace('_', ' ').capitalize()} [{self.units_z:~P}]"

    @property
    def nx(self) -> int:
        """Number of X samples in the output grid."""
        return self._z.m.shape[1]

    @property
    def ny(self) -> int:
        """Number of Y samples in the output grid."""
        return self._z.m.shape[0]

    @property
    def shape(self) -> tuple[int, int]:
        """Numeric array shape, ``(ny, nx)``."""
        return self.ny, self.nx

    @property
    def dx(self) -> RealQuantityTy:
        """X spacing of the output grid."""
        return Quantity(self._dx, self.units_x)

    @property
    def dy(self) -> RealQuantityTy:
        """Y spacing of the output grid."""
        return Quantity(self._dy, self.units_y)

    @property
    def xmin(self) -> RealQuantityTy:
        """Smallest grid coordinate along X, in lens units."""
        return Quantity(self._xmin, self.units_x)

    @property
    def xmax(self) -> RealQuantityTy:
        """Largest grid coordinate along X, in lens units."""
        return Quantity(self._xmin + (self.nx - 1) * self._dx, self.units_x)

    @property
    def ymin(self) -> RealQuantityTy:
        """Smallest grid coordinate along Y, in lens units."""
        return Quantity(self._ymin, self.units_y)

    @property
    def ymax(self) -> RealQuantityTy:
        """Largest grid coordinate along Y, in lens units."""
        return Quantity(self._ymin + (self.ny - 1) * self._dy, self.units_y)

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """X coordinates relative to the chief ray."""
        return Quantity(self._xmin + np.arange(self.nx) * self._dx, self.units_x)

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """Y coordinates relative to the chief ray."""
        return Quantity(self._ymin + np.arange(self.ny) * self._dy, self.units_y)

    @property
    def z(self) -> DoubleArrayQuantityTy:
        """Owned two-dimensional irradiance, phase, or transfer data."""
        return self._z

    @property
    def grid(self) -> DoubleArrayQuantityTy:
        """An alias to :attr:`.PhysicalOpticsPropagationOutput.mesh`."""
        return self.mesh

    @property
    def mesh(self) -> DoubleArrayQuantityTy:
        """X/Y coordinate mesh of shape ``(2, ny, nx)``, in lens units.

        Both coordinate arrays use the same ``[y, x]`` indexing as :attr:`.PhysicalOpticsPropagationOutput.z`.
        """
        return Quantity(np.array(np.meshgrid(self.x.m, self.y.m)), self.units_x)

    @property
    def extent(self) -> DoubleArrayQuantityTy:
        """Minimum and maximum sample coordinates as ``[xmin, xmax, ymin, ymax]``."""
        return Quantity(np.array([self.xmin.m, self.xmax.m, self.ymin.m, self.ymax.m]), self.units_x)

    @property
    def beam_width_x(self) -> RealQuantityTy | None:
        """Second-moment X beam width, or None for transfer-function displays."""
        return self._beam_width_x

    @property
    def beam_width_y(self) -> RealQuantityTy | None:
        """Second-moment Y beam width, or None for transfer-function displays."""
        return self._beam_width_y

    @property
    def peak_irradiance(self) -> RealQuantityTy | None:
        """Reported peak irradiance, or None when the selected text display omits it."""
        return self._peak_irradiance

    @property
    def total_power(self) -> RealQuantityTy | None:
        """Reported total beam power, or None when the selected text display omits it."""
        return self._total_power

    @property
    def fiber_coupling(self) -> PopFiberCouplingData | None:
        """Reported fiber efficiencies, or None when not included in the text output."""
        return self._fiber_coupling

    @property
    def center_phase(self) -> RealQuantityTy | None:
        """Reported phase at the grid center, or None for non-phase displays."""
        return self._center_phase

    @property
    def phase_reference_radii(self) -> dict[str, RealQuantityTy | None]:
        """Pilot reference radii keyed by beam/axis; None denotes a reference plane."""
        return self._phase_reference_radii.copy()

    @property
    def pilot_beams(self) -> dict[str, PopPilotBeamData]:
        """Pilot data keyed by ``"beam"``, or by ``"x"`` and ``"y"`` for separate propagation."""
        return self._pilot_beams.copy()

    def retrieve_results_text(self) -> str:
        """Return cached text, including after closure or deserialization."""
        return self._text

    def write_results_text(
        self,
        file: Path | str,
        on_overwrite: Literal["error", "warn", "silent"] = "warn",
    ) -> Path:
        """Write cached text with the standard output overwrite policy."""
        if on_overwrite not in ("error", "warn", "silent"):
            raise ValueError(f"Invalid overwrite policy: {on_overwrite!r}")
        file = Path(file).expanduser().resolve().with_suffix(".txt")
        if file.exists():
            if on_overwrite == "error":
                raise FileExistsError(f"File {file} already exists.")
            if on_overwrite == "warn":
                logger.warning("File %s already exists and will be overwritten.", file)
        file.write_text(self._text, encoding="utf-16")
        logger.info("Physical optics propagation results written to %s", file)
        return file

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
        """Plot the physical optics propagation results on a single figure.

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
        fig, ax = get_fig_ax3d(fig) if plot_type == "surface" else get_fig_ax(fig)
        ax = cast("Axes", ax)
        auto_plot_output_2D_data(self, ax, plot_type=plot_type, log=log, cmap=cmap)
        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        ax.set_title(self.title if title is True else title or "")
        return fig, ax

    @auto_process_plotter()
    def pvplot(
        self,
        plotter: "Plotter | None" = None,
        title: str | bool = True,
        cmap: "str | Colormap | None" = None,
        show_edges: bool = False,
        show_scalar_bar: bool = True,
        lighting: bool = True,
        off_screen: bool = False,
        show: bool = True,
        jupyter_backend: "JupyterBackendOptions | None" = None,
        **kwargs,
    ) -> "Plotter":
        """Plot the physical optics propagation results as a 3D surface using PyVista.

        The surface height and scalar colors represent the selected irradiance,
        phase, or transfer data. Coordinates use lens units. Both normal and
        high-sampling results can be plotted after closing the analysis.

        Parameters
        ----------
        plotter : :class:`pyvista.Plotter` | None
            An existing PyVista plotter to add the mesh to. If None, a new
            plotter is created.

            Default: None

        title : str | bool
            A custom plot title, or flag indicating whether to use the default
            title. False disables the title.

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

        off_screen : bool
            Whether to create a new plotter in off-screen mode. This does not
            change the rendering mode of an existing plotter.

            Default: False

        show : bool
            Whether to display the plotter window. Set to False to customize
            the returned plotter before displaying it.

            Default: True

        jupyter_backend : str | None
            Jupyter backend to use when displaying the plotter in a notebook.

            Default: None, such that PyVista chooses its default backend.

        kwargs : Keyword Arguments
            Additional keyword arguments passed to :meth:`pyvista.Plotter.add_mesh`.

        Returns
        -------
        plotter : :class:`pyvista.Plotter`
            The PyVista plotter containing the POP surface.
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

        if title is True:
            title = self.title
        if title:
            plotter.add_title(title, font_size=10)

        return plotter
