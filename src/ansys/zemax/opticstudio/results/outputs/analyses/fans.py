"""Aberration fan output classes."""

from dataclasses import dataclass
import itertools
import logging
import math
from typing import ClassVar, Literal

import numpy as np

from .... import Quantity, Unit
from ....component import BasicComponentInfo
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field, FieldData
from ....sysdata.wavelength import Wavelength, WavelengthData
from ....utilities.misc import is_iterable
from ....utilities.plotting import auto_process_figure, get_fig_ax
from ....utilities.reqs import requires_package
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BaseFanExecMetadata(BaseExecMetadata):
    """Base metadata for Fan analysis executions."""

    fields: tuple[FieldData]
    waves: tuple[WavelengthData]

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "waves": "Wavelengths",
    }

    _exclude_from_title: ClassVar[tuple[str]] = ("fields",)


class BaseFanOutput(AnalysisOutput):
    """Base class for aberration fan analysis executions."""

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: BaseFanExecMetadata,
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
                dtypes.append((f"{field.name}_{wave.name}_tan", float))
                dtypes.append((f"{field.name}_{wave.name}_sag", float))
        dtypes = np.dtype(dtypes)

        self._labels = []
        own_label = f" [{self.label}]" if self.label else ""
        for wave in self.metadata.waves:
            self._labels.append(wave.description + own_label)

        assert len(self.TheResults.DataSeries) == 2 * num_fields

        self._x = np.array(self.TheResults.DataSeries[0].XData.Data)
        num_points = self._x.size
        self._y = np.zeros(num_points, dtype=dtypes)

        for field, plane, Series in zip(
            itertools.chain.from_iterable((v, v) for v in self.metadata.fields),
            ("tan", "sag") * num_fields,
            self.TheResults.DataSeries,
        ):
            assert np.allclose(self._x, np.array(Series.XData.Data))
            assert Series.YData.Rows == num_points

            ydata = np.array(Series.YData.Data)
            for i, wave in enumerate(self.metadata.waves):
                self._y[f"{field.name}_{wave.name}_{plane}"][:] = ydata[:, i]

            # For single wavelength mode all other data columns should be NaNs,
            # so do a sanity check for that here
            for i in range(num_waves, Series.NumSeries):
                assert np.isnan(ydata[:, i]).all()

    def __getitem__(
        self,
        key: tuple[Field | FieldData | str, Wavelength | WavelengthData | str]
        | Field
        | FieldData
        | Wavelength
        | WavelengthData
        | str,
    ):
        """Get fan data array(s) by field, wavelength, or name."""
        y = self.y
        if is_iterable(key):
            if len(key) != 2:
                raise ValueError()

            maybe_field, maybe_wave = key
            if isinstance(maybe_field, (Field, FieldData)):
                field = maybe_field.name
            else:
                field = maybe_field
            if isinstance(maybe_wave, (Wavelength, WavelengthData)):
                wave = maybe_wave.name
            else:
                wave = maybe_wave

            if field not in (fld.name for fld in self.metadata.fields):
                raise KeyError()
            if wave not in (wav.name for wav in self.metadata.waves):
                raise KeyError()

            if isinstance(y, Quantity):
                return Quantity(
                    np.array([y[f"{field}_{wave}_tan"].m, y[f"{field}_{wave}_sag"].m]),
                    self.units_y,
                )

            return np.array([y[f"{field}_{wave}_tan"], y[f"{field}_{wave}_sag"]])

        if isinstance(key, Field):
            field = key.name
            if field not in (fld.name for fld in self.metadata.fields):
                raise KeyError()

            dtypes = np.dtype(
                [
                    (name.replace(f"{field}_", ""), float)
                    for name in self._y.dtype.names
                    if field in name
                ]
            )
            arr = np.zeros(self._x.size, dtype=dtypes)
            for name in dtypes.names:
                arr[name][:] = y[f"{field}_{name}"]
            return arr

        if isinstance(key, Wavelength):
            wave = key.name
            if wave not in (wav.name for wav in self.metadata.waves):
                raise KeyError()

            dtypes = np.dtype(
                [
                    (name.replace(f"{wave}_", ""), float)
                    for name in self._y.dtype.names
                    if wave in name
                ]
            )
            arr = np.zeros(self._x.size, dtype=dtypes)
            for name in dtypes.names:
                arr[name][:] = y[name.replace("_", f"_{wave}_")]
            return arr

        if isinstance(key, str):
            if key in y.dtype.names:
                return y[key]

            raise KeyError()

        raise TypeError()

    @property
    def metadata(self) -> BaseFanExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def header(self) -> str:
        """Header text for the fan output."""
        return super().header + "\n\n" + self.title

    @property
    def keys(self) -> tuple[str]:
        """The keys identifying each column of the underlying structured array of results."""
        return self._y.dtype.names

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return "Pupil"

    @property
    def x(self):
        """The normalized pupil coordinate values."""
        return self._x.copy()

    @property
    def y(self):
        """The aberration data as a structured :class:`numpy.ndarray`."""
        return self._y.copy()

    def _ipython_key_completions_(self):
        return self._y.dtype.names

    def get(self, key: tuple[Field | str, Wavelength | str] | Field | Wavelength | str):
        """Retrieve the fan data for a given field, wavelength combination, or other identifier."""
        try:
            return self[key]
        except KeyError | ValueError:
            return None

    def has_field_data(self, field: Field | FieldData | str) -> bool:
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
        if isinstance(field, (Field, FieldData)):
            field = field.name

        return any(fld.name == field for fld in self.metadata.fields)

    def has_wave_data(self, wave: Wavelength | WavelengthData | str) -> bool:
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
        if isinstance(wave, (Wavelength, WavelengthData)):
            wave = wave.name

        return any(wav.name == wave for wav in self.metadata.waves)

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

        if isinstance(key, (Field, FieldData, Wavelength, WavelengthData)):
            raise NotImplementedError(
                f"Constructing splines for structured data arrays not yet supported. Call "
                "this method in a loop over the fields, wavelengths instead if needed."
            )

        if ax := kwargs.pop("axis", None):
            logger.warning("Ignoring 'axis=%s' argument as this is determined automatically.", ax)

        y = self[key]
        if isinstance(y, Quantity):
            y = y.m

        spl: BSpline = make_interp_spline(self._x, y, axis=1 if is_iterable(key) else 0, **kwargs)
        return spl

    @auto_process_figure()
    def plot(
        self,
        fig=None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        cmap: str = None,
        tight_autoscale: bool = True,
        grid_alpha=0.5,
    ):
        """Plot the OPD fan output results on a single figure.

        .. note ::

            See :meth:`.Output.plot` for details on the arguments `fig`, `title`, `show`; and
            on the return values.

        Parameters
        ----------
        cmap : str | :class:`matplotlib.colors.Colormap`
            Name of a colormap, or a colormap object itself. This will be sampled from
            to plot the individual field data traces.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        tight_autoscale : bool
            See the `tight` argument in :meth:`matplotlib.Axes.autoscale`.

            Default: True

        grid_alpha : float
            Alpha value for the grid lines. Zero means fully transparent (no grid), and unity
            is fully opaque.

            Default: 0.5
        """
        import matplotlib.cm as cm
        from matplotlib.lines import Line2D
        from matplotlib.pyplot import Axes

        field_names = tuple(fld.name for fld in self.metadata.fields)
        wave_names = tuple(wav.name for wav in self.metadata.waves)

        N = len(field_names)
        cols = math.ceil(math.sqrt(N))
        rows = math.ceil(N / cols)

        fig, axes = get_fig_ax(fig, nrows=rows, ncols=cols, squeeze=False)
        cmap = cm.get_cmap(cmap, len(wave_names))
        colors = [cmap(i) for i in range(cmap.N)]

        for idx in range(N):
            ax: Axes = axes[divmod(idx, cols)]

            ax.set_xlabel(self.xlabel)
            ylabel = self.ylabel
            if isinstance(ylabel, tuple):  # For Ray Aberration Fan plots
                ylabel_t, ylabel_s = ylabel
                ax.set_ylabel(ylabel_t)
                ax2 = ax.twinx()
                ax2.set_ylabel(ylabel_s)
            else:
                ax2 = None
                ax.set_ylabel(ylabel)

            field_name = field_names[idx]
            for wave_name, color in zip(wave_names, colors):
                ax.plot(self._x, self._y[f"{field_name}_{wave_name}_tan"], color=color, ls="-")
                if ax2 is None:
                    ax_s = ax
                else:
                    ax_s = ax2
                ax_s.plot(self._x, self._y[f"{field_name}_{wave_name}_sag"], color=color, ls="--")

            ax.set_title(self.metadata.fields[idx].description)

            ax.grid(which="both", axis="both", alpha=grid_alpha)
            ax.autoscale(enable=True, tight=tight_autoscale)

        for idx in range(N, rows * cols):
            axes[divmod(idx, cols)].axis("off")

        legend_elements = []
        for label, color in zip(self._labels, colors):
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
            axes = axes[0, 0]
        return fig, axes


##### Optical Path Difference #####


@dataclass(frozen=True)
class OpdFanExecMetadata(BaseFanExecMetadata):
    """OPD Fan analysis execution metadata."""

    surf_info: BasicComponentInfo

    _name_formatter = {
        **BaseFanExecMetadata._name_formatter,
        "surf_info": "Surface",
    }

    _exclude_from_title = (
        *BaseFanExecMetadata._exclude_from_title,
        "surf_info",
    )

    _title_base_levels: ClassVar[int] = 1


class OpticalPathFanOutput(BaseFanOutput):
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
    def metadata(self) -> OpdFanExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def description(self) -> str:
        """A brief description of the output."""
        return (
            "Optical Path Difference versus Pupil Coordinates "
            f"at Surface: {self.metadata.surf_info.label}"
        )

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return "OPD [Waves]"


##### Pupil Aberration #####


@dataclass(frozen=True)
class PupilAberrFanExecMetadata(BaseFanExecMetadata):
    """Pupil Aberration Fan analysis execution metadata."""

    _title_base_levels: ClassVar[int] = 1


class PupilAbberationFanOutput(BaseFanOutput):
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
    def metadata(self) -> PupilAberrFanExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def description(self) -> str:
        """A brief description of the output."""
        return "Pupil Aberration versus Pupil Coordinates"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return "Pupil Aberration [%]"


##### Ray Aberration #####


@dataclass(frozen=True)
class RayFanExecMetadata(BaseFanExecMetadata):
    """Ray Aberration Fan analysis execution metadata."""

    surf_info: BasicComponentInfo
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


class RayFanOutput(BaseFanOutput):
    """Analysis results class for OPD Fan analysis executions."""

    def __init__(self, TheResults, metadata: RayFanExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults, analysis_type=AnalysisType.RayFan, metadata=metadata, *args, **kwargs
        )

    @property
    def metadata(self) -> RayFanExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def description(self) -> str:
        """A brief description of the output."""
        return (
            "Ray Aberration versus Pupil Coordinates "
            f"at Surface: {self.metadata.surf_info.label}"
        )

    @property
    def ylabel(self) -> tuple[str, str]:
        """Labels for the y-axes."""
        return (f"e{self.metadata.tangential} (tan)", f"e{self.metadata.sagittal} (sag)")

    @property
    def y(self) -> Quantity:
        """The ray aberration data as a structured :class:`numpy.ndarray` wrapped in a Quantity."""
        return Quantity(super().y, self.units_y)

    @property
    def units_y(self) -> Unit:
        """Units of the y data."""
        return Unit("um")
