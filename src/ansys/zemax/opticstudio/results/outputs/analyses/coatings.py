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

"""Coating RTA analysis output classes."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Literal, Optional, Union

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity, Unit
from ...._typing import TypeVar
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....sysdata.wavelength import WavelengthData
from ....utilities._type_aliases import (
    DoubleArrayQuantityTy,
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

    coating: str
    """Name of the coating evaluated."""
    surf_info: BasicEditorRowInfo
    """Information about the surface at which the coating data was evaluated."""
    wave: WavelengthData
    """Wavelength used in the analysis."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "surf_info": "Surface",
        "wave": "Wavelength",
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("surf_info", "coating")


T_SEQRTAAngleExecMetadata = TypeVar(
    "T_SEQRTAAngleExecMetadata", bound=SEQRTAAngleExecMetadata, default=SEQRTAAngleExecMetadata
)


@dataclass(frozen=True, eq=False)
class SEQRTAWavelengthExecMetadata(BaseExecMetadata):
    """Metadata for RTAWavelength analysis in SEQ mode."""

    coating: str
    """Name of the coating evaluated."""
    surf_info: BasicEditorRowInfo
    """Information about the surface at which the coating data was evaluated."""
    angle: float
    """Angle of incidence used in the analysis."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "surf_info": "Surface",
        "angle": "Angle",
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("surf_info", "coating")


T_SEQRTAWavelengthExecMetadata = TypeVar(
    "T_SEQRTAWavelengthExecMetadata", bound=SEQRTAWavelengthExecMetadata, default=SEQRTAWavelengthExecMetadata
)


T_BaseExecMetadata = TypeVar(
    "T_BaseExecMetadata",
    bound=Union[
        SEQRTAAngleExecMetadata,
        SEQRTAWavelengthExecMetadata,
    ],
    default=Union[
        SEQRTAAngleExecMetadata,
        SEQRTAWavelengthExecMetadata,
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
        """Initialize the output."""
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

    def __getitem__(self, key: Literal["s", "p", "avg", "s_pol", "p_pol", "avg_pol"]) -> DoubleArrayQuantityTy:
        """Get the data series corresponding to the specified key.

        Parameters
        ----------
        key : {"s", "p", "avg", "s_pol", "p_pol", "avg_pol"}
            Key corresponding to the desired data series.

        Returns
        -------
        pint.Quantity
            A :class:`numpy.ndarray` wrapped in a :class:`pint.Quantity`.
        """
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
        """The angle of incidence or wavelength values."""
        return self._x.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def y(self) -> StructArrayQuantityTy:
        """Full structured array of the coating analysis data."""
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def s_pol(self) -> DoubleArrayQuantityTy:
        """S-polarization data."""
        return Quantity(self.y.m["s"], self.units_y)

    @property
    def p_pol(self) -> DoubleArrayQuantityTy:
        """P-polarization data."""
        return Quantity(self.y.m["p"], self.units_y)

    @property
    def avg_pol(self) -> DoubleArrayQuantityTy:
        """Average polarization data."""
        return Quantity(self.y.m["avg"], self.units_y)

    @property
    def units_y(self) -> PlainUnit:
        """The units of the y-axis data."""
        return Unit("")

    def get(self, key: Literal["s", "p", "avg", "s_pol", "p_pol", "avg_pol"]) -> DoubleArrayQuantityTy | None:
        """Get the data series corresponding to the specified key, or None if not found.

        Parameters
        ----------
        key : {"s", "p", "avg", "s_pol", "p_pol", "avg_pol"}
            Key corresponding to the desired data series.

        Returns
        -------
        pint.Quantity | None
            A :class:`numpy.ndarray` wrapped in a :class:`pint.Quantity`.
        """
        try:
            return self[key]
        except KeyError:
            return None

    def keys(self) -> tuple[str, ...]:
        """Retrieve the entry names of the structured array :attr:`.BaseRTAOutput.y`."""
        return self._y.m.dtype.names or ()

    @requires_package("scipy", opt_group="sci-extra")
    def make_spline(self, key: Literal["s", "p", "avg", "s_pol", "p_pol", "avg_pol"], **kwargs):
        """Create a spline interpolation for the specified key.

        Parameters
        ----------
        key : {"s", "p", "avg", "s_pol", "p_pol", "avg_pol"}
            Key corresponding to the desired data series to interpolate.

        Returns
        -------
        bspline : :class:`scipy.interpolate.BSpline`
            A BSpline object constructed from the specified data.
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
        """Plot the coating analysis output results on a single figure.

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

        logx : bool
            Whether to use a log-scale on the x-axis.

            Default: False

        logy : bool
            Whether to use a log-scale on the y-axis.

            Default: False

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself. This is sampled from
            to plot the individual data traces.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        tight_autoscale : bool
            See the ``tight`` argument in :meth:`matplotlib.Axes.autoscale`.

            Default: True

        Returns
        -------
        fig : :class:`matplotlib.figure.Figure`
            The figure object.

        ax : :class:`matplotlib.axes.Axes`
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
    "T_RTAAngleExecMetadata", bound=SEQRTAAngleExecMetadata, default=SEQRTAAngleExecMetadata
)

T_RTAWavelengthExecMetadata = TypeVar(
    "T_RTAWavelengthExecMetadata", bound=SEQRTAWavelengthExecMetadata, default=SEQRTAWavelengthExecMetadata
)


class BaseRTAAngleOutput(BaseRTAOutput[T_RTAAngleExecMetadata]):
    """The base output class for RTAAngle analyses."""

    __xlabel = "Incident Angle"

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return self.__xlabel + f" [{self.units_x:~P}]"

    @property
    def units_x(self) -> PlainUnit:
        """The units of the x-axis data."""
        return Unit("degrees")


class ReflectionVsAngleOutput(BaseRTAAngleOutput[T_RTAAngleExecMetadata]):
    """Output class for SEQ Reflection vs Angle analysis."""

    __ylabel = "Intensity Reflection"

    def __init__(self, TheResults, metadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, AnalysisType.ReflectionvsAngle, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Description of the output."""
        return f"Reflection vs Angle for coating: {self.metadata.coating}"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel


class SEQReflectionVsAngleOutput(ReflectionVsAngleOutput[SEQRTAAngleExecMetadata]):
    """Output class for SEQ Reflection vs Angle analysis."""

    pass


class TransmissionVsAngleOutput(BaseRTAAngleOutput[T_RTAAngleExecMetadata]):
    """Output class for SEQ Transmission vs Angle analysis."""

    __ylabel = "Intensity Transmission"

    def __init__(self, TheResults, metadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, AnalysisType.TransmissionvsAngle, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Description of the output."""
        return f"Transmission vs Angle for coating: {self.metadata.coating}"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel


class SEQTransmissionVsAngleOutput(TransmissionVsAngleOutput[SEQRTAAngleExecMetadata]):
    """Output class for SEQ Transmission vs Angle analysis."""

    pass


class AbsorptionVsAngleOutput(BaseRTAAngleOutput[T_RTAAngleExecMetadata]):
    """Output class for SEQ Absorption vs Angle analysis."""

    __ylabel = "Intensity Absorption"

    def __init__(self, TheResults, metadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, AnalysisType.AbsorptionvsAngle, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Description of the output."""
        return f"Absorption vs Angle for coating: {self.metadata.coating}"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel


class SEQAbsorptionVsAngleOutput(AbsorptionVsAngleOutput[SEQRTAAngleExecMetadata]):
    """Output class for SEQ Absorption vs Angle analysis."""

    pass


class BaseRTAWavelengthOutput(BaseRTAOutput[T_RTAWavelengthExecMetadata]):
    """The base output class for RTAWavelength analyses."""

    __xlabel = "Wavelength"

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return self.__xlabel + f" [{self.units_x:~P}]"

    @property
    def units_x(self) -> PlainUnit:
        """Unit for the x-axis."""
        return Unit("um")


class ReflectionVsWavelengthOutput(BaseRTAWavelengthOutput[T_RTAWavelengthExecMetadata]):
    """Output class for Reflection vs Wavelength analysis."""

    __ylabel = "Intensity Reflection"

    def __init__(self, TheResults, metadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, AnalysisType.ReflectionvsWavelength, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Description of the output."""
        return f"Reflection vs Wavelength for coating: {self.metadata.coating}"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel


class SEQReflectionVsWavelengthOutput(ReflectionVsWavelengthOutput[SEQRTAWavelengthExecMetadata]):
    """Output class for SEQ Reflection vs Wavelength analysis."""

    pass


class TransmissionVsWavelengthOutput(BaseRTAWavelengthOutput[T_RTAWavelengthExecMetadata]):
    """Output class for Transmission vs Wavelength analysis."""

    __ylabel = "Intensity Transmission"

    def __init__(self, TheResults, metadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, AnalysisType.TransmissionvsWavelength, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Description of the output."""
        return f"Transmission vs Wavelength for coating: {self.metadata.coating}"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel


class SEQTransmissionVsWavelengthOutput(TransmissionVsWavelengthOutput[SEQRTAWavelengthExecMetadata]):
    """Output class for SEQ Transmission vs Wavelength analysis."""

    pass


class AbsorptionVsWavelengthOutput(BaseRTAWavelengthOutput[T_RTAWavelengthExecMetadata]):
    """Output class for Absorption vs Wavelength analysis."""

    __ylabel = "Intensity Absorption"

    def __init__(self, TheResults, metadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, AnalysisType.AbsorptionvsWavelength, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Description of the output."""
        return f"Absorption vs Wavelength for coating: {self.metadata.coating}"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel


class SEQAbsorptionVsWavelengthOutput(AbsorptionVsWavelengthOutput[SEQRTAWavelengthExecMetadata]):
    """Output class for SEQ Absorption vs Wavelength analysis."""

    pass
