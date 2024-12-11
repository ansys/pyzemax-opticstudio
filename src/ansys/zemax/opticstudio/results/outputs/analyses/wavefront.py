"""Wavefront output classes."""

from dataclasses import dataclass
from typing import Literal

import numpy as np

from .... import Unit
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field
from ....sysdata.wavelength import Wavelength
from ....utilities._error_messages import _REQUIRES_SCIPY_MSG
from ....utilities.plotting import auto_process_figure, make_scaled_colorbar, replace_with_3d_ax
from .generic import AnalysisOutput


@dataclass(frozen=True)
class _WavefrontMapExecMetadata:
    surf_name: str
    field: Field
    wave: Wavelength
    polarization: str
    ref_wave: Wavelength
    used_exit_pupil: bool
    removed_tilt: bool
    subaper_x: float
    subaper_y: float
    subaper_r: float


class WavefrontMapOutput(AnalysisOutput):
    """Analysis results class for wavefront map analysis executions."""

    __xlabel = "X-Pupil"
    __ylabel = "Y-Pupil"
    __zlabel = "Wavefront Error [waves]"

    def __init__(
        self, TheResults, metadata: _WavefrontMapExecMetadata, key: str = None, label: str = None
    ):
        """Construct the output."""
        super().__init__(TheResults, analysis_type=AnalysisType.WavefrontMap, key=key, label=label)
        self.__metadata = metadata
        self.__field_name = self.__metadata.field.name
        self.__field_x = self.__metadata.field.x
        self.__field_y = self.__metadata.field.y
        self.__wave_value = self.__metadata.wave.value
        self.__ref_wave_value = self.__metadata.ref_wave.value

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
        self.__z = np.array(Grid.Values)

    @property
    def description(self) -> str:
        """A brief description of what this wavefront map output represents."""
        rt = ""
        if self.__metadata.removed_tilt:
            rt = ", with tilt removed, "
        return f"Wavefront error function{rt} at Surface: {self.__metadata.surf_name}"

    @property
    def title(self) -> str:
        """Title of the wavefront map output."""
        title = f"""{self.description}
Wavelength: {f"{self.__wave_value:.3f~P}"}
Field: {self.__field_name}: $(x, y)$ = ({self.__field_x:.3f~P}, {self.__field_y:.3f~P})
Polarization: {self.__metadata.polarization}
Reference Wavelength: {f"{self.__ref_wave_value:.3f~P}"}"""
        sx, sy = self.__metadata.subaper_x, self.__metadata.subaper_y
        sr = self.__metadata.subaper_r
        if sx != 0 or sy != 0 or sr != 1:
            title += f"\nSub-aperture: $(S_x, S_y)$ = ({sx}, {sy}), $S_r$ = {sr}"
        return title

    @property
    def dx(self) -> float:
        """Pupil grid spacing in x-direction."""
        return self.__dx

    @property
    def dy(self) -> float:
        """Pupil grid spacing in y-direction."""
        return self.__dy

    @property
    def extent(self) -> np.ndarray[float]:
        """Extent of the pupil grid as a :class:`numpy.ndarray`.

        Effectively equivalent to: ``[xmin, xmax, ymin, ymax]``.
        """
        return np.array([self.xmin, self.xmax, self.ymin, self.ymax])

    @property
    def grid(self) -> np.ndarray[float]:
        """An alias to :attr:`.WavefrontMapOutput.mesh`."""
        return self.mesh

    @property
    def mesh(self) -> np.ndarray[float]:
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
    def x(self) -> np.ndarray[float]:
        """The x-pupil values of the grid."""
        return np.linspace(self.xmin, self.xmax, self.nx)

    @property
    def y(self) -> np.ndarray[float]:
        """The y-pupil values of the grid."""
        return np.linspace(self.ymin, self.ymax, self.ny)

    @property
    def z(self) -> np.ndarray[float]:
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
    def units_x(self) -> Unit:
        """Units of the x axis data (dimensionless)."""
        return Unit("")  # dimensionless

    @property
    def units_y(self) -> Unit:
        """Units of the y axis data (dimensionless)."""
        return Unit("")  # dimensionless

    @property
    def units_z(self) -> Unit:
        """Units of the computed wavefront error data (dimensionless)."""
        return Unit("")  # dimensionless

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

        Examples
        --------
        Run a wavefront map analysis, then construct a regular-grid interpolator on the resulting data:

        .. jupyter-execute::

            import ansys.zemax.opticstudio as zmx
            import matplotlib.pyplot as plt
            import numpy as np

            with zmx.launch_zos() as zos:
                zos.load_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")

                # Execute Wavefront Map analysis with very low sampling
                out = zos.analyses.seq.run_wavefront_map(sampling="32x32")

                fig, (ax_raw, ax_interp) = plt.subplots(ncols=2)

                fig.sca(ax_raw)
                out.plot(fig=fig, show=False)

                # Define a new coordinate grid with 8x resolution in both x and y
                X_new, Y_new = np.mgrid[
                    out.xmin : out.xmax: (out.nx * 8) * 1j,
                    out.ymin : out.ymax: (out.ny * 8) * 1j
                ]

                # Construct a regular-grid interpolator on the wavefront data...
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
        try:
            from scipy.interpolate import RegularGridInterpolator
        except ImportError:
            raise RuntimeError(_REQUIRES_SCIPY_MSG)

        return RegularGridInterpolator([self.x, self.y], self.z_masked.filled(0), **kwargs)

    @auto_process_figure()
    def plot(
        self,
        fig=None,
        title: str | bool = True,
        show: bool = True,
        plot_type: Literal["image", "surface", "contour", "contourf"] = "image",
        log: bool = False,
        cmap: str = None,
    ):
        """Plot the wavefront map output results on a single figure.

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
        import matplotlib.cm as cm
        import matplotlib.colors as _colors
        import matplotlib.pyplot as plt

        if fig is None:
            fig, ax = plt.subplots()
        else:
            if not isinstance(fig, plt.Figure):
                raise TypeError()
            ax = fig.gca()

        cmap = cm.get_cmap(cmap)
        norm = _colors.LogNorm() if log else None
        extent = self.extent
        match plot_type:
            case "image":
                surf = ax.imshow(self.z, extent=extent, origin="lower", cmap=cmap, norm=norm)
                make_scaled_colorbar(ax, surf, label=self.zlabel)
            case "surface":
                ax = replace_with_3d_ax(ax)

                X, Y = self.mesh
                Z = np.log10(self.z) if log else self.z
                surf = ax.plot_surface(X, Y, Z, cmap=cmap)
                ax.set_xlim(self.xmin, self.xmax)
                ax.set_ylim(self.ymin, self.ymax)

                if log:
                    ax.set_zlabel("log10 " + self.zlabel)
                else:
                    ax.set_zlabel(self.zlabel)
            case "contour" | "contourf":
                X, Y = self.mesh
                plotter = ax.contour if plot_type == "contour" else ax.contourf
                surf = plotter(X, Y, self.z, extent=extent, origin="lower", cmap=cmap, norm=norm)
                make_scaled_colorbar(ax, surf, label=self.zlabel)
            case _:
                raise ValueError(
                    f"Unrecognized plot_type argument '{plot_type}', expected one "
                    "of: 'image', 'surface', 'contour', 'contourf'."
                )

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        return fig, ax
