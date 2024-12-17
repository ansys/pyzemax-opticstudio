"""MTF output classes."""

from dataclasses import dataclass
import logging
from typing import ClassVar, Literal

import numpy as np

from .... import Quantity, Unit
from ....component import BasicComponentInfo
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field, FieldData
from ....sysdata.wavelength import WavelengthData
from ....utilities.plotting import auto_process_figure, get_fig_ax
from ....utilities.reqs import requires_package
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BaseMtfExecMetadata(BaseExecMetadata):
    """Base metadata for MTF analysis executions."""

    fields: tuple[FieldData]
    waves: tuple[WavelengthData]
    used_pol: bool
    mtf_units: Unit

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "waves": "Wavelengths",
        "used_pol": "Polarization",
        "mtf_units": "Spatial Frequency Units",
    }

    _exclude_from_title: ClassVar[tuple[str]] = ("fields", "mtf_units")


class BaseMtfOutput(AnalysisOutput):
    """Base class for MTF versus spatial frequency output analysis executions."""

    __xlabel = "Spatial frequency"
    __ylabel = "Modulus of the OTF"

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: BaseMtfExecMetadata,
        *args,
        **kwargs,
    ):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)

        dtypes = []
        self._labels = []
        own_label = f" [{self.label}]" if self.label else ""
        if getattr(self.metadata, "includes_diff_lim", False):
            dtypes = [("diff_lim_tan", float), ("diff_lim_sag", float)]
            self._labels = ["Diff. Lim." + own_label]
        for field in self.metadata.fields:
            dtypes.append((f"{field.name}_tan", float))
            dtypes.append((f"{field.name}_sag", float))
            self._labels.append(field.description + own_label)
        dtypes = np.dtype(dtypes)

        self._x = np.array(self.TheResults.DataSeries[0].XData.Data)
        num_points = self._x.size
        self._y = np.zeros(num_points, dtype=dtypes)

        p_iter = iter(dtypes.names)
        for (tan, sag), Series in zip(zip(p_iter, p_iter), self.TheResults.DataSeries):
            assert np.allclose(self._x, np.array(Series.XData.Data))
            assert Series.YData.Rows == num_points
            assert Series.YData.Cols == 2

            ydata = np.array(Series.YData.Data)
            self._y[tan][:] = ydata[:, 0]
            self._y[sag][:] = ydata[:, 1]

    def __getitem__(self, key: Field | FieldData | str):
        """Get MTF data array(s) by field object or identifying name."""
        if not isinstance(key, (Field, FieldData, str)):
            raise TypeError("Expected key to be a Field, or FieldData, object or a string.")

        y = self.y

        if isinstance(key, (Field, FieldData)):
            key = key.name

        if fld := next((f for f in self.metadata.fields if f.name == key), None):
            return np.array([y[f"{fld.name}_tan"], y[f"{fld.name}_sag"]])

        if key in y.dtype.names:
            return y[key]

        if key.casefold() == "tan":
            return self.tan
        if key.casefold() == "sag":
            return self.sag

        raise ValueError(f"Invalid key string: '{key}'")

    @property
    def metadata(self) -> BaseMtfExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def keys(self) -> tuple[str]:
        """The keys identifying each column of the underlying structured array of results."""
        return self._y.dtype.names

    @property
    def is_polychromatic(self) -> bool:
        """Whether the output represents polychromatic MTF data."""
        return len(self.metadata.waves) > 1

    @property
    def sag(self):
        """An array mapping field names to sagittal MTF data."""
        dtypes = []
        if getattr(self.metadata, "includes_diff_lim", False):
            dtypes = [("diff_lim", float)]
        for fld in self.metadata.fields:
            dtypes.append((fld.name, float))

        if len(dtypes) == 1:  # just one field, return a standard array of the data
            name, _ = dtypes[0]
            return self._y[f"{name}_sag"]

        dtypes = np.dtype(dtypes)
        arr = np.zeros(self._x.size, dtype=dtypes)
        for name in dtypes.names:
            arr[name][:] = self._y[f"{name}_sag"]
        return arr

    @property
    def tan(self):
        """An array mapping field names to tangential MTF data."""
        dtypes = []
        if getattr(self.metadata, "includes_diff_lim", False):
            dtypes = [("diff_lim", float)]
        for fld in self.metadata.fields:
            dtypes.append((fld.name, float))

        if len(dtypes) == 1:  # just one field, return a standard array of the data
            name, _ = dtypes[0]
            return self._y[f"{name}_tan"]

        dtypes = np.dtype(dtypes)
        arr = np.zeros(self._x.size, dtype=dtypes)
        for name in dtypes.names:
            arr[name][:] = self._y[f"{name}_tan"]
        return arr

    @property
    def x(self):
        """The spatial frequency values."""
        return Quantity(self._x.copy(), self.metadata.mtf_units)

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        mtf_u_str = f"{self.metadata.mtf_units:~P}".replace("1/", "cycles/")
        return f"{self.__xlabel} [{mtf_u_str}]"

    @property
    def y(self):
        """The Modulus of the OFT (MTF) values as a structured :class:`numpy.ndarray`."""
        return self._y.copy()

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel

    @property
    def units_x(self) -> Unit:
        """Units of the x (spatial frequency) data."""
        return self.metadata.mtf_units

    @property
    def units_y(self) -> Unit:
        """Units of the y (MTF) data (always dimensionless)."""
        return Unit("")

    def _ipython_key_completions_(self):
        return tuple((f.name for f in self.metadata.fields)) + ("tan", "sag") + self._y.dtype.names

    def _scan_solution_plot_hook(self, fig, colors: tuple[tuple[float, float, float, float]]):
        """Plot hook method used by :class:`OutputParamScanSolution` for automated plotting."""
        from matplotlib.lines import Line2D
        import matplotlib.pyplot as plt

        if not isinstance(fig, plt.Figure):
            raise TypeError()

        ax = fig.gca()

        p_iter = iter(self._y.dtype.names)
        for (tan, sag), color in zip(zip(p_iter, p_iter), colors):
            ax.plot(self._x, self._y[tan], color=color, ls="-")
            ax.plot(self._x, self._y[sag], color=color, ls="--")

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        ax.legend(
            handles=[
                Line2D([0], [0], color="k", linestyle="-", label="Tangential"),
                Line2D([0], [0], color="k", linestyle="--", label="Sagittal"),
            ]
        )

        ax.grid(which="both", axis="both", alpha=0.5)

    def get(self, key: Field | FieldData | str):
        """Retrieve the MTF data for a given field, or other identifying name.

        Parameters
        ----------
        key : :class:`.Field` | str
            This can be: a field object, the name of a field, "tan" for tangential
            data for each field, "sag" for sagittal data for each field.

            If a field or field name is given then this will return a tuple consisting
            of two arrays: the first being the tangential data and the second the sagittal
            data. If the name is suffixed with "_tan" then a single array is returned, and
            similarly for "_sag".

            If "tan" or "sag" is given, and this output holds results for multiple fields,
            then a structured array is returned, consisting of the MTF data for each field
            as named entries. Otherwise a single array is returned for outputs holding one
            field.

        Returns
        -------
        out : :class:`numpy.ndarray` | None
            The array(s) containing the relevant data, as outlined above. If the output does
            not hold data corresponding to `key`, then `None` will be returned instead.
        """
        try:
            return self[key]
        except ValueError:
            return None

    def has_field_data(self, field: Field | FieldData | str) -> bool:
        """Check whether the output holds MTF data for the specified field / field-name.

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

    @requires_package("scipy", opt_group="sci-extra")
    def make_spline(self, key: Field | FieldData | str, **kwargs):
        """Construct an interpolating B-spline for the results corresponding to `key`.

        Parameters
        ----------
        key : :class:`.Field` | str
            This can be: a field object, the name of a field, "tan" for tangential
            data for each field, "sag" for sagittal data for each field.

        kwargs : Keyword Arguments
            Optional arguments to forward to :func:`scipy.interpolate.make_interp_spline`.

        Returns
        -------
        bspline : :class:`scipy.interpolate.BSpline`
            A BSpline object constructed from the specified data.
        """
        from scipy.interpolate import BSpline, make_interp_spline

        if isinstance(key, str) and (key.casefold() == "tan" or key.casefold() == "sag"):
            raise NotImplementedError(
                f"Constructing splines for all '{key}' data at once not yet supported. Call "
                "this method in a loop over the fields instead."
            )

        if ax := kwargs.pop("axis", None):
            logger.warning("Ignoring 'axis=%s' argument as this is determined automatically.", ax)

        fnames = tuple((f.name for f in self.metadata.fields))
        axis = 0
        if isinstance(key, (Field, FieldData)) or (
            isinstance(key, str) and (key in fnames or key.casefold() == "diff_lim")
        ):
            # output is two arrays (tan, sag) in this case
            axis = 1

        spl: BSpline = make_interp_spline(self._x, self[key], axis=axis, **kwargs)
        return spl

    @auto_process_figure()
    def plot(
        self,
        fig=None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        logx: bool = False,
        logy: bool = False,
        cmap: str = None,
        tight_autoscale: bool = True,
        grid_alpha=0.5,
    ):
        """Plot the MTF versus spatial frequency output results on a single figure.

        .. note ::

            See :meth:`.Output.plot` for details on the arguments `fig`, `title`, `show`; and
            on the return values.

        Parameters
        ----------
        logx : bool
            Whether to use a log-scale on the x-axis.

            Default: False

        logy : bool
            Whether to use a log-scale on the y-axis.

            Default: False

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

        fig, ax = get_fig_ax(fig)

        plot_func = ax.plot
        if logx and logy:
            plot_func = ax.loglog
        elif logx:
            plot_func = ax.semilogx
        elif logy:
            plot_func = ax.semilogy

        has_diff_lim = getattr(self.metadata, "includes_diff_lim", False)
        cmap = cm.get_cmap(cmap, int(len(self._y.dtype.names) / 2) - int(has_diff_lim))
        colors = []
        if has_diff_lim:
            colors.append("k")
        colors.extend([cmap(i) for i in range(cmap.N)])

        p_iter = iter(self._y.dtype.names)
        legend_elements = []
        for (tan, sag), label, color in zip(zip(p_iter, p_iter), self._labels, colors):
            plot_func(self._x, self._y[tan], color=color, ls="-")
            plot_func(self._x, self._y[sag], color=color, ls="--")
            legend_elements.extend(
                (
                    Line2D([0], [0], color=color, lw=3, label=label),
                    Line2D([0], [0], color=color, lw=2, linestyle="-", label="  Tangential"),
                    Line2D([0], [0], color=color, lw=2, linestyle="--", label="  Sagittal"),
                )
            )

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        ax.legend(handles=legend_elements)

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        ax.grid(which="both", axis="both", alpha=grid_alpha)
        ax.autoscale(enable=True, tight=tight_autoscale)

        return fig, ax


##### FFT-MTF #####


@dataclass(frozen=True)
class FftMtfExecMetadata(BaseMtfExecMetadata):
    """FFT-MTF analysis execution metadata."""

    surf_info: BasicComponentInfo
    mtf_type: Literal["modulation", "real", "imag", "phase", "square"]
    includes_diff_lim: bool

    _name_formatter = {
        **BaseMtfExecMetadata._name_formatter,
        "surf_info": "Surface",
        "mtf_type": "Response Type",
        "includes_diff_lim": "Diff. Lim. Data",
    }

    _value_formatter = {
        **BaseMtfExecMetadata._value_formatter,
        "mtf_type": lambda v: v.capitalize(),
    }

    _exclude_from_title = (
        *BaseMtfExecMetadata._exclude_from_title,
        "surf_info",
        "includes_diff_lim",
    )

    _title_base_levels: ClassVar[int] = 1


class FftMtfOutput(BaseMtfOutput):
    """Analysis results class for FFT-MTF analysis executions."""

    def __init__(self, TheResults, metadata: FftMtfExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults, analysis_type=AnalysisType.FftMtf, metadata=metadata, *args, **kwargs
        )

    def __getitem__(self, key: Field | FieldData | str):
        """Get MTF data array(s) by field object or identifying name."""
        if isinstance(key, str) and key.casefold() == "diff_lim":
            if not self.has_diff_lim_data:
                raise ValueError("This FFT-MTF output does not contain diffraction limited data.")

            y = self.y
            return np.array([y["diff_lim_tan"], y["diff_lim_sag"]])

        return super().__getitem__(key)

    @property
    def metadata(self) -> FftMtfExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def description(self) -> str:
        """A brief description of what this FFT-MTF output represents."""
        return (
            f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic MTF "
            f"at Surface: {self.metadata.surf_info.label}"
        )

    @property
    def has_diff_lim_data(self) -> bool:
        """Whether the output holds MTF data for the diffraction limited case."""
        return self.metadata.includes_diff_lim


##### Huygens MTF #####


@dataclass(frozen=True)
class HuygensMtfExecMetadata(BaseMtfExecMetadata):
    """Huygens MTF analysis execution metadata."""

    _title_base_levels: ClassVar[int] = 1


class HuygensMtfOutput(BaseMtfOutput):
    """Analysis results class for Huygens MTF analysis executions."""

    def __init__(self, TheResults, metadata: HuygensMtfExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.HuygensMtf,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def metadata(self) -> HuygensMtfExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def description(self) -> str:
        """A brief description of what this Huygens MTF output represents."""
        return f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic Diffraction MTF"


##### Geometric MTF #####


@dataclass(frozen=True)
class GeometricMtfExecMetadata(BaseMtfExecMetadata):
    """Geometric MTF analysis execution metadata."""

    mult_by_diff_lim: bool
    scattered_rays: bool

    _name_formatter = {
        **BaseMtfExecMetadata._name_formatter,
        "mult_by_diff_lim": "Diff. Lim. Scaled",
        "scattered_rays": "Ray Scattering",
    }

    _exclude_from_title = (
        *BaseMtfExecMetadata._exclude_from_title,
        "mult_by_diff_lim",
    )

    _title_base_levels: ClassVar[int] = 1


class GeometricMtfOutput(BaseMtfOutput):
    """Analysis results class for Geometric MTF analysis executions."""

    def __init__(self, TheResults, metadata: GeometricMtfExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.GeometricMtf,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def metadata(self) -> GeometricMtfExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def description(self) -> str:
        """A brief description of what this Geometric MTF output represents."""
        pre = ""
        if self.metadata.mult_by_diff_lim:
            pre = "Diff. Lim. Scaled "
        return pre + f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic Geometric MTF"
