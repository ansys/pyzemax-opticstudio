"""Surface output classes."""

from abc import abstractmethod
from typing import ClassVar, Literal

import numpy as np

from .... import Quantity, Unit
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....utilities._type_aliases import DoubleArrayQuantityTy, DoubleArrayTy, RealQuantityTy
from ....utilities.data import derived_frozen_dataclass
from ....utilities.plotting import (
    auto_plot_output_2D_data,
    auto_process_figure,
    get_fig_ax,
    has_dark_background,
)
from ....utilities.reqs import requires_package
from ..base import BaseExecMetadata
from .generic import AnalysisOutput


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


@derived_frozen_dataclass
class BaseSurfaceExecMetadata(BaseExecMetadata):
    """The base of surface-related analyses."""

    surf_info: BasicEditorRowInfo
    lens_units: Unit

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "surf_info": "Surface",
        "lens_units": "Lens Units",
    }


@derived_frozen_dataclass
class BaseCrossExecMetadata(BaseSurfaceExecMetadata):
    """Base of surface-cross-related analyses."""

    angle: RealQuantityTy

    _name_formatter = {
        **BaseSurfaceExecMetadata._name_formatter,
        "angle": "Angle",
    }


class BaseSurfaceOutput(AnalysisOutput):
    """Analysis results class for surface phase analysis executions."""

    __xlabel = "X"
    __ylabel = "Y"

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: BaseSurfaceExecMetadata,
        *args,
        **kwargs,
    ):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)

        assert len(self.TheResults.DataGrids) == 1
        Grid = self.TheResults.DataGrids[0]

        self.__dx = Quantity(float(Grid.Dx), self.units_x)
        self.__dy = Quantity(float(Grid.Dy), self.units_y)
        self.__nx = int(Grid.Nx)
        self.__ny = int(Grid.Ny)
        self.__xmin = Quantity(float(Grid.MinX), self.units_x)
        self.__xmax = self.__xmin + (self.nx - 1) * self.dx
        self.__ymin = Quantity(float(Grid.MinY), self.units_y)
        self.__ymax = self.__ymin + (self.ny - 1) * self.dy
        self.__z: DoubleArrayTy = np.array(Grid.Values)

    @property
    def metadata(self) -> BaseSurfaceExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def dx(self) -> float:
        """Surface grid spacing in x-direction."""
        return self.__dx

    @property
    def dy(self) -> float:
        """Surface grid spacing in y-direction."""
        return self.__dy

    @property
    def extent(self) -> DoubleArrayQuantityTy:
        """Extent of the surface grid as a :class:`pint.PlainQuantity`.

        Effectively equivalent to: ``[xmin, xmax, ymin, ymax]``.
        """
        return Quantity(
            np.array([self.xmin.m, self.xmax.m, self.ymin.m, self.ymax.m]), self.metadata.lens_units
        )

    @property
    def grid(self) -> DoubleArrayQuantityTy:
        """An alias to :attr:`.SurfacePhase.mesh`."""
        return self.mesh

    @property
    def mesh(self) -> DoubleArrayQuantityTy:
        """A mesh-grid of the underlying surface grid data coordinates."""
        return Quantity(
            np.mgrid[
                self.xmin.m : self.xmax.m : self.nx * 1j, self.ymin.m : self.ymax.m : self.ny * 1j
            ],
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
        return Quantity(np.linspace(self.xmin, self.xmax, self.nx), self.units_x)

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """The y values of the grid."""
        return Quantity(np.linspace(self.ymin, self.ymax, self.ny), self.units_y)

    @property
    def z(self) -> DoubleArrayTy:
        """The surface data as a 2D :class:`numpy.ndarray`."""
        return self.__z.copy()

    @property
    def z_masked(self) -> np.ma.MaskedArray:
        """The surface data, with NaNs masked, as a :class:`numpy.ma.MaskedArray`."""
        return np.ma.masked_invalid(self.__z.copy())

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return f"{self.__xlabel} [{self.units_x}]"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return f"{self.__ylabel} [{self.units_y}]"

    @property
    def xmin(self) -> Quantity:
        """Smallest surface grid coordinate along x-axis."""
        return self.__xmin

    @property
    def xmax(self) -> Quantity:
        """Largest surface grid coordinate along x-axis."""
        return self.__xmax

    @property
    def ymin(self) -> Quantity:
        """Smallest surface grid coordinate along y-axis."""
        return self.__ymin

    @property
    def ymax(self) -> Quantity:
        """Largest surface grid coordinate along y-axis."""
        return self.__ymax

    @property
    def units_x(self) -> Unit:
        """Units of the x axis data."""
        return self.metadata.lens_units

    @property
    def units_y(self) -> Unit:
        """Units of the y axis data."""
        return self.metadata.lens_units

    @property
    @abstractmethod
    def units_z(self) -> Unit:
        """Units of the z axis data."""
        raise NotImplementedError(
            "The property units_z is not implemented because it is a base class."
        )

    @requires_package("scipy", opt_group="sci-extra")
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

        Examples
        --------
        Run a surface phase analysis, then construct a regular-grid interpolator on the resulting data:

        .. jupyter-execute::

            import ansys.zemax.opticstudio as zmx
            import matplotlib.pyplot as plt
            import numpy as np

            with zmx.launch_zos() as zos:
                opsys = zos.load_sample("Sequential/Diffractive components/Achromatic singlet.zmx")

                # Execute Surface Phase analysis with very low sampling
                out = zos.analyses.seq.run_surface_phase(surf=opsys.image_surface.number - 1, sampling="33x33")

                fig, (ax_raw, ax_interp) = plt.subplots(ncols=2)

                fig.sca(ax_raw)
                out.plot(fig=fig, show=False)

                # Define a new coordinate grid with 8x resolution in both x and y
                X_new, Y_new = np.mgrid[
                    out.xmin : out.xmax: (out.nx * 8) * 1j,
                    out.ymin : out.ymax: (out.ny * 8) * 1j
                ]

                # Construct a regular-grid interpolator on the surface phase data...
                interp = out.make_grid_interp()

                # ... and evaluate this interpolator at the new grid points
                Z_new = interp((X_new, Y_new), method="cubic")

                # Ensure any data outside of the surface extent remain as NaNs
                r_max = max(abs(out.xmin.m), abs(out.xmax.m), abs(out.ymin.m), abs(out.ymax.m))
                Z_new[X_new**2 + Y_new**2 > r_max**2] = np.nan

                surf = ax_interp.imshow(Z_new, extent=out.extent.m, origin="lower")
                zmx.utilities.plotting.make_scaled_colorbar(
                    ax_interp, surf, label=out.zlabel + " (interpolated)"
                )

                ax_interp.set_xlabel(out.xlabel)
                ax_interp.set_ylabel(out.ylabel)
                ax_interp.set_title("Wavefront Error Cubic-Interpolated")

                fig.set_size_inches(1.5 * fig.get_size_inches())
                fig.tight_layout()
                fig.subplots_adjust(left=0.15, wspace=0.5)
        """
        from scipy.interpolate import RegularGridInterpolator

        return RegularGridInterpolator([self.x, self.y], self.z_masked.filled(0), **kwargs)

    @auto_process_figure()
    def plot(
        self,
        fig=None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        plot_type: Literal["image", "surface", "contour", "contourf"] = "image",
        log: bool = False,
        cmap: str = None,
    ):
        """Plot the surface phase map output results on a single figure.

        .. note ::

            See :meth:`.Output.plot` for details on the arguments `fig`, `title`, `show`; and
            on the return values.

        Parameters
        ----------
        plot_type : Literal["image", "surface", "contour", "contourf"]
            Type of plot to display.

            Default: "image", such that :func:`matplotlib.pyplot.imshow` is used.

        log : bool,
            Whether to use a log-scale on the z-axis.

            Default: False

        cmap : str | :class:`matplotlib.colors.Colormap`
            Name of a colormap, or a colormap object itself.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.
        """
        fig, ax = get_fig_ax(fig)

        ax, _ = auto_plot_output_2D_data(self, ax, plot_type=plot_type, log=log, cmap=cmap)

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        return fig, ax


class BaseCrossOutput(AnalysisOutput):
    """Base class for the surface-cross-related-output."""

    __xlabel = "Position"

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: BaseSurfaceExecMetadata,
        *args,
        **kwargs,
    ):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)

        assert len(self.TheResults.DataSeries) == 1
        Series = self.TheResults.DataSeries[0]

        self._x_coor: DoubleArrayQuantityTy = Quantity(
            np.array(Series.XData.Data), metadata.lens_units
        )

        num_points = self._x_coor.size

        assert Series.YData.Rows == num_points

        y = np.zeros(num_points, dtype=np.float64)
        val = np.zeros(num_points, dtype=np.float64)

        ydata = np.array(Series.YData.Data)
        y[:] = ydata[:, 0]
        val[:] = ydata[:, 1]

        self._y_coor: DoubleArrayQuantityTy = Quantity(y, metadata.lens_units)
        self._val: DoubleArrayTy = np.array(val)

    @property
    def metadata(self) -> BaseCrossExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def x_coor(self) -> DoubleArrayQuantityTy:
        """Values for the x coordinate."""
        return self._x_coor.copy()

    @property
    def y_coor(self) -> DoubleArrayQuantityTy:
        """Values for the y coordinate."""
        return self._y_coor.copy()

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """Positions for the cross section."""
        x_start = self.x_coor[0] - self.x_coor[len(self.x_coor) // 2]
        y_start = self.y_coor[0] - self.y_coor[len(self.y_coor) // 2]

        r = np.sqrt(np.pow(x_start, 2) + np.pow(y_start, 2))
        res = np.linspace(-r, r, num=len(self.x_coor))
        return res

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
    def units_x(self) -> Unit:
        """Units of the x axis data."""
        return self.metadata.lens_units

    @auto_process_figure()
    def plot(
        self,
        fig=None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        cmap: str = None,
        tight_autoscale: bool = True,
    ):
        """Plot the cross section output results on a single figure.

        .. note ::

            See :meth:`.Output.plot` for details on the arguments `fig`, `title`, `show`; and
            on the return values.

        Parameters
        ----------
        cmap : str | :class:`matplotlib.colors.Colormap`
            Name of a colormap, or a colormap object itself. This will be sampled from
            to plot the individual wavelength data traces.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        tight_autoscale : bool
            See the `tight` argument in :meth:`matplotlib.Axes.autoscale`.

            Default: True
        """
        fig, ax = get_fig_ax(fig)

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
@derived_frozen_dataclass
class SurfaceSagExecMetadata(BaseSurfaceExecMetadata):
    """The surface sag analysis metadata."""

    remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"]
    criterion: Literal["min_volume", "min_rms", "min_rms_with_offset"]
    consider_off_axis_aperture: bool
    reversed: bool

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
    _exclude_from_title: ClassVar[tuple[str]] = (
        "surf_info",
        "lens_units",
        "remove_option",
        "criterion",
        "reversed",
    )


class SurfaceSagOutput(BaseSurfaceOutput):
    """Surface sag analysis output class."""

    __zlabel = "Surface Sag"

    def __init__(self, TheResults, metadata: SurfaceSagExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults, analysis_type=AnalysisType.SurfaceSag, metadata=metadata, *args, **kwargs
        )

    @property
    def z(self) -> DoubleArrayQuantityTy:
        """Surface sag as a 2D :class:`numpy.ndarray`."""
        return Quantity(super().z, self.units_z)

    @property
    def z_masked(self) -> DoubleArrayQuantityTy:
        """Surface sag as a 2D :class:`numpy.ndarray`."""
        return Quantity(super().z_masked, self.units_z)

    @property
    def metadata(self) -> SurfaceSagExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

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
    def zlabel(self) -> str:
        """Label for the z-axis."""
        return f"{self.__zlabel} [{self.units_z}]"

    @property
    def units_z(self) -> Unit:
        """Units of the surface sag data."""
        return self.metadata.lens_units


##### Surface Sag Cross #####
@derived_frozen_dataclass
class SurfaceSagCrossExecMetadata(BaseCrossExecMetadata):
    """The surface sag cross analysis metadata."""

    remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"]
    criterion: Literal["min_volume", "min_rms", "min_rms_with_offset"]
    consider_off_axis_aperture: bool
    reversed: bool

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
    _exclude_from_title: ClassVar[tuple[str]] = (
        "surf_info",
        "lens_units",
        "remove_option",
        "criterion",
        "reversed",
    )


class SurfaceSagCrossOutput(BaseCrossOutput):
    """Surface sag cross analysis output class."""

    __ylabel = "Surface Sag"

    def __init__(self, TheResults, metadata: SurfaceSagCrossExecMetadata, *args, **kwargs):
        """Construct the output."""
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
    def metadata(self) -> SurfaceSagCrossExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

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
    def units_y(self) -> Unit:
        """Units of the surface sag data."""
        return self.metadata.lens_units


##### Surface Slope #####
@derived_frozen_dataclass
class SurfaceSlopeExecMetadata(BaseSurfaceExecMetadata):
    """The surface slope analysis metadata."""

    remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"]
    criterion: Literal["min_volume", "min_rms", "min_rms_with_offset"]
    data: Literal["tangential", "sagittal", "x", "y", "modulus"]
    consider_off_axis_aperture: bool
    reversed: bool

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
    _exclude_from_title: ClassVar[tuple[str]] = (
        "surf_info",
        "lens_units",
        "remove_option",
        "criterion",
        "reversed",
    )


class SurfaceSlopeOutput(BaseSurfaceOutput):
    """Surface slope analysis output class."""

    __zlabel = "Surface Slope"

    def __init__(self, TheResults, metadata: SurfaceSlopeExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults, analysis_type=AnalysisType.SurfaceSlope, metadata=metadata, *args, **kwargs
        )

    @property
    def z(self) -> DoubleArrayQuantityTy:
        """Surface slope as a 2D :class:`numpy.ndarray`."""
        return Quantity(super().z, self.units_z)

    @property
    def z_masked(self) -> DoubleArrayQuantityTy:
        """Surface slope as a 2D :class:`numpy.ndarray`."""
        return Quantity(super().z_masked, self.units_z)

    @property
    def metadata(self) -> SurfaceSlopeExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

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
    def units_z(self) -> Unit:
        """Units of the surface slope data (dimensionless)."""
        return Unit("")


##### Surface Slope Cross #####
@derived_frozen_dataclass
class SurfaceSlopeCrossExecMetadata(BaseCrossExecMetadata):
    """The surface slope cross analysis metadata."""

    remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"]
    criterion: Literal["min_volume", "min_rms", "min_rms_with_offset"]
    data: Literal["tangential", "sagittal", "x", "y", "modulus"]
    consider_off_axis_aperture: bool
    reversed: bool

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
    _exclude_from_title: ClassVar[tuple[str]] = (
        "surf_info",
        "lens_units",
        "remove_option",
        "criterion",
        "reversed",
    )


class SurfaceSlopeCrossOutput(BaseCrossOutput):
    """Surface slope cross analysis output class."""

    __ylabel = "Surface Slope"

    def __init__(self, TheResults, metadata: SurfaceSlopeCrossExecMetadata, *args, **kwargs):
        """Construct the output."""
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
    def metadata(self) -> SurfaceSlopeCrossExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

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
    def units_y(self) -> Unit:
        """Units of the surface slope data (dimensionless)."""
        return Unit("")


##### Surface Curvature #####
@derived_frozen_dataclass
class SurfaceCurvatureExecMetadata(BaseSurfaceExecMetadata):
    """The surface curvature analysis metadata."""

    remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"]
    criterion: Literal["min_volume", "min_rms", "min_rms_with_offset"]
    data: Literal["tangential", "sagittal", "x", "y", "modulus"]
    consider_off_axis_aperture: bool
    reversed: bool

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
    _exclude_from_title: ClassVar[tuple[str]] = (
        "surf_info",
        "lens_units",
        "remove_option",
        "criterion",
        "reversed",
    )


class SurfaceCurvatureOutput(BaseSurfaceOutput):
    """Surface curvature analysis output class."""

    __zlabel = "Surface Curvature"

    def __init__(self, TheResults, metadata: SurfaceCurvatureExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.SurfaceCurvature,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def z(self) -> DoubleArrayQuantityTy:
        """Surface curvature as a 2D :class:`numpy.ndarray`."""
        return Quantity(super().z, self.units_z)

    @property
    def z_masked(self) -> DoubleArrayQuantityTy:
        """Surface curvature as a 2D :class:`numpy.ndarray`."""
        return Quantity(super().z_masked, self.units_z)

    @property
    def metadata(self) -> SurfaceCurvatureExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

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
    def units_z(self) -> Unit:
        """Units of the surface curvature data."""
        return 1 / self.metadata.lens_units


##### Surface Curvature Cross#####
@derived_frozen_dataclass
class SurfaceCurvatureCrossExecMetadata(BaseCrossExecMetadata):
    """The surface curvature cross analysis metadata."""

    remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"]
    criterion: Literal["min_volume", "min_rms", "min_rms_with_offset"]
    data: Literal["tangential", "sagittal", "x", "y", "modulus"]
    consider_off_axis_aperture: bool
    reversed: bool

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
    _exclude_from_title: ClassVar[tuple[str]] = (
        "surf_info",
        "lens_units",
        "remove_option",
        "criterion",
        "reversed",
    )


class SurfaceCurvatureCrossOutput(BaseCrossOutput):
    """Surface curvature cross analysis output class."""

    __ylabel = "Surface Curvature"

    def __init__(self, TheResults, metadata: SurfaceCurvatureCrossExecMetadata, *args, **kwargs):
        """Construct the output."""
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
    def metadata(self) -> SurfaceCurvatureCrossExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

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
    def units_y(self) -> Unit:
        """Units of the surface curvature data."""
        return 1 / self.metadata.lens_units


##### Surface Phase #####
@derived_frozen_dataclass
class SurfacePhaseExecMetadata(BaseSurfaceExecMetadata):
    """The Surface Phase analysis metadata."""

    remove_piston: bool
    remove_tilt_x: bool
    remove_tilt_y: bool
    remove_power: bool

    _name_formatter = {
        **BaseSurfaceExecMetadata._name_formatter,
        "remove_piston": "Remove Piston",
        "remove_tilt_x": "Remove Tilt X",
        "remove_tilt_y": "Remove Tilt Y",
        "remove_power": "Remove Power",
    }

    _title_base_levels: ClassVar[int] = 1
    _exclude_from_title: ClassVar[tuple[str]] = ("surf_info", "lens_units")


class SurfacePhaseOutput(BaseSurfaceOutput):
    """Surface phase analysis output class."""

    __zlabel = "Surface Phase"

    def __init__(self, TheResults, metadata: SurfacePhaseExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults, analysis_type=AnalysisType.SurfacePhase, metadata=metadata, *args, **kwargs
        )

    @property
    def z(self) -> DoubleArrayQuantityTy:
        """Surface phase as a 2D :class:`numpy.ndarray`."""
        return Quantity(super().z, self.units_z)

    @property
    def z_masked(self) -> DoubleArrayQuantityTy:
        """Surface phase as a 2D :class:`numpy.ndarray`."""
        return Quantity(super().z_masked, self.units_z)

    @property
    def metadata(self) -> SurfacePhaseExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def description(self) -> str:
        """A brief description of what this surface phase output represents."""
        return f"Surface phase function at Surface: {self.metadata.surf_info.label}"

    @property
    def zlabel(self) -> str:
        """Label for the z-axis."""
        return f"{self.__zlabel} [{self.units_z}]"

    @property
    def units_z(self) -> Unit:
        """Units of the computed phase error data (dimensionless)."""
        return Unit("")  # dimensionless


##### Surface Phase Cross #####
@derived_frozen_dataclass
class SurfacePhaseCrossExecMetadata(BaseCrossExecMetadata):
    """Surface Phase analysis execution metadata."""

    remove_piston: bool
    remove_tilt_x: bool
    remove_tilt_y: bool
    remove_power: bool

    _name_formatter = {
        **BaseCrossExecMetadata._name_formatter,
        "remove_piston": "Remove Piston",
        "remove_tilt_x": "Remove Tilt X",
        "remove_tilt_y": "Remove Tilt Y",
        "remove_power": "Remove Power",
    }
    _title_base_levels: ClassVar[int] = 1
    _exclude_from_title: ClassVar[tuple[str]] = ("surf_info", "lens_units")


class SurfacePhaseCrossOutput(BaseCrossOutput):
    """Surface phase cross analysis output class."""

    __ylabel = "Surface Phase"

    def __init__(self, TheResults, metadata: SurfacePhaseCrossExecMetadata, *args, **kwargs):
        """Construct the output."""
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
    def metadata(self) -> SurfacePhaseCrossExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def description(self) -> str:
        """A brief description of what this surface phase cross output represents."""
        return f"Surface phase cross at Surface: {self.metadata.surf_info.label}"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return f"{self.__ylabel} [{self.units_y}]"

    @property
    def units_y(self) -> Unit:
        """Units of the computed phase error data (dimensionless)."""
        return Unit("")  # dimensionless


##### Surface Phase Slope #####
@derived_frozen_dataclass
class SurfacePhaseSlopeExecMetadata(BaseSurfaceExecMetadata):
    """Surface phase slope analysis execution metadata."""

    _title_base_levels: ClassVar[int] = 1

    remove_piston: bool
    remove_tilt_x: bool
    remove_tilt_y: bool
    remove_power: bool

    data: str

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

    _exclude_from_title: ClassVar[tuple[str]] = ("surf_info", "lens_units")


class SurfacePhaseSlopeOutput(BaseSurfaceOutput):
    """Surface phase slope analysis output class."""

    __zlabel = "Surface Phase Slope"

    def __init__(self, TheResults, metadata: SurfacePhaseSlopeExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.SurfacePhaseSlope,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def z(self) -> DoubleArrayQuantityTy:
        """Surface phase as a 2D :class:`numpy.ndarray`."""
        return Quantity(super().z, self.units_z)

    @property
    def z_masked(self) -> DoubleArrayQuantityTy:
        """Surface phase as a 2D :class:`numpy.ndarray`."""
        return Quantity(super().z_masked, self.units_z)

    @property
    def metadata(self) -> SurfacePhaseSlopeExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def description(self) -> str:
        """A brief description of what this surface phase slope output represents."""
        return f"Surface phase slope function at Surface: {self.metadata.surf_info.label}"

    @property
    def zlabel(self) -> str:
        """Label for the z-axis."""
        return f"{self.__zlabel} [{self.units_z}]"

    @property
    def units_z(self) -> Unit:
        """Units of the computed phase slope data."""
        return Unit("") / self.metadata.lens_units


##### Surface Phase Slope Cross #####
@derived_frozen_dataclass
class SurfacePhaseSlopeCrossExecMetadata(BaseCrossExecMetadata):
    """Surface phase slope cross analysis metadata."""

    _title_base_levels: ClassVar[int] = 1

    remove_piston: bool
    remove_tilt_x: bool
    remove_tilt_y: bool
    remove_power: bool

    data: str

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

    _exclude_from_title: ClassVar[tuple[str]] = ("surf_info", "lens_units")


class SurfacePhaseSlopeCrossOutput(BaseCrossOutput):
    """Surface phase slope cross analysis output."""

    __ylabel = "Surface Phase Slope"

    def __init__(self, TheResults, metadata: SurfacePhaseSlopeCrossExecMetadata, *args, **kwargs):
        """Construct the output."""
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
    def metadata(self) -> SurfacePhaseSlopeCrossExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def description(self) -> str:
        """A brief description of what this surface phase cross output represents."""
        return f"Surface phase cross at Surface: {self.metadata.surf_info.label}"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return f"{self.__ylabel} [{self.units_y}]"

    @property
    def units_y(self) -> Unit:
        """Units of the computed phase slope data."""
        return Unit("") / self.metadata.lens_units
