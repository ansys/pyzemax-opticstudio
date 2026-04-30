"""PSF output classes."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Literal, Optional, Union, cast, overload

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity, Unit
from ...._typing import TypeVar
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....sysdata.field import FieldData
from ....sysdata.wavelength import WavelengthData
from ....utilities._type_aliases import DoubleArrayQuantityTy, RealQuantityTy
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
class BasePsfExecMetadata(BaseExecMetadata):
    """Base metadata for PSF analysis executions."""

    field: dict[str, FieldData]
    waves: dict[str, WavelengthData]
    psf_type: Literal["intensity", "phase", "real", "imag"]
    used_pol: bool
    normalized: bool

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "waves": "Wavelengths",
        "psf_type": "Type",
        "used_pol": "Polarization",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "psf_type": lambda v: v.capitalize(),
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("normalized",)


T_PsfExecMetaData = TypeVar("T_PsfExecMetaData", bound=BasePsfExecMetadata, default=BasePsfExecMetadata)


class BasePsfOutput(AnalysisOutput[T_PsfExecMetaData]):
    """Base class for PSF output analysis executions."""

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: T_PsfExecMetaData,
        *args,
        **kwargs,
    ):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)

        assert len(self.TheResults.DataGrids) == 1
        Grid = self.TheResults.DataGrids[0]

        self._dx: RealQuantityTy = Quantity(float(Grid.Dx), self.units_x)
        self._dy: RealQuantityTy = Quantity(float(Grid.Dy), self.units_y)
        self._nx: int = int(Grid.Nx)
        self._ny: int = int(Grid.Ny)
        self._xmin: RealQuantityTy = Quantity(float(Grid.MinX), self.units_x)
        self._xmax: RealQuantityTy = cast(RealQuantityTy, self._xmin + (self.nx - 1) * self.dx)
        self._ymin: RealQuantityTy = Quantity(float(Grid.MinY), self.units_y)
        self._ymax: RealQuantityTy = cast(RealQuantityTy, self._ymin + (self.ny - 1) * self.dy)
        self._z: DoubleArrayQuantityTy = Quantity(np.array(Grid.Values), self.units_z)

    @property
    def is_polychromatic(self) -> bool:
        """Whether the output represents polychromatic PSF data."""
        return len(self.metadata.waves) > 1

    @property
    def dx(self) -> RealQuantityTy:
        """Grid spacing in x-direction."""
        return self._dx

    @property
    def dy(self) -> RealQuantityTy:
        """Grid spacing in y-direction."""
        return self._dy

    @property
    def extent(self) -> DoubleArrayQuantityTy:
        """Extent of the grid as a quantity-wrapped :class:`numpy.ndarray`.

        Effectively equivalent to: ``[xmin, xmax, ymin, ymax]``.
        """
        return Quantity(np.array([self.xmin.m, self.xmax.m, self.ymin.m, self.ymax.m]), self.units_x)

    @property
    def grid(self) -> DoubleArrayQuantityTy:
        """An alias to :attr:`.FftPsfOutput.mesh`."""
        return self.mesh

    @property
    def mesh(self) -> DoubleArrayQuantityTy:
        """A mesh-grid of the underlying grid data coordinates."""
        return Quantity(
            np.mgrid[self.xmin.m : self.xmax.m : self.nx * 1j, self.ymin.m : self.ymax.m : self.ny * 1j],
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
    def x(self) -> DoubleArrayQuantityTy:
        """The x-position values of the grid coordinates."""
        return Quantity(np.linspace(self.xmin.m, self.xmax.m, self.nx), self.units_x)

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """The y-position values of the grid coordinates."""
        return Quantity(np.linspace(self.ymin.m, self.ymax.m, self.ny), self.units_y)

    @property
    def z(self) -> DoubleArrayQuantityTy:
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
        match self.metadata.psf_type:
            case "intensity":
                return "Relative Irradiance"
            case "real":
                return "Irradiance Real Part"
            case "imag":
                return "Irradiance Imaginary Part"
            case "phase":
                return f"PSF Phase [{self.units_z:~P}]"

    @property
    def xmin(self) -> RealQuantityTy:
        """Smallest grid coordinate along x-axis."""
        return self._xmin

    @property
    def xmax(self) -> RealQuantityTy:
        """Largest grid coordinate along x-axis."""
        return self._xmax

    @property
    def ymin(self) -> RealQuantityTy:
        """Smallest grid coordinate along y-axis."""
        return self._ymin

    @property
    def ymax(self) -> RealQuantityTy:
        """Largest grid coordinate along y-axis."""
        return self._ymax

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x coordinate data."""
        return Unit("um")

    @property
    def units_y(self) -> PlainUnit:
        """Units of the y coordinate data."""
        return Unit("um")

    @property
    def units_z(self) -> PlainUnit:
        """Units of the computed PSF data."""
        match self.metadata.psf_type:
            case "phase":
                return Unit("degrees")
            case _:
                return Unit("")  # dimensionless

    @requires_package("scipy", opt_group="sci-extra")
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
        from scipy.interpolate import RegularGridInterpolator

        return RegularGridInterpolator([self.x.m, self.y.m], self.z.m, **kwargs)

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
        """Plot the PSF output results on a single figure.

        Parameters
        ----------
        fig : :class:`matplotlib.Figure` | None
            A pre-existing figure to plot the results onto. The current axis of this figure will
            be used.

            Default: None, such that a new figure is created.

        header : str | bool
            A custom Figure super-title, or flag indicating whether to use default header.

            Default: True, such that the default header is used.

        title : str | bool
            A custom Axes title string, or flag indicating whether to use default title.

            Default: True, such that the default title is used.

        show : bool
            Whether to display the resulting figure. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots will automatically
            be shown anyway after the execution of a cell.

            Default: True

        plot_type : Literal["image", "surface", "contour", "contourf"]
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
        fig : :class:`matplotlib.Figure`
            The figure object.

        ax : :class:`matplotlib.Axes` | :class:`mpl_toolkits.mplot3d.Axes3D`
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
        off_screen: bool = False,
        show: bool = True,
        jupyter_backend: Optional["JupyterBackendOptions"] = None,
        **kwargs,
    ) -> "Plotter":
        """Plot the PSF results as a 3D surface using PyVista.

        Parameters
        ----------
        plotter : :class:`pyvista.Plotter` | None
            An existing PyVista plotter to add the mesh to. If ``None``, a new plotter
            will be created.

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

        off_screen : bool
            Whether to create the plotter in off-screen mode.

            Default: False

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


##### FFT-PSF #####


@dataclass(frozen=True, eq=False)
class FftPsfExecMetadata(BasePsfExecMetadata):
    """FFT-PSF analysis execution metadata."""

    surf_info: BasicEditorRowInfo

    _name_formatter = {
        **BasePsfExecMetadata._name_formatter,
        "surf_info": "Surface",
    }

    _exclude_from_title = (
        *BasePsfExecMetadata._exclude_from_title,
        "surf_info",
    )

    _title_base_levels: ClassVar[int] = 1


class FftPsfOutput(BasePsfOutput[FftPsfExecMetadata]):
    """Analysis results class for FFT-PSF analysis executions."""

    def __init__(self, TheResults, metadata: FftPsfExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.FftPsf,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this FFT PSF output represents."""
        surf = self.metadata.surf_info.label
        pre = "Normalized " if self.metadata.normalized else "Unnormalized "
        return pre + f"{'poly' if self.is_polychromatic else 'mono'}chromatic FFT-PSF at Surface: {surf}"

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
        return super().make_grid_interp(**kwargs)


##### Huygens PSF #####


@dataclass(frozen=True, eq=False)
class HuygensPsfExecMetadata(BasePsfExecMetadata):
    """Huygens PSF analysis execution metadata."""

    _title_base_levels: ClassVar[int] = 1


class HuygensPsfOutput(BasePsfOutput[HuygensPsfExecMetadata]):
    """Analysis results class for Huygens PSF analysis executions."""

    def __init__(self, TheResults, metadata: HuygensPsfExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.HuygensPsf,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this FFT PSF output represents."""
        pre = "Normalized " if self.metadata.normalized else "Unnormalized "
        return pre + f"{'poly' if self.is_polychromatic else 'mono'}chromatic Diffraction PSF"
