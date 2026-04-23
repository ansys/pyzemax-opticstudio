"""Aberration fan output classes."""

from dataclasses import dataclass
import itertools
import logging
import math
from typing import TYPE_CHECKING, ClassVar, Literal, Optional, Sequence, Union, cast, overload

import numpy as np

from .... import Quantity, Unit
from ...._typing import TypeVar
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field, FieldData
from ....sysdata.wavelength import Wavelength, WavelengthData
from ....utilities._type_aliases import (
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    StructArrayQuantityTy,
)
from ....utilities.misc import is_iterable
from ....utilities.plotting import auto_process_figure, get_fig_ax, has_dark_background
from ....utilities.reqs import requires_package
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class BaseFanExecMetadata(BaseExecMetadata):
    """Base metadata for Fan analysis executions."""

    fields: dict[str, FieldData]
    waves: dict[str, WavelengthData]

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "waves": "Wavelengths",
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("fields",)


T_FanExecMetaData = TypeVar("T_FanExecMetaData", bound=BaseFanExecMetadata, default=BaseFanExecMetadata)


class BaseFanOutput(AnalysisOutput[T_FanExecMetaData]):
    """Base class for aberration fan analysis executions."""

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: T_FanExecMetaData,
        *args,
        **kwargs,
    ):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)
        num_fields = len(self.metadata.fields)
        num_waves = len(self.metadata.waves)

        dtypes = []
        for field in self.metadata.fields:
            for wave in self.metadata.waves:
                dtypes.append((f"{field}_{wave}_tan", float))
                dtypes.append((f"{field}_{wave}_sag", float))
        dtypes = np.dtype(dtypes)

        assert len(self.TheResults.DataSeries) == 2 * num_fields

        self._x = np.array(self.TheResults.DataSeries[0].XData.Data)
        num_points = self._x.size
        y = np.zeros(num_points, dtype=dtypes)

        for field, plane, Series in zip(
            itertools.chain.from_iterable((v, v) for v in self.metadata.fields),
            ("tan", "sag") * num_fields,
            self.TheResults.DataSeries,
        ):
            assert np.allclose(self._x, np.array(Series.XData.Data))
            assert Series.YData.Rows == num_points

            ydata = np.array(Series.YData.Data)
            for i, wave in enumerate(self.metadata.waves):
                y[f"{field}_{wave}_{plane}"][:] = ydata[:, i]

            # For single wavelength mode all other data columns should be NaNs,
            # so do a sanity check for that here
            for i in range(num_waves, Series.NumSeries):
                assert np.isnan(ydata[:, i]).all()

        self._y: StructArrayQuantityTy = Quantity(y, self.units_y)

    @overload
    def __getitem__(self, key: tuple[Field | str, Wavelength | str]) -> DoubleArrayQuantityTy: ...
    @overload
    def __getitem__(self, key: Field | Wavelength) -> StructArrayQuantityTy: ...
    @overload
    def __getitem__(self, key: str) -> DoubleArrayQuantityTy: ...

    def __getitem__(self, key):
        """Get fan data array(s) by field, wavelength, or name.

        Parameters
        ----------
        key : tuple[:class:`Field` | str, :class:`Wavelength` | str] | :class:`Field` | :class:`Wavelength` | str
            The key to access the fan data array(s). This can be a tuple of (field, wavelength),
            a single field, a single wavelength, or an identifying name.

        Returns
        -------
        data : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The requested data array(s) with appropriate units. If the key is a :class:`.Field` or :class:`.Wavelength`
            object then then returned array will be a structured array containing all data columns for the given field
            or wavelength, respectively.

        Raises
        ------
        KeyError
            If the specified key does not correspond to any existing data array(s) in the output.

        TypeError
            If the key is not of an expected type or format.

        ValueError
            If the key is a tuple but contains None for either the field or wavelength, which likely indicates that
            one of the 'get_field' or 'get_wavelength' methods was used with no valid input.
        """
        y = self.y

        if is_iterable(key):
            if len(key) != 2:
                raise TypeError(
                    "Expected key to be a tuple of the (field, wavelength), a single "
                    "field, a single wavelength, or an identifying name."
                )

            maybe_field, maybe_wave = key
            if maybe_field is None or maybe_wave is None:
                raise ValueError(
                    "Neither field nor wavelength in the key tuple can be None. This likely indicates "
                    "that you used one of the 'get_field' or 'get_wavelength' methods with no valid input."
                )
            if isinstance(maybe_field, Field):
                field = maybe_field.name
            else:
                field = maybe_field
            if isinstance(maybe_wave, Wavelength):
                wave = maybe_wave.name
            else:
                wave = maybe_wave

            if field not in self.metadata.fields:
                raise KeyError(f"No output exists for field named '{field}'")
            if wave not in self.metadata.waves:
                raise KeyError(f"No output exists for wavelength named '{wave}'")

            ym = y.m
            y_tan, y_sag = ym[f"{field}_{wave}_tan"], ym[f"{field}_{wave}_sag"]
            return Quantity(np.array([y_tan, y_sag]), self.units_y)

        if isinstance(key, Field):
            field = key.name
            if field not in self.metadata.fields:
                raise KeyError(f"No output exists for field named '{field}'")

            dtypes = np.dtype([(name.replace(f"{field}_", ""), float) for name in self.keys() if field in name])
            arr = np.zeros(self._x.size, dtype=dtypes)
            for name in dtypes.names:  # pyright: ignore[reportOptionalIterable]
                arr[name][:] = y.m[f"{field}_{name}"]
            return Quantity(arr, self.units_y)

        if isinstance(key, Wavelength):
            wave = key.name
            if wave not in self.metadata.waves:
                raise KeyError(f"No output exists for wavelength named '{wave}'")

            dtypes = np.dtype([(name.replace(f"{wave}_", ""), float) for name in self.keys() if wave in name])
            arr = np.zeros(self._x.size, dtype=dtypes)
            for name in dtypes.names:  # pyright: ignore[reportOptionalIterable]
                arr[name][:] = y.m[name.replace("_", f"_{wave}_")]
            return Quantity(arr, self.units_y)

        if not isinstance(key, str):
            raise TypeError(
                "Expected key to be a tuple of the (field, wavelength), a single "
                "field, a single wavelength, or an identifying name."
            )

        return y[key]  # pyright: ignore[reportIndexIssue]

    @property
    def labels(self) -> list[str]:
        """A list of labels for each wavelength."""
        own_label = f" [{self.name}]" if self.name else ""
        return [wave.description + own_label for wave in self.metadata.waves.values()]

    @property
    def header(self) -> str:
        """Header text for the fan output."""
        return super().header + "\n\n" + self.title

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return "Pupil"

    @property
    def x(self) -> DoubleArrayTy:
        """The normalized pupil coordinate values."""
        return self._x.copy()

    @property
    def y(self) -> StructArrayQuantityTy:
        """The aberration data as a structured :class:`numpy.ndarray`."""
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        return self.keys()

    @overload
    def get(self, key: tuple[Field | str | None, Wavelength | str | None]) -> DoubleArrayQuantityTy | None: ...
    @overload
    def get(self, key: Field | Wavelength) -> StructArrayQuantityTy | None: ...
    @overload
    def get(self, key: str) -> DoubleArrayQuantityTy | None: ...

    def get(self, key):
        """Retrieve the fan data for a given field, wavelength combination, or other identifier.

        Parameters
        ----------
        key : tuple[:class:`Field` | str, :class:`Wavelength` | str] | :class:`Field` | :class:`Wavelength` | str
            The key to access the fan data array(s). This can be a tuple of (field, wavelength),
            a single field, a single wavelength, or an identifying name.

        Returns
        -------
        data : :class:`pint.Quantity`[:class:`numpy.ndarray`] | None
            The requested data array(s) with appropriate units. If the key is a :class:`.Field` or :class:`.Wavelength`
            object then then returned array will be a structured array containing all data columns for the given field
            or wavelength, respectively.

            If the specified key does not correspond to any existing data in the output, then None is returned.
        """
        try:
            return self[key]
        except KeyError:
            return None

    def has_field_data(self, field: Field | str) -> bool:
        """Check whether the output holds aberration data for the specified field / field-name.

        Parameters
        ----------
        field : :class:`.Field` | str
            The field object, or name of the field, to query this object for.

        Returns
        -------
        flag : bool
            True if the output holds data for the given field, False otherwise.
        """
        if isinstance(field, Field):
            field = field.name

        return field in self.metadata.fields

    def has_wave_data(self, wave: Wavelength | str) -> bool:
        """Check whether the output holds aberration data for the specified wavelength / wave-name.

        Parameters
        ----------
        wave : :class:`.Wavelength` | str
            The wave object, or name of the wave, to query this object for.

        Returns
        -------
        flag : bool
            True if the output holds data for the given wave, False otherwise.
        """
        if isinstance(wave, Wavelength):
            wave = wave.name

        return wave in self.metadata.waves

    def keys(self) -> tuple[str, ...]:
        """Retrieve the entry names of the structured array :attr:`BaseFanOutput.y`."""
        return self._y.m.dtype.names or ()

    @requires_package("scipy", opt_group="sci-extra")
    def make_spline(self, key: tuple[Field | str, Wavelength | str] | str, **kwargs):
        """Construct an interpolating B-spline for the results corresponding to `key`.

        Parameters
        ----------
        key : tuple[:class:`.Field` | str, :class:`.Wavelength` | str] | str
            This can be: a tuple of the field (or field name) and wavelength (or wavelength
            name), or a string identifying the array column.

        kwargs : Keyword Arguments
            Optional arguments to forward to :func:`scipy.interpolate.make_interp_spline`.

        Returns
        -------
        bspline : :class:`scipy.interpolate.BSpline`
            A BSpline object constructed from the specified data.
        """
        from scipy.interpolate import BSpline, make_interp_spline

        if isinstance(key, (Field, Wavelength)):
            raise NotImplementedError(
                f"Constructing splines for structured data arrays not yet supported. Call "
                "this method in a loop over the fields, wavelengths instead if needed."
            )

        if ax := kwargs.pop("axis", None):
            logger.warning("Ignoring 'axis=%s' argument as this is determined automatically.", ax)

        spl: BSpline = make_interp_spline(self._x, self[key].m, axis=1 if is_iterable(key) else 0, **kwargs)
        return spl

    def _pre_cycle_or_scan_plot_hook(self, param_name: str):
        from matplotlib.axes import Axes
        from matplotlib.lines import Line2D

        has_twin_axes = isinstance(self.ylabel, tuple)
        field_names = tuple(self.metadata.fields.keys())
        N = len(field_names)
        cols = math.ceil(math.sqrt(N))
        rows = math.ceil(N / cols)

        fig, axes = get_fig_ax(nrows=rows, ncols=cols, squeeze=False)
        for ax in axes.flatten()[N:]:  # pyright: ignore[reportAttributeAccessIssue]
            fig.delaxes(ax)

        for idx in range(N):
            ax = cast(Axes, axes[divmod(idx, cols)])  # type: ignore
            field_name = field_names[idx]

            ax.set_xlabel(self.xlabel)
            ylabel = self.ylabel
            if has_twin_axes:  # For Ray Aberration Fan plots
                ylabel_t, ylabel_s = ylabel
                ax.set_ylabel(ylabel_t)
                ax_s = ax.twinx()
                ax_s.set_ylabel(ylabel_s)
                ax_s.grid(False)
                ax_s.set_title(" ")
            else:
                ax.set_ylabel(ylabel)

            ax.set_title(f"{self.metadata.fields[field_name].description} vs {param_name}")

        def_color = "w" if has_dark_background() else "k"
        fig.legend(
            handles=[
                Line2D([0], [0], color=def_color, lw=2, linestyle="-", label="  Tangential"),
                Line2D([0], [0], color=def_color, lw=2, linestyle="--", label="  Sagittal"),
            ]
        )

        w, h = fig.get_size_inches()
        fig.set_size_inches(rows * w, cols * h)

        return fig

    def __cycle_or_scan_plot_hook_base(self, fig: "Figure", color: tuple[float, float, float, float]):
        has_twin_axes = isinstance(self.ylabel, tuple)
        field_names = tuple(self.metadata.fields.keys())
        N = len(field_names)
        wave_name = next(iter(self.metadata.waves.keys()))

        for idx in range(N):
            ax = fig.axes[idx]
            ax_s = fig.axes[idx + N] if has_twin_axes else ax
            field_name = field_names[idx]

            ax.plot(self._x, self._y.m[f"{field_name}_{wave_name}_tan"], color=color, ls="-")
            ax_s.plot(self._x, self._y.m[f"{field_name}_{wave_name}_sag"], color=color, ls="--")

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
        cmap: Optional[Union[str, "Colormap"]] = None,
        tight_autoscale: bool = True,
        **_,
    ) -> tuple["Figure", Union["Axes", Sequence["Axes"]]]:
        """Plot the OPD fan output results on a single figure.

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

        axes : :class:`matplotlib.axes.Axes` | Sequence[:class:`matplotlib.axes.Axes`]
            The corresponding axes object(s).
        """
        from matplotlib.axes import Axes
        from matplotlib.lines import Line2D
        import matplotlib.pyplot as plt

        field_names = tuple(self.metadata.fields.keys())
        wave_names = tuple(self.metadata.waves.keys())

        N = len(field_names)
        cols = math.ceil(math.sqrt(N))
        rows = math.ceil(N / cols)

        fig, axes = get_fig_ax(fig, nrows=rows, ncols=cols, squeeze=False)
        assert is_iterable(axes)

        for ax in axes.flatten()[N:]:  # pyright: ignore[reportAttributeAccessIssue]
            fig.delaxes(ax)

        cmap_ = plt.get_cmap(cmap, len(wave_names))
        colors = [cmap_(i) for i in range(cmap_.N)]

        for idx in range(N):
            ax = cast(Axes, axes[divmod(idx, cols)])  # type: ignore

            ax.set_xlabel(self.xlabel)
            ylabel = self.ylabel
            if isinstance(ylabel, tuple):  # For Ray Aberration Fan plots
                ylabel_t, ylabel_s = ylabel
                ax.set_ylabel(ylabel_t)
                ax2 = ax.twinx()
                ax2.set_ylabel(ylabel_s)
                ax2.grid(False)
            else:
                ax2 = None
                ax.set_ylabel(ylabel)

            field_name = field_names[idx]
            for wave_name, color in zip(wave_names, colors):
                ax.plot(self._x, self._y.m[f"{field_name}_{wave_name}_tan"], color=color, ls="-")
                if ax2 is None:
                    ax_s = ax
                else:
                    ax_s = ax2
                ax_s.plot(self._x, self._y.m[f"{field_name}_{wave_name}_sag"], color=color, ls="--")

            ax.set_title(self.metadata.fields[field_name].description)

            ax.autoscale(enable=True, tight=tight_autoscale)

        legend_elements = []
        for label, color in zip(self.labels, colors):
            legend_elements.extend(
                (
                    Line2D([0], [0], color=color, lw=3, label=label),
                    Line2D([0], [0], color=color, lw=2, linestyle="-", label="  Tangential"),
                    Line2D([0], [0], color=color, lw=2, linestyle="--", label="  Sagittal"),
                )
            )
        fig.legend(handles=legend_elements)

        w, h = fig.get_size_inches()
        fig.set_size_inches(rows * w, cols * h)

        if N == 1:
            return fig, axes[0, 0]  # type: ignore
        return fig, axes  # type: ignore


##### Optical Path Difference #####


@dataclass(frozen=True, eq=False)
class OpdFanExecMetadata(BaseFanExecMetadata):
    """OPD Fan analysis execution metadata."""

    surf_info: BasicEditorRowInfo

    _name_formatter = {
        **BaseFanExecMetadata._name_formatter,
        "surf_info": "Surface",
    }

    _exclude_from_title = (
        *BaseFanExecMetadata._exclude_from_title,
        "surf_info",
    )

    _title_base_levels: ClassVar[int] = 1


class OpticalPathFanOutput(BaseFanOutput[OpdFanExecMetadata]):
    """Analysis results class for OPD Fan analysis executions."""

    def __init__(self, TheResults, metadata: OpdFanExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.OpticalPathFan,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of the output."""
        return "Optical Path Difference versus Pupil Coordinates " f"at Surface: {self.metadata.surf_info.label}"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return "OPD [Waves]"


##### Pupil Aberration #####


@dataclass(frozen=True, eq=False)
class PupilAberrFanExecMetadata(BaseFanExecMetadata):
    """Pupil Aberration Fan analysis execution metadata."""

    _title_base_levels: ClassVar[int] = 1


class PupilAberrationFanOutput(BaseFanOutput[PupilAberrFanExecMetadata]):
    """Analysis results class for Pupil Aberration Fan analysis executions."""

    def __init__(self, TheResults, metadata: PupilAberrFanExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.PupilAberrationFan,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of the output."""
        return "Pupil Aberration versus Pupil Coordinates"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return "Pupil Aberration [%]"


##### Ray Aberration #####


@dataclass(frozen=True, eq=False)
class RayFanExecMetadata(BaseFanExecMetadata):
    """Ray Aberration Fan analysis execution metadata."""

    surf_info: BasicEditorRowInfo
    tangential: Literal["x", "y"]
    sagittal: Literal["x", "y"]

    _name_formatter = {
        **BaseFanExecMetadata._name_formatter,
        "surf_info": "Surface",
        "tangential": "Tangential Component",
        "sagittal": "Sagittal Component",
    }

    _exclude_from_title = (
        *BaseFanExecMetadata._exclude_from_title,
        "surf_info",
    )

    _title_base_levels: ClassVar[int] = 1


class RayFanOutput(BaseFanOutput[RayFanExecMetadata]):
    """Analysis results class for OPD Fan analysis executions."""

    def __init__(self, TheResults, metadata: RayFanExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(TheResults, analysis_type=AnalysisType.RayFan, metadata=metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """A brief description of the output."""
        return "Ray Aberration versus Pupil Coordinates " f"at Surface: {self.metadata.surf_info.label}"

    @property
    def ylabel(self) -> tuple[str, str]:  # pyright: ignore[reportIncompatibleMethodOverride]
        """Labels for the y-axes."""
        return (f"e{self.metadata.tangential} (tan)", f"e{self.metadata.sagittal} (sag)")

    @property
    def units_y(self) -> Unit:
        """Units of the y data."""
        return Unit("um")
