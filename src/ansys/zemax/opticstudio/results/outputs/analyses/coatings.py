"""Coating RTA analysis output classes."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional, Union

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity, Unit
from ...._typing import TypeVar
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....sysdata.wavelength import WavelengthData
from ....utilities._type_aliases import (
    DoubleArrayQuantityTy,
    DoubleOrStructArrayQuantityTy,
    StructArrayQuantityTy,
)
from ....utilities.plotting import auto_process_figure, get_fig_ax
from ....utilities.reqs import requires_package
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure


@dataclass(frozen=True, eq=False)
class SEQRTAAngleExecMetadata(BaseExecMetadata):
    """Metadata for RTAAngle analysis in SEQ mode."""

    surf_info: BasicEditorRowInfo
    wave: WavelengthData

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "surf_info": "Surface",
        "wave": "Wavelength",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "surf_info": lambda surf_info: surf_info.number,
    }


T_SEQRTAAngleExecMetadata = TypeVar(
    "T_SEQRTAAngleExecMetadata", bound=SEQRTAAngleExecMetadata, default=SEQRTAAngleExecMetadata
)


@dataclass(frozen=True, eq=False)
class SEQRTAWavelengthExecMetadata(BaseExecMetadata):
    """Metadata for RTAWavelength analysis in SEQ mode."""

    surf_info: BasicEditorRowInfo
    angle: float

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "surf_info": "Surface",
        "angle": "Angle",
    }


T_SEQRTAWavelengthExecMetadata = TypeVar(
    "T_SEQRTAWavelengthExecMetadata", bound=SEQRTAWavelengthExecMetadata, default=SEQRTAWavelengthExecMetadata
)


@dataclass(frozen=True, eq=False)
class NSCRTAAngleExecMetadata(BaseExecMetadata):
    """Metadata for RTAAngle analysis in NSC mode."""

    object_id: int
    face_id: int
    wave: WavelengthData

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "object_id": "Object",
        "face_id": "Face",
        "wave": "Wavelength",
    }


T_NSCRTAAngleExecMetadata = TypeVar(
    "T_NSCRTAAngleExecMetadata", bound=NSCRTAAngleExecMetadata, default=NSCRTAAngleExecMetadata
)


@dataclass(frozen=True, eq=False)
class NSCRTAWavelengthExecMetadata(BaseExecMetadata):
    """Metadata for RTAWavelength analysis in NSC mode."""

    object_id: int
    face_id: int
    angle: float

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "object_id": "Object",
        "face_id": "Face",
        "angle": "Angle",
    }


T_NSCRTAWavelengthExecMetadata = TypeVar(
    "T_NSCRTAWavelengthExecMetadata", bound=NSCRTAWavelengthExecMetadata, default=NSCRTAWavelengthExecMetadata
)

T_BaseExecMetadata = TypeVar(
    "T_BaseExecMetadata",
    bound=Union[
        SEQRTAAngleExecMetadata,
        SEQRTAWavelengthExecMetadata,
        NSCRTAAngleExecMetadata,
        NSCRTAWavelengthExecMetadata,
    ],
    default=Union[
        SEQRTAAngleExecMetadata,
        SEQRTAWavelengthExecMetadata,
        NSCRTAAngleExecMetadata,
        NSCRTAWavelengthExecMetadata,
    ],
)


class BaseRTAOutput(AnalysisOutput[T_BaseExecMetadata]):
    """Base class for RTA analysis outputs."""

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: T_BaseExecMetadata,
        *args,
        **kwargs,
    ):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)

        dtypes = [("s", float), ("p", float), ("avg", float)]

        series = self.TheResults.DataSeries[0]
        self._x: DoubleArrayQuantityTy = Quantity(np.array(series.XData.Data), self.units_x)
        num_points = self._x.m.size
        y = np.zeros(num_points, dtype=dtypes)

        assert np.allclose(self._x.m, np.array(series.XData.Data))
        assert series.YData.Rows == num_points
        assert series.YData.Cols == 3

        ydata = np.array(series.YData.Data)
        y["s"][:] = ydata[:, 0]
        y["p"][:] = ydata[:, 1]
        y["avg"][:] = ydata[:, 2]

        self._y: StructArrayQuantityTy = Quantity(y, self.units_y)

    def __getitem__(self, key: str) -> DoubleOrStructArrayQuantityTy:
        """Get the data series corresponding to the specified key."""
        if key is None:
            raise ValueError(
                "Key cannot be None. This likely indicates that you used "
                "the 'get_field' method with an invalid input."
            )

        if not isinstance(key, str):
            raise TypeError("Expected key to be a string.")

        y = self.y

        if key in self.keys():
            return y[key]  # pyright: ignore[reportIndexIssue]

        if key.casefold() == "s" or key.casefold() == "s_pol":
            return self.s_pol
        if key.casefold() == "p" or key.casefold() == "p_pol":
            return self.p_pol
        if key.casefold() == "avg" or key.casefold() == "avg_pol":
            return self.avg_pol

        raise KeyError(f"Invalid key string: '{key}'")

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The spatial frequency values."""
        return self._x.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def y(self) -> StructArrayQuantityTy:
        """The Modulus of the OFT (MTF) values as a structured :class:`numpy.ndarray`."""
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def s_pol(self) -> DoubleOrStructArrayQuantityTy:
        """S-polarization data."""
        return Quantity(self.y.m["s"], self.units_y)

    @property
    def p_pol(self) -> DoubleOrStructArrayQuantityTy:
        """P-polarization data."""
        return Quantity(self.y.m["p"], self.units_y)

    @property
    def avg_pol(self) -> DoubleOrStructArrayQuantityTy:
        """Average polarization data."""
        return Quantity(self.y.m["avg"], self.units_y)

    @property
    def units_x(self) -> PlainUnit:
        """The units of the x-axis data."""
        return Unit("degrees")

    @property
    def units_y(self) -> PlainUnit:
        """The units of the y-axis data."""
        return Unit("")

    def get(self, key: str) -> DoubleOrStructArrayQuantityTy | None:
        """Get the data series corresponding to the specified key, or None if not found."""
        try:
            return self[key]
        except KeyError:
            return None

    def keys(self) -> tuple[str, ...]:
        """Retrieve the entry names of the structured array :attr:`.BaseSEQRTAAngleOutput.y`."""
        return self._y.m.dtype.names or ()

    @requires_package("scipy", opt_group="sci-extra")
    def make_spline(self, key: str, **kwargs):
        """Create a spline interpolation for the specified key.

        Parameters
        ----------
        key : str
            The key corresponding to the data series to interpolate.

        Returns
        -------
        spl : BSpline
            The resulting B-spline object.
        """
        from scipy.interpolate import BSpline, make_interp_spline

        spl: BSpline = make_interp_spline(self._x.m, self[key].m, axis=0, **kwargs)
        return spl

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        logx: bool = False,
        logy: bool = False,
        cmap: Optional[Union[str, "Colormap"]] = None,
        tight_autoscale: bool = True,
        **_,
    ) -> tuple["Figure", "Axes"]:
        """Plot the Through Focus MTF output results on a single figure.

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

        logx : bool
            Whether to use a log-scale on the x-axis.

            Default: False

        logy : bool
            Whether to use a log-scale on the y-axis.

            Default: False

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself. This will be sampled from
            to plot the individual wavelength data traces.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        tight_autoscale : bool
            See the `tight` argument in :meth:`matplotlib.Axes.autoscale`.

            Default: True

        Returns
        -------
        fig : :class:`matplotlib.Figure`
            The figure object.

        ax : :class:`matplotlib.Axes`
            The corresponding axes object(s).
        """
        from matplotlib.axes import Axes
        from matplotlib.lines import Line2D
        import matplotlib.pyplot as plt

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        plot_func = ax.plot
        if logx and logy:
            plot_func = ax.loglog
        elif logx:
            plot_func = ax.semilogx
        elif logy:
            plot_func = ax.semilogy

        cmap_ = plt.get_cmap(cmap, len(self.keys()))
        colors = []
        colors.extend([cmap_(i) for i in range(cmap_.N)])

        legend_elements = []

        for key, color in zip(self.keys(), colors):
            if key.casefold() == "s" or key.casefold() == "s_pol":
                label = "S Polarization"
                legend_elements.append(Line2D([0], [0], color=color, ls="-", label=label))
            elif key.casefold() == "p" or key.casefold() == "p_pol":
                label = "P Polarization"
                legend_elements.append(Line2D([0], [0], color=color, ls="-", label=label))
            elif key.casefold() == "avg" or key.casefold() == "avg_pol":
                label = "Average Polarization"
                legend_elements.append(Line2D([0], [0], color=color, ls="-", label=label))
            else:
                label = key

            plot_func(self._x.m, self._y.m[key], color=color, ls="-", label=label)

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        ax.legend(handles=legend_elements)

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        ax.autoscale(enable=True, tight=tight_autoscale)
        if not logx and not logy:
            ax.set_ylim(ymax=1, ymin=0)

        return fig, ax


T_RTAAngleExecMetadata = TypeVar(
    "T_RTAAngleExecMetadata",
    bound=Union[
        SEQRTAAngleExecMetadata,
        NSCRTAAngleExecMetadata,
    ],
    default=Union[
        SEQRTAAngleExecMetadata,
        NSCRTAAngleExecMetadata,
    ],
)

T_RTAWavelengthExecMetadata = TypeVar(
    "T_RTAWavelengthExecMetadata",
    bound=Union[
        SEQRTAWavelengthExecMetadata,
        NSCRTAWavelengthExecMetadata,
    ],
    default=Union[
        SEQRTAWavelengthExecMetadata,
        NSCRTAWavelengthExecMetadata,
    ],
)


class BaseRTAAngleOutput(BaseRTAOutput[T_RTAAngleExecMetadata]):
    """The base output class for RTAAngle analyses."""

    __xlabel = "Incident Angle In Degrees"

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return self.__xlabel


class ReflectionVsAngleOutput(BaseRTAAngleOutput[T_RTAAngleExecMetadata]):
    """Output class for SEQ Reflection vs Angle analysis."""

    __ylabel = "Intensity Reflection"

    def __init__(self, TheResults, metadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(TheResults, AnalysisType.ReflectionvsAngle, metadata, *args, **kwargs)

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel


class SEQReflectionVsAngleOutput(ReflectionVsAngleOutput[SEQRTAAngleExecMetadata]):
    """Output class for SEQ Reflection vs Angle analysis."""

    pass


class NSCReflectionVsAngleOutput(ReflectionVsAngleOutput[NSCRTAAngleExecMetadata]):
    """Output class for NSC Reflection vs Angle analysis."""

    pass


class TransmissionVsAngleOutput(BaseRTAAngleOutput[T_RTAAngleExecMetadata]):
    """Output class for SEQ Transmission vs Angle analysis."""

    __ylabel = "Intensity Transmission"

    def __init__(self, TheResults, metadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(TheResults, AnalysisType.TransmissionvsAngle, metadata, *args, **kwargs)

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel


class SEQTransmissionVsAngleOutput(TransmissionVsAngleOutput[SEQRTAAngleExecMetadata]):
    """Output class for SEQ Transmission vs Angle analysis."""

    pass


class NSCTransmissionVsAngleOutput(TransmissionVsAngleOutput[NSCRTAAngleExecMetadata]):
    """Output class for NSC Transmission vs Angle analysis."""

    pass


class AbsorptionVsAngleOutput(BaseRTAAngleOutput[T_RTAAngleExecMetadata]):
    """Output class for SEQ Absorption vs Angle analysis."""

    __ylabel = "Intensity Absorption"

    def __init__(self, TheResults, metadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(TheResults, AnalysisType.AbsorptionvsAngle, metadata, *args, **kwargs)

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel


class SEQAbsorptionVsAngleOutput(AbsorptionVsAngleOutput[SEQRTAAngleExecMetadata]):
    """Output class for SEQ Absorption vs Angle analysis."""

    pass


class NSCAbsorptionVsAngleOutput(AbsorptionVsAngleOutput[NSCRTAAngleExecMetadata]):
    """Output class for NSC Absorption vs Angle analysis."""

    pass


class BaseRTAWavelengthOutput(BaseRTAOutput[T_RTAWavelengthExecMetadata]):
    """The base output class for RTAWavelength analyses."""

    __xlabel = "Wavelength"

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return self.__xlabel


class ReflectionVsWavelengthOutput(BaseRTAWavelengthOutput[T_RTAWavelengthExecMetadata]):
    """Output class for Reflection vs Wavelength analysis."""

    __ylabel = "Intensity Reflection"

    def __init__(self, TheResults, metadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(TheResults, AnalysisType.ReflectionvsWavelength, metadata, *args, **kwargs)

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel


class SEQReflectionVsWavelengthOutput(ReflectionVsWavelengthOutput[SEQRTAWavelengthExecMetadata]):
    """Output class for SEQ Reflection vs Wavelength analysis."""

    pass


class NSCReflectionVsWavelengthOutput(ReflectionVsWavelengthOutput[NSCRTAWavelengthExecMetadata]):
    """Output class for NSC Reflection vs Wavelength analysis."""

    pass


class TransmissionVsWavelengthOutput(BaseRTAWavelengthOutput[T_RTAWavelengthExecMetadata]):
    """Output class for Transmission vs Wavelength analysis."""

    __ylabel = "Intensity Transmission"

    def __init__(self, TheResults, metadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(TheResults, AnalysisType.TransmissionvsWavelength, metadata, *args, **kwargs)

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel


class SEQTransmissionVsWavelengthOutput(TransmissionVsWavelengthOutput[SEQRTAWavelengthExecMetadata]):
    """Output class for SEQ Transmission vs Wavelength analysis."""

    pass


class NSCTransmissionVsWavelengthOutput(TransmissionVsWavelengthOutput[NSCRTAWavelengthExecMetadata]):
    """Output class for NSC Transmission vs Wavelength analysis."""

    pass


class AbsorptionVsWavelengthOutput(BaseRTAWavelengthOutput[T_RTAWavelengthExecMetadata]):
    """Output class for Absorption vs Wavelength analysis."""

    __ylabel = "Intensity Absorption"

    def __init__(self, TheResults, metadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(TheResults, AnalysisType.AbsorptionvsWavelength, metadata, *args, **kwargs)

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel


class SEQAbsorptionVsWavelengthOutput(AbsorptionVsWavelengthOutput[SEQRTAWavelengthExecMetadata]):
    """Output class for SEQ Absorption vs Wavelength analysis."""

    pass


class NSCAbsorptionVsWavelengthOutput(AbsorptionVsWavelengthOutput[NSCRTAWavelengthExecMetadata]):
    """Output class for NSC Absorption vs Wavelength analysis."""

    pass
