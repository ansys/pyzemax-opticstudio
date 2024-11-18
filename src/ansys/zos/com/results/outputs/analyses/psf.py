"""PSF output classes."""

from dataclasses import dataclass
from typing import Literal

import numpy as np

from .... import Quantity, Unit
from ....enums.analyses import AnalysisType
from ....env import is_jupyter
from ....sysdata.field import Field
from ....sysdata.wavelength import Wavelength
from .generic import AnalysisOutput


@dataclass(frozen=True)
class _FftPsfExecMetadata:
    surf_name: str
    field: Field
    waves: tuple[Wavelength]
    psf_type: str
    used_pol: bool
    normalized: bool


class FftPsfOutput(AnalysisOutput):
    """Analysis results class for FFT-PSF analysis executions."""

    def __init__(
        self, TheResults, metadata: _FftPsfExecMetadata, key: str = None, label: str = None
    ):
        """Construct the output."""
        super().__init__(TheResults, analysis_type=AnalysisType.FftPsf, key=key, label=label)
        self.__metadata = metadata
        self.__field_name = self.__metadata.field.name
        self.__field_x = self.__metadata.field.x
        self.__field_y = self.__metadata.field.y
        self.__wave_values = tuple(w.value for w in self.__metadata.waves)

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
        self.__z = Quantity(np.array(Grid.Values), self.units_z)

    @property
    def description(self) -> str:
        """A brief description of what this FFT PSF output represents."""
        surf = self.__metadata.surf_name
        pre = "Normalized " if self.__metadata.normalized else "Unnormalized "
        return (
            pre
            + f"{'poly' if self.is_polychromatic else 'mono'}chromatic FFT-PSF at Surface: {surf}"
        )

    @property
    def psf_type(self) -> Literal["linear", "log", "phase", "real", "imag"]:
        """Type of PSF data computed."""
        return self.__metadata.psf_type

    @property
    def is_polychromatic(self) -> bool:
        """Whether the output represents polychromatic PSF data."""
        return len(self.__metadata.waves) > 1

    @property
    def dx(self) -> Quantity:
        """Grid spacing in x-direction."""
        return self.__dx

    @property
    def dy(self) -> Quantity:
        """Grid spacing in y-direction."""
        return self.__dy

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
        return self.__nx

    @property
    def ny(self) -> int:
        """Number of elements along y-direction."""
        return self.__ny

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
        return self.__z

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
            case "linear":
                return "FFT PSF"
            case "log":
                return "log FFT PSF"
            case "real":
                return "FFT PSF Real Part"
            case "imag":
                return "FFT PSF Imaginary Part"
            case "phase":
                return f"FFT PSF Phase [{self.units_z:~P}]"

    @property
    def xmin(self) -> Quantity:
        """Smallest grid coordinate along x-axis."""
        return self.__xmin

    @property
    def xmax(self) -> Quantity:
        """Largest grid coordinate along x-axis."""
        return self.__xmax

    @property
    def ymin(self) -> Quantity:
        """Smallest grid coordinate along y-axis."""
        return self.__ymin

    @property
    def ymax(self) -> Quantity:
        """Largest grid coordinate along y-axis."""
        return self.__ymax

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

    def plot(self, fig=None, title: str | bool = None, show: bool = True, cmap: str = None):
        """Plot the FFT-PSF output results on a single figure.

        .. note ::

            See :meth:`.Output.plot` for details on the arguments `fig`, `title`, `show`; and
            on the return values.

        Parameters
        ----------
        cmap : str | :class:`matplotlib.colors.Colormap`
            Name of a colormap, or a colormap object itself.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.
        """
        import matplotlib.pyplot as plt

        if fig is None:
            fig, ax = plt.subplots()
        else:
            if not isinstance(fig, plt.Figure):
                raise TypeError()
            ax = fig.gca()

        norm = None
        surf = ax.imshow(self.z.m, extent=self.extent.m, origin="lower", cmap=cmap, norm=norm)
        plt.colorbar(surf, ax=ax, label=self.zlabel.replace("log", r"log$_{10}$"))

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        if title is None or title == True:
            title = f"""{self.description}
Type: {self.__metadata.psf_type.capitalize()}
Wavelengths: {", ".join(f"{wave:.3f~P}" for wave in self.__wave_values)}
Field: {self.__field_name}: $(x, y)$ = ({self.__field_x:.3f}, {self.__field_y:.3f})
Polarization: {"on" if self.__metadata.used_pol else "off"}"""
        if title:
            ax.set_title(title)

        if show and not is_jupyter():
            plt.show()

        return fig, ax
