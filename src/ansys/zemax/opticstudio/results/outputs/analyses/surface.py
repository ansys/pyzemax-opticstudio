"""Wavefront output classes."""

from typing import ClassVar, Literal

import numpy as np

from .... import Unit
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....sysdata.field import FieldData
from ....sysdata.wavelength import WavelengthData
from ....utilities._type_aliases import DoubleArrayTy
from ....utilities.data import derived_frozen_dataclass
from ....utilities.plotting import auto_plot_output_2D_data, auto_process_figure, get_fig_ax
from ....utilities.reqs import requires_package
from ..base import BaseExecMetadata
from .generic import AnalysisOutput


@derived_frozen_dataclass
class SurfacePhaseExecMetadata(BaseExecMetadata):
    """Surface Phase analysis execution metadata."""

    surf_info: BasicEditorRowInfo
    remove_piston: bool
    remove_tilt_x: bool
    remove_tilt_y: bool
    remove_power: bool

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "surf_info": "Surface",
        "remove_piston": "Remove Piston",
        "remove_tilt_x": "Remove Tilt X",
        "remove_tilt_y": "Remove Tilt Y",
        "remove_power": "Remove Power",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "polarization": lambda v: str(v).capitalize(),
        "remove_piston": lambda v: f"Remove Piston: {v}",
        "remove_tilt_x": lambda v: f"Remove Tilt X: {v}",
        "remove_tilt_y": lambda v: f"Remove Tilt Y: {v}",
        "remove_power": lambda v: f"Remove Power: {v}",
    }

    _exclude_from_title: ClassVar[tuple[str]] = (
        "surf_info",
        "remove_piston",
        "remove_tilt_x",
        "remove_tilt_y",
        "remove_power",
    )

class SurfacePhaseOutput(AnalysisOutput):
    """Analysis results class for surface phase analysis executions."""

    __xlabel = "X-Millimeters"
    __ylabel = "Y-Millimeters"
    __zlabel = ""

    def __init__(self, TheResults, metadata: SurfacePhaseExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(TheResults, AnalysisType.SurfacePhase, metadata, *args, **kwargs)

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
    def metadata(self) -> SurfacePhaseExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def description(self) -> str:
        """A brief description of what this surface phase output represents."""
        removed_count = 0
        rm_item_strs = []
        if any([self.metadata.remove_piston, self.metadata.remove_tilt_x, self.metadata.remove_tilt_y, self.metadata.remove_power]):
            rt_start = ", with"
            rt_end = "removed, "
        if self.metadata.remove_piston:
            rm_item_strs.append("piston")
            removed_count += 1
        if self.metadata.remove_tilt_x:
            rm_item_strs.append("tilt x")
            removed_count += 1
        if self.metadata.remove_tilt_y:
            rm_item_strs.append("tilt y")
            removed_count += 1
        if self.metadata.remove_power:
            rm_item_strs.append("remove")
            removed_count += 1

        if removed_count > 1:
            last_item = rm_item_strs.pop()
            rm_item_str = ", ".join(rm_item_strs)
            rt = f"{rt_start} {rm_item_str}, and {last_item} {rt_end}"
        elif removed_count == 1:
            rt = f"{rt_start} {rm_item_strs[0]} {rt_end}"
        else:
            rt = ""
        return f"Surface phase function{rt} at Surface: {self.metadata.surf_info.label}"
    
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
        """The surface phase data as a 2D :class:`numpy.ndarray`."""
        return self.__z

    @property
    def z_masked(self) -> np.ma.MaskedArray:
        """The surface phase data, with NaNs masked, as a :class:`numpy.ma.MaskedArray`."""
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
        """Units of the x axis data (millimeter)."""
        return Unit("mm")  # millimeter

    @property
    def units_y(self) -> Unit:
        """Units of the y axis data (millimeter)."""
        return Unit("mm")  # millimeter

    @property
    def units_z(self) -> Unit:
        """Units of the computed phase error data (dimensionless)."""
        return Unit("")  # dimensionless
    
    @requires_package("scipy", opt_group="sci-extra")
    def make_grid_interp(self, **kwargs):
        """Construct an interpolator on the surface phase map grid space.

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

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        return fig, ax