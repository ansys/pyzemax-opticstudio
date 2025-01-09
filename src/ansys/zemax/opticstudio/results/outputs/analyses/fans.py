"""Aberration fan output classes."""

import itertools
import logging
import math
from typing import ClassVar, Literal

import numpy as np

from .... import Quantity, Unit
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field, FieldData
from ....sysdata.wavelength import Wavelength, WavelengthData
from ....utilities._type_aliases import (
    DoubleArrayTy,
    DoubleOrStructArrayQuantityTy,
    StructArrayQuantityTy,
)
from ....utilities.data import derived_frozen_dataclass
from ....utilities.misc import is_iterable
from ....utilities.plotting import auto_process_figure, get_fig_ax
from ....utilities.reqs import requires_package
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

logger = logging.getLogger(__name__)

_Ty_FanLookUp = tuple[Field | str, Wavelength | str] | Field | Wavelength | str


@derived_frozen_dataclass
class BaseFanExecMetadata(BaseExecMetadata):
    """Base metadata for Fan analysis executions."""

    fields: dict[str, FieldData]
    waves: dict[str, WavelengthData]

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
                dtypes.append((f"{field}_{wave}_tan", float))
                dtypes.append((f"{field}_{wave}_sag", float))
        dtypes = np.dtype(dtypes)

        assert len(self.TheResults.DataSeries) == 2 * num_fields

        self._x = np.array(self.TheResults.DataSeries[0].XData.Data)
        num_points = self._x.size
        y = np.zeros(num_points, dtype=dtypes)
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
                y[f"{field}_{wave}_{plane}"][:] = ydata[:, i]

            # For single wavelength mode all other data columns should be NaNs,
            # so do a sanity check for that here
            for i in range(num_waves, Series.NumSeries):
                assert np.isnan(ydata[:, i]).all()

        self._y: StructArrayQuantityTy = Quantity(y, self.units_y)

    def __getitem__(self, key: _Ty_FanLookUp) -> DoubleOrStructArrayQuantityTy:
        """Get fan data array(s) by field, wavelength, or name."""
        y = self.y

        if is_iterable(key):
            if len(key) != 2:
                raise TypeError(
                    "Expected key to be a tuple of the (field, wavelength), a single "
                    "field, a single wavelength, or an identifying name."
                )

            maybe_field, maybe_wave = key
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

            dtypes = np.dtype(
                [
                    (name.replace(f"{field}_", ""), float)
                    for name in self._y.dtype.names
                    if field in name
                ]
            )
            arr = np.zeros(self._x.size, dtype=dtypes)
            for name in dtypes.names:
                arr[name][:] = y.m[f"{field}_{name}"]
            return Quantity(arr, self.units_y)

        if isinstance(key, Wavelength):
            wave = key.name
            if wave not in self.metadata.waves:
                raise KeyError(f"No output exists for wavelength named '{wave}'")

            dtypes = np.dtype(
                [
                    (name.replace(f"{wave}_", ""), float)
                    for name in self._y.dtype.names
                    if wave in name
                ]
            )
            arr = np.zeros(self._x.size, dtype=dtypes)
            for name in dtypes.names:
                arr[name][:] = y.m[name.replace("_", f"_{wave}_")]
            return Quantity(arr, self.units_y)

        if not isinstance(key, str):
            raise TypeError(
                "Expected key to be a tuple of the (field, wavelength), a single "
                "field, a single wavelength, or an identifying name."
            )

        return y[key]

    @property
    def metadata(self) -> BaseFanExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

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
        return self._y.copy()

    def _ipython_key_completions_(self):
        return self._y.m.dtype.names

    def get(self, key: _Ty_FanLookUp) -> DoubleOrStructArrayQuantityTy:
        """Retrieve the fan data for a given field, wavelength combination, or other identifier."""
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

        spl: BSpline = make_interp_spline(
            self._x, self[key].m, axis=1 if is_iterable(key) else 0, **kwargs
        )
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
        """
        from matplotlib.lines import Line2D
        import matplotlib.pyplot as plt
        from matplotlib.pyplot import Axes

        field_names = tuple(self.metadata.fields.keys())
        wave_names = tuple(self.metadata.waves.keys())

        N = len(field_names)
        cols = math.ceil(math.sqrt(N))
        rows = math.ceil(N / cols)

        fig, axes = get_fig_ax(fig, nrows=rows, ncols=cols, squeeze=False)
        cmap = plt.get_cmap(cmap, len(wave_names))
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

        for idx in range(N, rows * cols):
            axes[divmod(idx, cols)].axis("off")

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
            axes = axes[0, 0]
        return fig, axes


##### Optical Path Difference #####


@derived_frozen_dataclass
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


@derived_frozen_dataclass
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


@derived_frozen_dataclass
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
    def units_y(self) -> Unit:
        """Units of the y data."""
        return Unit("um")
