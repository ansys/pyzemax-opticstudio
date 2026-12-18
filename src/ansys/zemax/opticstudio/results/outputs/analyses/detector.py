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

"""Tailored results for Rectangle, Color, and Polar Detector Viewers."""

from dataclasses import dataclass
import importlib
import logging
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Literal

import numpy as np
from pint import Quantity as PintQuantity
from pint.facets.plain import PlainUnit

from .... import Quantity, Unit
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....utilities._type_aliases import DoubleArrayTy, RealQuantityTy
from ....utilities.plotting import auto_plot_output_2D_data, auto_process_figure, get_fig_ax
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

logger = logging.getLogger(__name__)

# The NumPy-capable quantity type exposes slicing to type checkers.
DoubleArrayQuantityTy = PintQuantity[DoubleArrayTy]


@dataclass(frozen=True, eq=False)
class DetectorViewerExecMetadata(BaseExecMetadata):
    """Immutable settings and units used in a detector-viewer execution."""

    detector_info: BasicEditorRowInfo
    """Snapshot of the selected detector's identity."""
    data_type: str
    """Python-facing physical data mode."""
    show_as: str
    """Python-facing display mode."""
    normalized: bool
    """Whether Polar directivity values were normalized; False for maps/images."""
    smoothing: int
    """Number of native smoothing passes applied to the detector data."""
    coordinate_units: PlainUnit
    """Units of the map coordinates or line abscissa."""
    value_units: PlainUnit
    """Units of the scalar map or line values."""
    lens_units: PlainUnit
    """Lens units used by the spatial beam statistics."""
    source_units: PlainUnit
    """Source units used to distinguish radiometric, photometric, and energy data."""
    zrd_file: Path | None
    """Ray database, or None for current in-memory detector data."""
    ray_filter: str
    """Filter applied when reading the ray database."""

    _name_formatter = {**BaseExecMetadata._name_formatter, "detector_info": "Detector"}
    _exclude_from_auto_str = (
        *BaseExecMetadata._exclude_from_auto_str,
        "coordinate_units",
        "value_units",
        "lens_units",
        "source_units",
    )
    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "detector_info",
        "data_type",
        "show_as",
        "normalized",
        "smoothing",
        "zrd_file",
        "ray_filter",
    )


class BaseDetectorViewerOutput(AnalysisOutput[DetectorViewerExecMetadata]):
    """Shared cached coordinates and plotting for tailored detector results.

    Scalar maps use ``z[y, x]``. Coordinates refer to pixel centers for flat
    detectors and the native angular samples for Polar detectors. Mode-specific
    properties raise :class:`ValueError` when the selected display lacks that data.
    Scalar maps are linear; use NumPy operations on their magnitudes for logarithmic
    values, masking non-positive values before taking logarithms.
    """

    def __init__(self, TheResults, metadata: DetectorViewerExecMetadata, *args, **kwargs):
        """Cache coordinates and map/image data before the viewer is closed."""
        super().__init__(TheResults, AnalysisType.DetectorViewer, metadata, *args, **kwargs)
        self._x: DoubleArrayTy | None = None
        self._y: DoubleArrayTy | None = None
        self._z: DoubleArrayTy | None = None
        self._rgb: DoubleArrayTy | None = None
        self._extent: DoubleArrayTy | None = None
        scalar_count = int(TheResults.NumberOfDataGrids)
        rgb_count = int(TheResults.NumberOfDataGridsRgb)
        if scalar_count + rgb_count:
            if scalar_count + rgb_count != 1:
                raise RuntimeError("Expected exactly one detector map or RGB image.")
            grid = TheResults.GetDataGrid(0) if scalar_count else TheResults.GetDataGridRgb(0)
            nx, ny = int(grid.Nx), int(grid.Ny)
            dx, dy = float(grid.Dx), float(grid.Dy)
            xmin, ymin = float(grid.MinX), float(grid.MinY)
            angular = isinstance(self, DetectorPolarViewerOutput)
            offset = 0.0 if angular else 0.5
            x = xmin + (np.arange(nx, dtype=np.float64) + offset) * dx
            y = ymin + (np.arange(ny, dtype=np.float64) + offset) * dy
            self._x, self._y = x, y
            self._extent = np.array([xmin, xmin + nx * dx, ymin, ymin + ny * dy])
            if angular:
                self._extent = np.array([xmin, x[-1], ymin - dy / 2, y[-1] + dy / 2])
            if scalar_count:
                self._z = np.array(grid.Values, dtype=float)
                if self._z.shape != (ny, nx):
                    raise RuntimeError(f"Unexpected detector map shape {self._z.shape}; expected {(ny, nx)}.")
            else:
                System = importlib.import_module("System")
                channels = [System.Array[System.Single](nx * ny) for _ in range(3)]
                grid.FillValues(nx * ny, *channels)
                self._rgb = np.stack([np.array(c, dtype=float).reshape(ny, nx) for c in channels], axis=-1) / 255

    def __setstate__(self, state):
        """Restore path metadata without reconnecting to the ZOS-API."""
        super().__setstate__(state)
        if self.metadata.zrd_file is not None:
            object.__setattr__(self.metadata, "zrd_file", Path(self.metadata.zrd_file))

    def _require(self, value: DoubleArrayTy | None, description: str) -> DoubleArrayTy:
        if value is None:
            raise ValueError(f"The '{self.metadata.show_as}' display does not provide {description}.")
        return value

    @property
    def description(self) -> str:
        """A brief description of the detector output."""
        if self.metadata.show_as in ("grey scale", "inverse grey scale", "false color", "inverse false color"):
            show_as = ""
        else:
            show_as = self.metadata.show_as.title() + " "
        data_type = self.metadata.data_type.capitalize()
        s = f"{show_as}{data_type} at Detector: {self.metadata.detector_info.label}"
        if zrd_file := self.metadata.zrd_file:
            s += f"\nZRD File: {zrd_file.name}"
            if ray_filter := self.metadata.ray_filter:
                s += f"\nRay Filter: {ray_filter}"
        try:
            if data_type.lower() != "phase":
                s += f"\nTotal {data_type}: {self.z.sum():.5g~P}"
                s += f"\nMax. {data_type}: {self.z.max():.5g~P}"
        except Exception:
            pass
        return s

    @property
    def units_x(self) -> PlainUnit:
        """Units of the horizontal coordinate, or line abscissa."""
        return self.metadata.coordinate_units

    @property
    def units_y(self) -> PlainUnit:
        """Units of the vertical map coordinate."""
        return self.metadata.coordinate_units

    @property
    def units_z(self) -> PlainUnit:
        """Units of scalar map or line values; RGB channels are dimensionless."""
        return self.metadata.value_units

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """Horizontal map coordinates, aligned with the columns of :attr:`z`."""
        return Quantity(self._require(self._x, "map coordinates").copy(), self.units_x)

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """Vertical map coordinates, aligned with the rows of :attr:`z`."""
        return Quantity(self._require(self._y, "map coordinates").copy(), self.units_y)

    @property
    def z(self) -> DoubleArrayQuantityTy:
        """Scalar map values with shape ``(ny, nx)`` and physical units.

        A row cross section is ``z[row, :]``; a column cross section is
        ``z[:, column]``. True-color and line modes do not provide this property.
        """
        return Quantity(self._require(self._z, "a scalar map").copy(), self.units_z)

    @property
    def nx(self) -> int:
        """Number of horizontal map samples."""
        return self._require(self._x, "map coordinates").size

    @property
    def ny(self) -> int:
        """Number of vertical map samples."""
        return self._require(self._y, "map coordinates").size

    @property
    def shape(self) -> tuple[int, int]:
        """Map/image resolution in NumPy order, ``(ny, nx)``."""
        return self.ny, self.nx

    @property
    def dx(self) -> RealQuantityTy:
        """Horizontal map sample spacing."""
        x = self._require(self._x, "map coordinates")
        return Quantity((self.extent.m[1] - self.extent.m[0]) if x.size == 1 else x[1] - x[0], self.units_x)

    @property
    def dy(self) -> RealQuantityTy:
        """Vertical map sample spacing."""
        y = self._require(self._y, "map coordinates")
        return Quantity((self.extent.m[3] - self.extent.m[2]) if y.size == 1 else y[1] - y[0], self.units_y)

    @property
    def extent(self) -> DoubleArrayQuantityTy:
        """Map/image bounds ``[xmin, xmax, ymin, ymax]`` with coordinate units."""
        return Quantity(self._require(self._extent, "map bounds").copy(), self.units_x)

    @property
    def mesh(self) -> DoubleArrayQuantityTy:
        """Coordinate mesh with shape ``(2, ny, nx)``, ordered as X then Y."""
        return Quantity(np.array(np.meshgrid(self.x.m, self.y.m)), self.units_x)

    @property
    def xmin(self) -> RealQuantityTy:
        """Lower horizontal map/image bound, not the first flat-pixel center."""
        return Quantity(float(self.extent.m[0]), self.units_x)

    @property
    def xmax(self) -> RealQuantityTy:
        """Upper horizontal map/image bound."""
        return Quantity(float(self.extent.m[1]), self.units_x)

    @property
    def ymin(self) -> RealQuantityTy:
        """Lower vertical map/image bound."""
        return Quantity(float(self.extent.m[2]), self.units_y)

    @property
    def ymax(self) -> RealQuantityTy:
        """Upper vertical map/image bound."""
        return Quantity(float(self.extent.m[3]), self.units_y)

    @property
    def xlabel(self) -> str:
        """Physical horizontal-axis label, including its units."""
        domain = "angle" if self.units_x == Unit("degrees") else "position"
        return f"X {domain} [{self.units_x:~P}]"

    @property
    def ylabel(self) -> str:
        """Physical vertical-axis label, including its units."""
        domain = "angle" if self.units_y == Unit("degrees") else "position"
        return f"Y {domain} [{self.units_y:~P}]"

    @property
    def zlabel(self) -> str:
        """Physical data label, including its units."""
        mode = self.metadata.data_type
        photometric = self.metadata.source_units.dimensionality == Unit("lm").dimensionality
        energy = self.metadata.source_units.dimensionality == Unit("J").dimensionality
        if mode in ("irradiance", "coherent irradiance"):
            label = "Illuminance" if photometric else "Fluence" if energy else "Irradiance"
            if mode == "coherent irradiance":
                label = f"Coherent {label.lower()}"
        elif mode == "phase":
            label = "Coherent phase"
        elif mode.startswith("radiance"):
            label = f"{'Luminance' if photometric else 'Radiance'} ({mode.removeprefix('radiance ')} space)"
        else:
            label = "Luminous intensity" if photometric else "Intensity"
        return f"{label} [{self.units_z:~P}]"

    def _plot_data(
        self,
        ax: "Axes",
        plot_type: Literal["image", "surface", "contour", "contourf"],
        cmap: str | None,
        log: bool,
    ):
        if self._rgb is not None:
            xmin, xmax, ymin, ymax = (float(v) for v in self.extent.m)
            extent = (xmin, xmax, ymin, ymax)
            if cmap:
                logger.warning("Colormap ('%s') is ignored for true-color images.", cmap)
            if log:
                logger.warning("Logarithmic plotting is ignored for true-color images.")
            if plot_type != "image":
                logger.warning("Plot type ('%s') is ignored for true-color images.", plot_type)
            ax.imshow(self._rgb, extent=extent, origin="lower")
        else:
            if log and not np.any(self.z.m > 0):
                raise ValueError("Logarithmic plotting requires positive detector values.")
            ax, _ = auto_plot_output_2D_data(self, ax=ax, plot_type=plot_type, log=log, cmap=cmap)
        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

    def _get_plot_axes(self, fig):
        return get_fig_ax(fig)

    @auto_process_figure()
    def plot(
        self,
        fig: "Figure | None" = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        plot_type: Literal["image", "surface", "contour", "contourf"] = "image",
        cmap: str | None = None,
        log: bool = False,
        **kwargs,
    ) -> tuple["Figure", "Axes"]:
        """Plot a physical map, true-color image, spectrum, or directivity curve.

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
            Type of plot to display. This only applies to scalar maps and is ignored for RGB images and
            line modes.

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

        Notes
        -----
        Polar maps use polar axes with azimuth as the angular coordinate and polar
        angle as the radial coordinate. An existing figure for such a map must
        already have polar axes. Spectra and directivity use ordinary Cartesian axes.
        """
        from matplotlib.axes import Axes

        unknown = set(kwargs).difference(("add_logo",))
        if unknown:
            raise TypeError(f"Unsupported detector plot settings: {', '.join(sorted(unknown))}.")
        fig, ax = self._get_plot_axes(fig)
        assert isinstance(ax, Axes)
        self._plot_data(ax, plot_type=plot_type, cmap=cmap, log=log)
        if title:
            ax.set_title(self.title if title is True else title)
        return fig, ax


class DetectorRectangleViewerOutput(BaseDetectorViewerOutput):
    """Rectangle-detector map and wavelength-dependent spatial beam statistics."""

    def __init__(self, TheResults, metadata: DetectorViewerExecMetadata, *args, **kwargs):
        """Cache the scalar map and named centroid/RMS data."""
        super().__init__(TheResults, metadata, *args, **kwargs)
        self._require(self._z, "a scalar map")
        self._beam_wavelengths: DoubleArrayTy | None = None
        self._beam_values: DoubleArrayTy | None = None
        for i in range(TheResults.NumberOfDataSeries):
            series = TheResults.GetDataSeries(i)
            if tuple(series.SeriesLabels) == (
                "Centroid-X",
                "Centroid-Y",
                "RMS Spot Radius",
                "RMS Spot X",
                "RMS Spot Y",
            ):
                self._beam_wavelengths = np.array(series.XData.Data, dtype=float)
                self._beam_values = np.array(series.YData.Data, dtype=float)
                if self._beam_values.shape != (self._beam_wavelengths.size, 5):
                    raise RuntimeError("Unexpected Rectangle detector beam-statistics shape.")

    @property
    def has_beam_statistics(self) -> bool:
        """Whether wavelength-dependent beam statistics were provided."""
        return self._beam_values is not None

    @property
    def beam_wavelengths(self) -> DoubleArrayQuantityTy:
        """Wavelengths corresponding to the centroid/RMS arrays, in micrometers."""
        return Quantity(self._require(self._beam_wavelengths, "beam statistics").copy(), "um")

    def _beam_column(self, index: int) -> DoubleArrayQuantityTy:
        return Quantity(self._require(self._beam_values, "beam statistics")[:, index].copy(), self.metadata.lens_units)

    @property
    def centroid_x(self) -> DoubleArrayQuantityTy:
        """Spatial X centroid for each :attr:`beam_wavelengths` entry."""
        return self._beam_column(0)

    @property
    def centroid_y(self) -> DoubleArrayQuantityTy:
        """Spatial Y centroid for each :attr:`beam_wavelengths` entry."""
        return self._beam_column(1)

    @property
    def rms_radius(self) -> DoubleArrayQuantityTy:
        """Spatial RMS beam radius for each :attr:`beam_wavelengths` entry."""
        return self._beam_column(2)

    @property
    def rms_width_x(self) -> DoubleArrayQuantityTy:
        """Spatial RMS X width for each :attr:`beam_wavelengths` entry."""
        return self._beam_column(3)

    @property
    def rms_width_y(self) -> DoubleArrayQuantityTy:
        """Spatial RMS Y width for each :attr:`beam_wavelengths` entry."""
        return self._beam_column(4)


class DetectorColorViewerOutput(BaseDetectorViewerOutput):
    """Color-detector scalar/RGB maps or flux-versus-wavelength results."""

    def __init__(self, TheResults, metadata: DetectorViewerExecMetadata, *args, **kwargs):
        """Cache image pixels or wavelength-bin flux without generic containers."""
        super().__init__(TheResults, metadata, *args, **kwargs)
        self._wavelengths: DoubleArrayTy | None = None
        self._flux: DoubleArrayTy | None = None
        if metadata.show_as == "spectrum":
            if TheResults.NumberOfDataSeries != 1:
                raise RuntimeError("Expected one Color detector spectrum.")
            series = TheResults.GetDataSeries(0)
            self._wavelengths = np.array(series.XData.Data, dtype=float)
            values = np.array(series.YData.Data, dtype=float)
            if values.shape != (self._wavelengths.size, 1):
                raise RuntimeError("Unexpected Color detector spectrum shape.")
            self._flux = values[:, 0]
        elif self._z is None and self._rgb is None:
            raise RuntimeError("The Color detector viewer did not produce its requested map/image.")

    @property
    def rgb_data(self) -> DoubleArrayTy:
        """True-color pixels in [0, 1], with shape ``(ny, nx, 3)``.

        Available only for ``show_as="true color"``. The last axis is R, G, B.
        """
        return self._require(self._rgb, "a true-color image").copy()

    @property
    def wavelengths(self) -> DoubleArrayQuantityTy:
        """Spectral wavelength-bin centers in micrometers."""
        return Quantity(self._require(self._wavelengths, "a spectrum").copy(), "um")

    @property
    def flux(self) -> DoubleArrayQuantityTy:
        """Flux per wavelength bin, not flux density per unit wavelength."""
        return Quantity(self._require(self._flux, "a spectrum").copy(), self.units_z)

    def _plot_data(
        self,
        ax: "Axes",
        plot_type: Literal["image", "surface", "contour", "contourf"],
        cmap: str | None,
        log: bool,
    ):
        if self._flux is None:
            return super()._plot_data(ax, plot_type=plot_type, cmap=cmap, log=log)
        ax.plot(self.wavelengths.m, self.flux.m)
        ax.set_xlabel("Wavelength [um]")
        ax.set_ylabel(f"Flux per bin [{self.units_z:~P}]")


class DetectorPolarViewerOutput(BaseDetectorViewerOutput):
    """Polar-detector angular maps, RGB images, or directivity curves."""

    def __init__(self, TheResults, metadata: DetectorViewerExecMetadata, *args, **kwargs):
        """Cache angular samples and directivity columns."""
        super().__init__(TheResults, metadata, *args, **kwargs)
        self._scan_angles: DoubleArrayTy | None = None
        self._directivity: DoubleArrayTy | None = None
        self._directivity_angles: DoubleArrayTy | None = None
        if metadata.show_as.startswith("directivity"):
            if TheResults.NumberOfDataSeries != 1:
                raise RuntimeError("Expected one Polar detector directivity result.")
            series = TheResults.GetDataSeries(0)
            self._scan_angles = np.array(series.XData.Data, dtype=float)
            self._directivity = np.array(series.YData.Data, dtype=float)
            self._directivity_angles = np.array([float(label) for label in series.SeriesLabels])
            if self._directivity.shape != (self._scan_angles.size, self._directivity_angles.size):
                raise RuntimeError("Unexpected Polar detector directivity shape.")
        elif self._z is None and self._rgb is None:
            raise RuntimeError("The Polar detector viewer did not produce its requested map/image.")

    @property
    def polar_angles(self) -> DoubleArrayQuantityTy:
        """Polar-angle samples in degrees, aligned with the map columns."""
        return self.x

    @property
    def azimuths(self) -> DoubleArrayQuantityTy:
        """Azimuth samples in degrees, aligned with the map rows."""
        return self.y

    @property
    def rgb_data(self) -> DoubleArrayTy:
        """Normalized RGB angular image with shape ``(ny, nx, 3)``."""
        return self._require(self._rgb, "a true-color image").copy()

    @property
    def scan_angles(self) -> DoubleArrayQuantityTy:
        """Directivity scan angles in degrees.

        Full and half displays can return the same native scan range; no samples
        are discarded to imitate a display-only layout choice.
        """
        return Quantity(self._require(self._scan_angles, "directivity curves").copy(), "degrees")

    @property
    def directivity_angles(self) -> DoubleArrayQuantityTy:
        """Azimuth angle of each column in :attr:`directivity`, in degrees."""
        return Quantity(self._require(self._directivity_angles, "directivity curves").copy(), "degrees")

    @property
    def directivity(self) -> DoubleArrayQuantityTy:
        """Intensity columns with shape ``(scan samples, selected azimuths)``.

        Values are dimensionless for normalized directivity and have source-unit
        per steradian units otherwise.
        """
        return Quantity(self._require(self._directivity, "directivity curves").copy(), self.units_z)

    @property
    def xlabel(self) -> str:
        """Polar-map horizontal coordinate label."""
        return "Polar angle [deg]"

    @property
    def ylabel(self) -> str:
        """Polar-map vertical coordinate label."""
        return "Azimuth [deg]"

    def _get_plot_axes(self, fig):
        from matplotlib.projections.polar import PolarAxes

        if self._directivity is not None:
            return get_fig_ax(fig)
        fig, ax = get_fig_ax(fig, subplot_kw={"projection": "polar"})
        if not isinstance(ax, PolarAxes):
            raise ValueError("A supplied figure must have polar axes to plot a Polar detector map.")
        return fig, ax

    def _animate_scan_hook(self, fig: "Figure", **plot_kwargs) -> None:
        """Animation hook method used by :func:`.animate_analysis_scan`."""
        if self._directivity is None:  # maps need polar axes, which plot does not create for a given figure
            fig.add_subplot(projection="polar")
        super()._animate_scan_hook(fig, **plot_kwargs)

    def _plot_data(
        self,
        ax: "Axes",
        plot_type: Literal["image", "surface", "contour", "contourf"],
        cmap: str | None,
        log: bool,
    ):
        if self._directivity is None:
            from matplotlib.colors import LogNorm

            polar = self.polar_angles.m
            azimuth = self.azimuths.to("radians").m
            polar_edges = np.r_[polar[0], (polar[:-1] + polar[1:]) / 2, polar[-1]]
            delta = float(self.dy.to("radians").m)
            azimuth_edges = np.r_[azimuth - delta / 2, azimuth[-1] + delta / 2]
            if self._rgb is not None:
                ax.pcolormesh(azimuth_edges, polar_edges, self._rgb.transpose(1, 0, 2), shading="flat")
            else:
                if log and not np.any(self.z.m > 0):
                    raise ValueError("Logarithmic plotting requires positive detector values.")
                mesh = ax.pcolormesh(
                    azimuth_edges,
                    polar_edges,
                    self.z.m.T,
                    shading="flat",
                    cmap=cmap,
                    norm=LogNorm() if log else None,
                )
                ax.figure.colorbar(mesh, ax=ax, label=self.zlabel)
            ax.set_ylim(float(polar[0]), float(polar[-1]))
            ax.set_ylabel("Polar angle [deg]")
            return
        for i, angle in enumerate(self.directivity_angles.m):
            plot_func = ax.semilogy if log else ax.plot
            plot_func(self.scan_angles.m, self.directivity.m[:, i], label=f"{angle:g} deg")
        ax.set_xlabel("Scan angle [deg]")
        ax.set_ylabel("Normalized intensity" if self.units_z.dimensionless else f"Intensity [{self.units_z:~P}]")
        ax.legend(title="Azimuth")
        ax.autoscale(enable=True, tight=True)
