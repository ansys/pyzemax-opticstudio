"""PSF output classes."""

from dataclasses import dataclass
from typing import Literal

import numpy as np

from .... import Quantity, Unit
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field
from ....sysdata.wavelength import Wavelength
from ....utilities._error_messages import _REQUIRES_SCIPY_MSG
from ....utilities.plotting import auto_process_figure, make_scaled_colorbar, replace_with_3d_ax
from ....utilities.strings import make_flag_str
from .generic import AnalysisOutput


@dataclass(frozen=True)
class _BasePsfExecMetadata:
    field: Field
    waves: tuple[Wavelength]
    psf_type: str
    used_pol: bool
    normalized: bool


class BasePsfOutput(AnalysisOutput):
    """Base class for PSF output analysis executions."""

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: _BasePsfExecMetadata,
        key: str = None,
        label: str = None,
    ):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, key, label)
        self._metadata = metadata

        self._field_name = self._metadata.field.name
        self._field_x = self._metadata.field.x
        self._field_y = self._metadata.field.y
        self._wave_values = tuple(w.value for w in self._metadata.waves)

        assert len(self.TheResults.DataGrids) == 1
        Grid = self.TheResults.DataGrids[0]

        self._dx = Quantity(float(Grid.Dx), self.units_x)
        self._dy = Quantity(float(Grid.Dy), self.units_y)
        self._nx = int(Grid.Nx)
        self._ny = int(Grid.Ny)
        self._xmin = Quantity(float(Grid.MinX), self.units_x)
        self._xmax = self._xmin + (self.nx - 1) * self.dx
        self._ymin = Quantity(float(Grid.MinY), self.units_y)
        self._ymax = self._ymin + (self.ny - 1) * self.dy
        self._z = Quantity(np.array(Grid.Values), self.units_z)

    @property
    def title(self) -> str:
        """Title of the PSF output."""
        return f"""{self.description}
Type: {self.psf_type.capitalize()}
Wavelengths: {", ".join(f"{wave:.3f~P}" for wave in self._wave_values)}
Field: {self._field_name}: $(x, y)$ = ({self._field_x:.3f~P}, {self._field_y:.3f~P})
Polarization: {make_flag_str(self._metadata.used_pol)}"""

    @property
    def psf_type(self) -> Literal["intensity", "phase", "real", "imag"]:
        """Type of PSF data computed."""
        return self._metadata.psf_type

    @property
    def is_polychromatic(self) -> bool:
        """Whether the output represents polychromatic PSF data."""
        return len(self._metadata.waves) > 1

    @property
    def dx(self) -> Quantity:
        """Grid spacing in x-direction."""
        return self._dx

    @property
    def dy(self) -> Quantity:
        """Grid spacing in y-direction."""
        return self._dy

    @property
    def extent(self) -> Quantity:
        """Extent of the grid as a quantity-wrapped :class:`numpy.ndarray`.

        Effectively equivalent to: ``[xmin, xmax, ymin, ymax]``.
        """
        return Quantity(
            np.array([self.xmin.m, self.xmax.m, self.ymin.m, self.ymax.m]), self.units_x
        )

    @property
    def grid(self) -> Quantity:
        """An alias to :attr:`.FftPsfOutput.mesh`."""
        return self.mesh

    @property
    def mesh(self) -> Quantity:
        """A mesh-grid of the underlying grid data coordinates."""
        return Quantity(
            np.mgrid[
                self.xmin.m : self.xmax.m : self.nx * 1j, self.ymin.m : self.ymax.m : self.ny * 1j
            ],
            self.units_x,
        )

    @property
    def nx(self) -> int:
        """Number of elements along x-direction."""
        return self._nx

    @property
    def ny(self) -> int:
        """Number of elements along y-direction."""
        return self._ny

    @property
    def shape(self) -> tuple[int, int]:
        """Resolution of the grid, equivalent to ``(nx, ny)``."""
        return self.nx, self.ny

    @property
    def x(self) -> Quantity:
        """The x-position values of the grid coordinates."""
        return Quantity(np.linspace(self.xmin.m, self.xmax.m, self.nx), self.units_x)

    @property
    def y(self) -> Quantity:
        """The y-position values of the grid coordinates."""
        return Quantity(np.linspace(self.ymin.m, self.ymax.m, self.ny), self.units_y)

    @property
    def z(self) -> Quantity:
        """The PSF data as a quantity-wrapped 2D :class:`numpy.ndarray`."""
        return self._z

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return f"X position [{self.units_x:~P}]"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return f"Y position [{self.units_y:~P}]"

    @property
    def zlabel(self) -> str:
        """Label for the z-axis."""
        match self.psf_type:
            case "intensity":
                return "Relative Irradiance"
            case "real":
                return "Irradiance Real Part"
            case "imag":
                return "Irradiance Imaginary Part"
            case "phase":
                return f"PSF Phase [{self.units_z:~P}]"

    @property
    def xmin(self) -> Quantity:
        """Smallest grid coordinate along x-axis."""
        return self._xmin

    @property
    def xmax(self) -> Quantity:
        """Largest grid coordinate along x-axis."""
        return self._xmax

    @property
    def ymin(self) -> Quantity:
        """Smallest grid coordinate along y-axis."""
        return self._ymin

    @property
    def ymax(self) -> Quantity:
        """Largest grid coordinate along y-axis."""
        return self._ymax

    @property
    def units_x(self) -> Unit:
        """Units of the x coordinate data."""
        return Unit("um")

    @property
    def units_y(self) -> Unit:
        """Units of the y coordinate data."""
        return Unit("um")

    @property
    def units_z(self) -> Unit:
        """Units of the computed PSF data."""
        match self.psf_type:
            case "phase":
                return Unit("degrees")
            case _:
                return Unit("")  # dimensionless

    def make_grid_interp(self, **kwargs):
        """Construct an interpolator on the PSF grid space.

        Parameters
        ----------
        kwargs : Keyword Arguments
            Optional arguments to forward to :class:`scipy.interpolate.RegularGridInterpolator`.

        Returns
        -------
        interp : :class:`scipy.interpolate.RegularGridInterpolator`
            The grid interpolator object constructed from the PSF data.
        """
        try:
            from scipy.interpolate import RegularGridInterpolator
        except ImportError:
            raise RuntimeError(_REQUIRES_SCIPY_MSG)

        return RegularGridInterpolator([self.x.m, self.y.m], self.z.m, **kwargs)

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
        """Plot the PSF output results on a single figure.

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
        extent = self.extent.m
        match plot_type:
            case "image":
                surf = ax.imshow(self.z.m, extent=extent, origin="lower", cmap=cmap, norm=norm)
                make_scaled_colorbar(ax, surf, label=self.zlabel)
            case "surface":
                ax = replace_with_3d_ax(ax)

                X, Y = self.mesh.m
                Z = np.log10(self.z.m) if log else self.z.m
                surf = ax.plot_surface(X, Y, Z, cmap=cmap)
                ax.set_xlim(self.xmin.m, self.xmax.m)
                ax.set_ylim(self.ymin.m, self.ymax.m)

                if log:
                    ax.set_zlabel("log10 " + self.zlabel)
                else:
                    ax.set_zlabel(self.zlabel)
            case "contour" | "contourf":
                X, Y = self.mesh.m
                plotter = ax.contour if plot_type == "contour" else ax.contourf
                surf = plotter(X, Y, self.z.m, extent=extent, origin="lower", cmap=cmap, norm=norm)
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


##### FFT-PSF #####


@dataclass(frozen=True)
class _FftPsfExecMetadata(_BasePsfExecMetadata):
    surf_name: str


class FftPsfOutput(BasePsfOutput):
    """Analysis results class for FFT-PSF analysis executions."""

    def __init__(
        self, TheResults, metadata: _FftPsfExecMetadata, key: str = None, label: str = None
    ):
        """Construct the output."""
        super().__init__(
            TheResults, analysis_type=AnalysisType.FftPsf, metadata=metadata, key=key, label=label
        )
        self._metadata: _FftPsfExecMetadata = self._metadata

    @property
    def description(self) -> str:
        """A brief description of what this FFT PSF output represents."""
        surf = self._metadata.surf_name
        pre = "Normalized " if self._metadata.normalized else "Unnormalized "
        return (
            pre
            + f"{'poly' if self.is_polychromatic else 'mono'}chromatic FFT-PSF at Surface: {surf}"
        )

    def make_grid_interp(self, **kwargs):
        """Construct an interpolator on the PSF grid space.

        Parameters
        ----------
        kwargs : Keyword Arguments
            Optional arguments to forward to :class:`scipy.interpolate.RegularGridInterpolator`.

        Returns
        -------
        interp : :class:`scipy.interpolate.RegularGridInterpolator`
            The grid interpolator object constructed from the PSF data.

        Examples
        --------
        Run a FFT-PSF analysis on the widest angle field of a lens system, then construct
        a regular-grid interpolator on the resulting data:

        .. jupyter-execute::

            import ansys.zemax.opticstudio as zmx
            import matplotlib.pyplot as plt
            import numpy as np

            with zmx.launch_zos() as zos:
                zos.load_sample("Sequential/Objectives/Wide angle lens 210 degree field.zmx")
                opsys: zmx.typing.SeqSystem = zos.primary_system

                # Execute FFT-PSF analysis for widest angle field
                out = opsys.analyses.run_fft_psf(field=opsys.system_data.fields.maximum_mag)

                fig, (ax_raw, ax_interp) = plt.subplots(ncols=2)

                fig.sca(ax_raw)
                out.plot(fig=fig, show=False)

                # Define a new coordinate grid with 2x resolution in both x and y
                X_new, Y_new = np.mgrid[
                    out.xmin.m : out.xmax.m: (out.nx * 2) * 1j,
                    out.ymin.m : out.ymax.m: (out.ny * 2) * 1j
                ]

                # Construct a regular-grid interpolator on the PSF data...
                interp = out.make_grid_interp()

                # ... and evaluate this interpolator at the new grid points
                Z_new = interp((X_new, Y_new), method="cubic")

                surf = ax_interp.imshow(Z_new, extent=out.extent.m, origin="lower")
                zmx.utilities.plotting.make_scaled_colorbar(
                    ax_interp, surf, label=out.zlabel + " (interpolated)"
                )

                ax_interp.set_xlabel(out.xlabel)
                ax_interp.set_ylabel(out.ylabel)
                ax_interp.set_title("FFT-PSF Cubic-Interpolated")

                fig.set_size_inches(1.5 * fig.get_size_inches())
                fig.tight_layout()
                fig.subplots_adjust(left=0.15, wspace=0.5)
        """
        return super().make_grid_interp()


##### Huygens PSF #####


@dataclass(frozen=True)
class _HuygensPsfExecMetadata(_BasePsfExecMetadata):
    pass


class HuygensPsfOutput(BasePsfOutput):
    """Analysis results class for Huygens PSF analysis executions."""

    def __init__(
        self, TheResults, metadata: _HuygensPsfExecMetadata, key: str = None, label: str = None
    ):
        """Construct the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.HuygensPsf,
            metadata=metadata,
            key=key,
            label=label,
        )
        self._metadata: _HuygensPsfExecMetadata = self._metadata

    @property
    def description(self) -> str:
        """A brief description of what this FFT PSF output represents."""
        pre = "Normalized " if self._metadata.normalized else "Unnormalized "
        return pre + f"{'poly' if self.is_polychromatic else 'mono'}chromatic Diffraction PSF"
