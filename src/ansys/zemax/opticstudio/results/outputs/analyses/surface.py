"""Surface output classes."""

from typing import ClassVar, Literal

import numpy as np

from .... import Unit
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....utilities._type_aliases import DoubleArrayTy
from ....utilities.data import derived_frozen_dataclass
from ....utilities.plotting import auto_plot_output_2D_data, auto_process_figure, get_fig_ax
from ....utilities.reqs import requires_package
from ..base import BaseExecMetadata
from .generic import AnalysisOutput


@derived_frozen_dataclass
class BaseSurfaceExecMetadata(BaseExecMetadata):
    surf_info: BasicEditorRowInfo
    lens_units: Unit

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "surf_info": "Surface",
        "lens_units": "Lens Units",
    }


@derived_frozen_dataclass
class BaseCrossExecMetadata(BaseSurfaceExecMetadata):
    angle: float

    _name_formatter = {
        **BaseSurfaceExecMetadata._name_formatter,
        "angle": "Angle",
    }


@derived_frozen_dataclass
class BasePhaseExecMetadata(BaseExecMetadata):
    remove_piston: bool
    remove_tilt_x: bool
    remove_tilt_y: bool
    remove_power: bool

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "remove_piston": "Remove Piston",
        "remove_tilt_x": "Remove Tilt X",
        "remove_tilt_y": "Remove Tilt Y",
        "remove_power": "Remove Power",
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
    def extent(self) -> DoubleArrayTy:
        """Extent of the surface grid as a :class:`numpy.ndarray`.

        Effectively equivalent to: ``[xmin, xmax, ymin, ymax]``.
        """
        return np.array([self.xmin, self.xmax, self.ymin, self.ymax])

    @property
    def grid(self) -> DoubleArrayTy:
        """An alias to :attr:`.SurfacePhase.mesh`."""
        return self.mesh

    @property
    def mesh(self) -> DoubleArrayTy:
        """A mesh-grid of the underlying surface grid data coordinates."""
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
        """Resolution of the surface grid, equivalent to ``(nx, ny)``."""
        return self.nx, self.ny

    @property
    def x(self) -> DoubleArrayTy:
        """The x values of the grid."""
        return np.linspace(self.xmin, self.xmax, self.nx)

    @property
    def y(self) -> DoubleArrayTy:
        """The y values of the grid."""
        return np.linspace(self.ymin, self.ymax, self.ny)

    @property
    def z(self) -> DoubleArrayTy:
        """The surface data as a 2D :class:`numpy.ndarray`."""
        return self.__z

    @property
    def z_masked(self) -> np.ma.MaskedArray:
        """The surface data, with NaNs masked, as a :class:`numpy.ma.MaskedArray`."""
        return np.ma.masked_invalid(self.z)

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        unit = str(self.metadata.lens_units).capitalize() + "s"
        return f"{self.__xlabel}-{unit}"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        unit = str(self.metadata.lens_units).capitalize() + "s"
        return f"{self.__ylabel}-{unit}"

    @property
    def xmin(self) -> float:
        """Smallest surface grid coordinate along x-axis."""
        return self.__xmin

    @property
    def xmax(self) -> float:
        """Largest surface grid coordinate along x-axis."""
        return self.__xmax

    @property
    def ymin(self) -> float:
        """Smallest surface grid coordinate along y-axis."""
        return self.__ymin

    @property
    def ymax(self) -> float:
        """Largest surface grid coordinate along y-axis."""
        return self.__ymax

    @property
    def units_x(self) -> Unit:
        """Units of the x axis data."""
        return self.metadata.lens_units

    @property
    def units_y(self) -> Unit:
        """Units of the y axis data"""
        return self.metadata.lens_units

    @property
    def units_z(self) -> Unit:
        """Units of the computed phase error data (dimensionless)."""
        return self.metadata.lens_units  # dimensionless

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
                zos.load_sample("Sequential/Diffractive components/Achromatic singlet.zmx")

                # Execute Surface Phase analysis with very low sampling
                out = zos.analyses.seq.run_surface_phase(sampling="33x33")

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

                # Ensure any data outside of the pupil remain as NaNs
                Z_new[X_new**2 + Y_new**2 > 1.0] = np.nan

                surf = ax_interp.imshow(Z_new, extent=out.extent, origin="lower")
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

        if title:
            title = self.title
        if title:
            ax.set_title(title)

        return fig, ax


class BaseCrossOutput(AnalysisOutput):
    pass


##### Surface Phase #####
@derived_frozen_dataclass
class SurfacePhaseExecMetadata(BaseSurfaceExecMetadata, BasePhaseExecMetadata):

    _title_base_levels: ClassVar[int] = 1

    _name_formatter = {
        **BaseSurfaceExecMetadata._name_formatter,
        **BasePhaseExecMetadata._name_formatter,
    }

    _exclude_from_title: ClassVar[tuple[str]] = ("surf_info", "lens_units")


class SurfacePhaseOutput(BaseSurfaceOutput):
    __zlabel = "Surface Phase"

    def __init__(self, TheResults, metadata: SurfacePhaseExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults, analysis_type=AnalysisType.SurfacePhase, metadata=metadata, *args, **kwargs
        )

    @property
    def z(self) -> DoubleArrayTy:
        """The surface phase as a 2D :class:`numpy.ndarray`."""
        return super().z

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
        return self.__zlabel

    @property
    def units_z(self) -> Unit:
        """Units of the computed phase error data (dimensionless)."""
        return Unit("")  # dimensionless


##### Surface Phase Cross #####
@derived_frozen_dataclass
class SurfacePhaseCrossExecMetadata(BaseCrossExecMetadata, BasePhaseExecMetadata):
    """Surface Phase analysis execution metadata."""

    _name_formatter = {
        **BaseCrossExecMetadata._name_formatter,
        **BasePhaseExecMetadata._name_formatter,
    }

    _exclude_from_title: ClassVar[tuple[str]] = ("surf_info", "lens_units")


##### Surface Phase Slope #####


@derived_frozen_dataclass
class SurfacePhaseSlopeExecMetadata(BaseSurfaceExecMetadata, BasePhaseExecMetadata):
    _title_base_levels: ClassVar[int] = 1

    data: str

    _name_formatter = {
        **BaseSurfaceExecMetadata._name_formatter,
        **BasePhaseExecMetadata._name_formatter,
        "data": "Data",
    }

    _value_formatter = {
        **BasePhaseExecMetadata._value_formatter,
        "data": lambda v: v.capitalize(),
    }


class SurfacePhaseSlopeOutput(BaseSurfaceOutput):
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
    def z(self) -> DoubleArrayTy:
        """The surface phase slope as a 2D :class:`numpy.ndarray`."""
        return super().z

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
        return self.__zlabel

    @property
    def units_z(self) -> Unit:
        """Units of the computed phase slope data."""
        return Unit("") / self.metadata.lens_units
