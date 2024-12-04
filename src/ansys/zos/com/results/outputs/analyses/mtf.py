"""MTF output classes."""

from dataclasses import dataclass
import logging
from typing import Literal

import numpy as np

from .... import Quantity, Unit
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field
from ....sysdata.wavelength import Wavelength
from ....utilities._error_messages import _REQUIRES_SCIPY_MSG
from ....utilities.plotting import auto_process_figure
from ....utilities.strings import make_flag_str
from .generic import AnalysisOutput

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class _BaseMtfExecMetadata:
    fields: tuple[Field]
    waves: tuple[Wavelength]
    used_pol: bool
    mtf_units: Unit


class BaseMtfOutput(AnalysisOutput):
    """Base class for MTF versus spatial frequency output analysis executions."""

    __xlabel = "Spatial frequency"
    __ylabel = "Modulus of the OTF"

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: _BaseMtfExecMetadata,
        key: str = None,
        label: str = None,
    ):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, key, label)
        self._metadata = metadata

        self._field_names = tuple(field.name for field in self._metadata.fields)
        self._wave_values = tuple(wave.value for wave in self._metadata.waves)

        dtypes = []
        self._labels = []
        own_label = f" [{self.label}]" if self.label else ""
        if getattr(self._metadata, "includes_diff_lim", False):
            dtypes = [("diff_lim_tan", float), ("diff_lim_sag", float)]
            self._labels = ["Diff. Lim." + own_label]
        for field in self._metadata.fields:
            dtypes.append((f"{field.name}_tan", float))
            dtypes.append((f"{field.name}_sag", float))
            self._labels.append(
                f"{field.name}: $(x, y)$ = ({field.x:.3f~P}, {field.y:.3f~P})" + own_label
            )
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

    def __getitem__(self, key: Field | str):
        """Get MTF data array(s) by field object or identifying name."""
        if not isinstance(key, (Field, str)):
            raise TypeError("Expected key to be a Field object or a string.")

        y = self.y

        if isinstance(key, Field):
            key = key.name

        if name := next((f for f in self._field_names if f == key), None):
            return np.array([y[f"{name}_tan"], y[f"{name}_sag"]])

        if key in y.dtype.names:
            return y[key]

        if key.casefold() == "tan":
            return self.tan
        if key.casefold() == "sag":
            return self.sag

        raise ValueError(f"Invalid key string: '{key}'")

    @property
    def title(self) -> str:
        """Title of the MTF output."""
        return f"""{self.description}
Wavelengths: {", ".join(f"{wave:.3f~P}" for wave in self._wave_values)}
Polarization: {make_flag_str(self._metadata.used_pol)}"""

    @property
    def keys(self) -> tuple[str]:
        """The keys identifying each column of the underlying structured array of results."""
        return self._y.dtype.names

    @property
    def is_polychromatic(self) -> bool:
        """Whether the output represents polychromatic MTF data."""
        return len(self._metadata.waves) > 1

    @property
    def sag(self):
        """An array mapping field names to sagittal MTF data."""
        dtypes = []
        if getattr(self._metadata, "includes_diff_lim", False):
            dtypes = [("diff_lim", float)]
        for fname in self._field_names:
            dtypes.append((fname, float))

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
        if getattr(self._metadata, "includes_diff_lim", False):
            dtypes = [("diff_lim", float)]
        for fname in self._field_names:
            dtypes.append((fname, float))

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
        return Quantity(self._x.copy(), self._metadata.mtf_units)

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        mtf_u_str = f"{self._metadata.mtf_units:~P}".replace("1/", "cycles/")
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
        return self._metadata.mtf_units

    @property
    def units_y(self) -> Unit:
        """Units of the y (MTF) data (always dimensionless)."""
        return Unit("")

    def _ipython_key_completions_(self):
        return self._field_names + ("tan", "sag") + self._y.dtype.names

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

    def get(self, key: Field | str):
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

    def has_field_data(self, field: Field | str) -> bool:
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
        if isinstance(field, Field):
            field = field.name

        return any(fname == field for fname in self._field_names)

    def make_spline(self, key: Field | str, **kwargs):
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
        try:
            from scipy.interpolate import BSpline, make_interp_spline
        except ImportError:
            raise RuntimeError(_REQUIRES_SCIPY_MSG)

        if isinstance(key, str) and (key.casefold() == "tan" or key.casefold() == "sag"):
            raise NotImplementedError(
                f"Constructing splines for all '{key}' data at once not yet supported. Call "
                "this method in a loop over the fields instead."
            )

        if ax := kwargs.pop("axis", None):
            logger.warning("Ignoring 'axis=%s' argument as this is determined automatically.", ax)

        axis = 0
        if isinstance(key, Field) or (
            isinstance(key, str) and (key in self._field_names or key.casefold() == "diff_lim")
        ):
            # output is two arrays (tan, sag) in this case
            axis = 1

        spl: BSpline = make_interp_spline(self._x, self[key], axis=axis, **kwargs)
        return spl

    @auto_process_figure()
    def plot(
        self,
        fig=None,
        title: str | bool = None,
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
        import matplotlib.pyplot as plt

        if fig is None:
            fig, ax = plt.subplots()
        else:
            if not isinstance(fig, plt.Figure):
                raise TypeError()
            ax = fig.gca()

        plot_func = ax.plot
        if logx and logy:
            plot_func = ax.loglog
        elif logx:
            plot_func = ax.semilogx
        elif logy:
            plot_func = ax.semilogy

        has_diff_lim = getattr(self._metadata, "includes_diff_lim", False)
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

        if title is None or title == True:
            title = self.title
        if title:
            ax.set_title(title)

        ax.grid(which="both", axis="both", alpha=grid_alpha)
        ax.autoscale(enable=True, tight=tight_autoscale)

        return fig, ax


##### FFT-MTF #####


@dataclass(frozen=True)
class _FftMtfExecMetadata(_BaseMtfExecMetadata):
    surf_name: str
    mtf_type: str
    includes_diff_lim: bool


class FftMtfOutput(BaseMtfOutput):
    """Analysis results class for FFT-MTF analysis executions."""

    def __init__(
        self, TheResults, metadata: _FftMtfExecMetadata, key: str = None, label: str = None
    ):
        """Construct the output."""
        super().__init__(
            TheResults, analysis_type=AnalysisType.FftMtf, metadata=metadata, key=key, label=label
        )
        self._metadata: _FftMtfExecMetadata = self._metadata

    def __getitem__(self, key: Field | str):
        """Get MTF data array(s) by field object or identifying name."""
        if isinstance(key, str) and key.casefold() == "diff_lim":
            if not self.has_diff_lim_data:
                raise ValueError("This FFT-MTF output does not contain diffraction limited data.")

            y = self.y
            return np.array([y["diff_lim_tan"], y["diff_lim_sag"]])

        return super().__getitem__(key)

    @property
    def description(self) -> str:
        """A brief description of what this FFT-MTF output represents."""
        return f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic MTF at Surface: {self._metadata.surf_name}"

    @property
    def title(self) -> str:
        """Title of the FFT-MTF output."""
        return super().title + f"\nResponse Type: {self.mtf_type.capitalize()}"

    @property
    def has_diff_lim_data(self) -> bool:
        """Whether the output holds MTF data for the diffraction limited case."""
        return self._metadata.includes_diff_lim

    @property
    def mtf_type(self) -> Literal["modulation", "real", "imag", "phase", "square"]:
        """Type of response the output data correspond to."""
        return self._metadata.mtf_type


##### Huygens MTF #####


@dataclass(frozen=True)
class _HuygensMtfExecMetadata(_BaseMtfExecMetadata):
    pass


class HuygensMtfOutput(BaseMtfOutput):
    """Analysis results class for Huygens MTF analysis executions."""

    def __init__(
        self, TheResults, metadata: _HuygensMtfExecMetadata, key: str = None, label: str = None
    ):
        """Construct the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.HuygensMtf,
            metadata=metadata,
            key=key,
            label=label,
        )
        self._metadata: _HuygensMtfExecMetadata = self._metadata

    @property
    def description(self) -> str:
        """A brief description of what this Huygens MTF output represents."""
        return f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic Diffraction MTF"


##### Geometric MTF #####


@dataclass(frozen=True)
class _GeometricMtfExecMetadata(_BaseMtfExecMetadata):
    mult_by_diff_lim: bool
    scattered_rays: bool


class GeometricMtfOutput(BaseMtfOutput):
    """Analysis results class for Geometric MTF analysis executions."""

    def __init__(
        self, TheResults, metadata: _GeometricMtfExecMetadata, key: str = None, label: str = None
    ):
        """Construct the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.GeometricMtf,
            metadata=metadata,
            key=key,
            label=label,
        )
        self._metadata: _GeometricMtfExecMetadata = self._metadata

    @property
    def description(self) -> str:
        """A brief description of what this Geometric MTF output represents."""
        pre = ""
        if self._metadata.mult_by_diff_lim:
            pre = "Diff. Lim. Scaled "
        return pre + f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic Geometric MTF"

    @property
    def title(self) -> str:
        """Title of the Huygens MTF output."""
        return super().title + f"\nRay Scattering: {make_flag_str(self._metadata.scattered_rays)}"
