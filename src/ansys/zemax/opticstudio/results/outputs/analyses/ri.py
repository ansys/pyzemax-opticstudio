"""Relative Illumination output classes."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Literal, Optional, TypeVar, overload

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity, Unit
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....sysdata.field import FieldData
from ....sysdata.wavelength import WavelengthData
from ....utilities._type_aliases import DoubleArrayTy, DoubleArrayQuantityTy, RealQuantityTy, StructArrayQuantityTy
from ....utilities.plotting import (
    auto_plot_output_2D_data,
    auto_plot_pv_mesh_data,
    auto_process_figure,
    auto_process_plotter,
    get_fig_ax,
    has_dark_background,
)
from ....utilities.reqs import requires_package
from ....utilities.units import to_quantity
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure
    from mpl_toolkits.mplot3d import Axes3D
    from pyvista import Plotter


@dataclass(frozen=True, eq=False)
class RelativeIlluminationExecMetadata(BaseExecMetadata):
    """Relative illumination analysis execution metadata."""

    wave: dict[str, WavelengthData]
    scan_type: Literal["+y", "+x", "-y", "-x", "+Elevation", "-Elevation", "+Azimuth", "-Azimuth"]
    ray_density: int
    field_density: int
    used_pol: bool
    log_scale: bool
    remove_vignetting: bool
    field_units: PlainUnit
    max_field_x: RealQuantityTy
    max_field_y: RealQuantityTy
    field_normalization_type: Literal["radial", "rectangular"]

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "wave": "Wavelength",
        "scan_type": "Scan Type",
        "ray_density": "Ray Density",
        "field_density": "Field Density",
        "used_pol": "Polarization",
        "log_scale": "Log Scale",
        "remove_vignetting": "Remove Vignetting Factor",
        "field_units": "Field Units",
        "max_field_x": "Max Field X",
        "max_field_y": "Max Field Y",
        "field_normalization_type": "Field Normalization Type",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "scan_type": lambda v: str(v).replace("elevation", "Elevation").replace("azimuth", "Azimuth"),
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "field_units",
        "max_field_x",
        "max_field_y",
        "field_normalization_type",
    )

T_RelativeIlluminationMetadata = TypeVar(
    "T_RelativeIlluminationMetadata", 
    bound=RelativeIlluminationExecMetadata, 
    default=RelativeIlluminationExecMetadata,
)

class RelativeIlluminationOutput(AnalysisOutput[RelativeIlluminationExecMetadata]):
    __ylabel = "Relative Illumination"

    def __init__(self, TheResult, metadata: RelativeIlluminationExecMetadata, *args, **kwargs):
        super().__init__(TheResult, analysis_type=AnalysisType.RelativeIllumination, metadata=metadata, *args, **kwargs)

        self._x: DoubleArrayQuantityTy = Quantity(np.array(self.TheResults.DataSeries[0].XData.Data), self.units_x)
        self._y: DoubleArrayQuantityTy = Quantity(np.array(self.TheResults.DataSeries[0].YData.Data), self.units_y)

    @property
    def labels(self) -> list[str]:
        """A list of labels for each result series."""
        own_label = f" [{self.name}]" if self.name else ""
        return [self.ylabel + own_label]
    
    @property
    def description(self) -> str:
        """A brief description of what this surface sag output represents."""
        wav = f"Wave: {self.metadata.wave}"
        scan_type = f"Scan Type: {self.metadata.scan_type}"

        res = "\n".join((wav, scan_type))
        return res

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The field values."""
        res = self._x.m
        if self.metadata.field_normalization_type == "radial":
            max_field = (self.metadata.max_field_x.m**2 + self.metadata.max_field_y.m**2) ** 0.5
            res = self._x.m * max_field
        elif self.metadata.field_normalization_type == "rectangular":
            if self.metadata.scan_type in ("+x", "-x", "+Azimuth", "-Azimuth"):
                res = self._x.m * self.metadata.max_field_x.m
            elif self.metadata.scan_type in ("+y", "-y", "+Elevation", "-Elevation"):
                res = self._x.m * self.metadata.max_field_y.m
        else:
            raise ValueError(f"Invalid field normalization type: '{self.metadata.field_normalization_type}'")
        return to_quantity(res, self.units_x)
    
    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        scan_type = self.metadata.scan_type
        if scan_type in ("+x", "-x"):
            res = "X Field"
        elif scan_type in ("+y", "-y"):
            res = "Y Field"
        elif scan_type in ("+Elevation", "-Elevation"):
            res = "Elevation"
        elif scan_type in ("+Azimuth", "-Azimuth"):
            res = "Azimuth"
        else:
            raise ValueError(f"Invalid scan type: '{self.metadata.scan_type}'")
        return f"{res} [{self.units_x}]"
    
    @property
    def y(self) -> StructArrayQuantityTy:
        """The relative illumination values as a structured :class:`numpy.ndarray`."""
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x (field) data."""
        return self.metadata.field_units

    @property
    def units_y(self) -> PlainUnit:
        """Units of the y (Relative Illumination) data."""
        return PlainUnit("")
    
    def _pre_cycle_or_scan_plot_hook(self, param_name: str):
        fig, ax = get_fig_ax()
        ax = fig.gca()

        # Specify inf zorder to ensure the vertical line is plotted above any data points
        ax.axvline(0, color="w" if has_dark_background() else "k", linestyle="--", zorder=np.inf)
        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        return fig

    def __cycle_or_scan_plot_hook_base(self, fig: "Figure", color: tuple[float, float, float, float]):
        ax = fig.gca()
        ax.plot(self.x.m, self.y.m, color=color)

    def _cycle_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamCycleSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def _scan_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamScanSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        cmap: str | None = None,
        tight_autoscale: bool = True,
        **_,
    ) -> tuple["Figure", "Axes"]:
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
        from matplotlib.axes import Axes

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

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