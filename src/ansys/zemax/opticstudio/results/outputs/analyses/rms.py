"""RMS output classes."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Literal, Optional, Union, cast

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity, Unit
from ...._typing import TypeVar
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field, FieldData
from ....sysdata.wavelength import Wavelength, WavelengthData
from ....utilities._type_aliases import DoubleArrayQuantityTy, StructArrayQuantityTy
from ....utilities.plotting import auto_process_figure, get_fig_ax, has_dark_background
from ....utilities.reqs import requires_package
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure


@dataclass(frozen=True, eq=False)
class BaseRmsExecMetadata(BaseExecMetadata):
    """Base metadata for RMS analysis executions."""

    data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"]
    refer_to: Literal["chief", "centroid"]
    includes_diff_lim: bool
    used_pol: bool

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "refer_to": "Reference",
        "includes_diff_lim": "Diff. Lim Data",
        "used_pol": "Polarization",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "data_type": lambda v: v.capitalize(),
        "refer_to": lambda v: v.capitalize(),
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("data_type", "includes_diff_lim")


T_RmsExecMetaData = TypeVar("T_RmsExecMetaData", bound=BaseRmsExecMetadata, default=BaseRmsExecMetadata)


class BaseRmsOutput(AnalysisOutput[T_RmsExecMetaData]):
    """Base class for RMS output analysis executions."""

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: T_RmsExecMetaData,
        *args,
        **kwargs,
    ):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)

        assert len(self.TheResults.DataSeries) == 1
        Series = self.TheResults.DataSeries[0]

        self._x: DoubleArrayQuantityTy = Quantity(np.array(Series.XData.Data), self.units_x)
        num_points = self._x.m.size
        assert Series.YData.Rows == num_points

    def __getitem__(self, key) -> DoubleArrayQuantityTy:
        """Get RMS data array by identifying name."""
        raise NotImplementedError()

    @property
    def has_diff_lim_data(self) -> bool:
        """Whether the output holds RMS response data for the diffraction limited case."""
        return self.metadata.includes_diff_lim

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The field values."""
        return self._x.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        if self.metadata.data_type == "wavefront":
            units = " [Waves]"
        elif self.metadata.data_type == "strehl":
            units = ""
        else:
            units = f" [{self.units_y:~P}]"
        return f"RMS {self.metadata.data_type.capitalize()}" + units

    @property
    def units_y(self) -> PlainUnit:
        """Units of the y (RMS) data."""
        match self.metadata.data_type:
            case "wavefront" | "strehl":
                return Unit("")  # dimensionless
            case "spot" | "xspot" | "yspot":
                return Unit("um")

    @requires_package("scipy", opt_group="sci-extra")
    def make_spline(self, key, **kwargs):
        """Construct an interpolating B-spline for the results corresponding to `key`.

        Parameters
        ----------
        key : | str
            Name of a data entry.

        kwargs : Keyword Arguments
            Optional arguments to forward to :func:`scipy.interpolate.make_interp_spline`.

        Returns
        -------
        bspline : :class:`scipy.interpolate.BSpline`
            A BSpline object constructed from the specified data.
        """
        from scipy.interpolate import BSpline, make_interp_spline

        spl = make_interp_spline(self._x.m, self[key].m, **kwargs)
        return cast(BSpline, spl)


@dataclass(frozen=True, eq=False)
class BaseRmsWithFieldKeyExecMetadata(BaseRmsExecMetadata):
    """Base execution metadata for RMS analyses with series by fields."""

    fields: dict[str, FieldData]

    _exclude_from_title = (
        *BaseRmsExecMetadata._exclude_from_title,
        "fields",
    )


T_RmsFieldKeyExecMetaData = TypeVar(
    "T_RmsFieldKeyExecMetaData",
    bound=BaseRmsWithFieldKeyExecMetadata,
    default=BaseRmsWithFieldKeyExecMetadata,
)


class BaseRmsFieldKeyOutput(BaseRmsOutput[T_RmsFieldKeyExecMetaData]):
    """Base class for RMS output analysis executions with data series by fields."""

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: T_RmsFieldKeyExecMetaData,
        *args,
        **kwargs,
    ):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)
        has_diff_lim = self.metadata.includes_diff_lim

        dtypes = []
        for field in self.metadata.fields:
            dtypes.append((field, float))
        if has_diff_lim:
            dtypes.append(("diff_lim", float))
        dtypes = np.dtype(dtypes)

        Series = self.TheResults.DataSeries[0]

        assert Series.YData.Cols == len(self.metadata.fields) + int(has_diff_lim)
        y = np.zeros(self._x.m.size, dtype=dtypes)

        ydata = np.array(Series.YData.Data)
        for i, field_name in enumerate(dtypes.names):  # pyright: ignore[reportArgumentType]
            y[field_name][:] = ydata[:, i]

        self._y: StructArrayQuantityTy = Quantity(y, self.units_y)

    def __getitem__(self, key: Field | str) -> DoubleArrayQuantityTy:
        """Get RMS data array by field object or identifying name.

        Parameters
        ----------
        key : :class:`.Field` | str
            This can be: a field object or the name of a field, or "diff_lim"
            for diffraction limited data (if held).

        Returns
        -------
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The array containing the relevant data, as outlined above.

        Raises
        ------
        KeyError
            If `key` is a string that does not correspond to any valid entry in the output.
        """
        if not isinstance(key, (Field, str)):
            raise TypeError("Expected key to be a Field object or a string.")

        y = self.y

        if isinstance(key, Field):
            return y[key.name]  # pyright: ignore[reportIndexIssue]

        if key in self.keys():
            return y[key]  # pyright: ignore[reportIndexIssue]

        if key.casefold() == "diff_lim":
            if not self.has_diff_lim_data:
                raise KeyError("This RMS vs. Wavelength output does not contain diffraction limited data.")

            return y["diff_lim"]  # pyright: ignore[reportIndexIssue]

        raise KeyError(f"Invalid key string: {key}")

    @property
    def labels(self) -> list[str]:
        """A list of labels for each field."""
        own_label = f" [{self.name}]" if self.name else ""

        labels = []
        for fdata in self.metadata.fields.values():
            labels.append(fdata.description + own_label)
        if self.metadata.includes_diff_lim:
            labels.append("Diff. Lim." + own_label)
        return labels

    @property
    def y(self) -> StructArrayQuantityTy:
        """The RMS data values as a structured :class:`numpy.ndarray`."""
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    def get(self, key: Field | str) -> DoubleArrayQuantityTy | None:
        """Retrieve the RMS data for a given field, or other identifying name.

        Parameters
        ----------
        key : :class:`.Field` | str
            This can be: a field object or the name of a field, or "diff_lim"
            for diffraction limited data (if held).

        Returns
        -------
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The array containing the relevant data, as outlined above. If the output does
            not hold data corresponding to `key`, then `None` will be returned instead.
        """
        try:
            return self[key]
        except KeyError:
            return None

    def has_field_data(self, field: Field | str) -> bool:
        """Check whether the output holds RMS data for the specified field / field-name.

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

    def keys(self) -> tuple[str, ...]:
        """Retrieve the entry names of the structured array :attr:`.BaseRmsFieldKeyOutput.y`."""
        return self._y.m.dtype.names or ()

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        maybe_dl = ("diff_lim",) if self.has_diff_lim_data else ()
        return self.keys() + maybe_dl

    def _pre_cycle_or_scan_plot_hook(self, param_name: str):
        fig, ax = get_fig_ax()
        ax = fig.gca()

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        return fig

    def __cycle_or_scan_plot_hook_base(self, fig: "Figure", color: tuple[float, float, float, float]):
        ax = fig.gca()

        field_name = self.keys()[0]
        ax.plot(self._x.m, self._y.m[field_name], color=color)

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
    ) -> tuple["Figure", "Axes"]:
        """Plot the RMS output results on a single figure.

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

        ax : :class:`matplotlib.Axes`
            The corresponding axes object(s).
        """
        from matplotlib.axes import Axes
        import matplotlib.pyplot as plt

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        cmap_ = plt.get_cmap(cmap, len(self.keys()) - int(self.has_diff_lim_data))
        colors: list[tuple[float, float, float, float] | str] = [cmap_(i) for i in range(cmap_.N)]
        if self.has_diff_lim_data:
            colors.append("gray")

        for field_name, label, color in zip(self.keys(), self.labels, colors):
            if field_name == "diff_lim":
                ls = "--"
            else:
                ls = "-"
            ax.plot(self._x.m, self._y.m[field_name], color=color, label=label, ls=ls)

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        ax.legend()

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        ax.autoscale(enable=True, tight=tight_autoscale)

        return fig, ax


##### RMS vs Field #####


@dataclass(frozen=True, eq=False)
class RmsFieldExecMetadata(BaseRmsExecMetadata):
    """RMS vs Field analysis execution metadata."""

    waves: dict[str, WavelengthData]
    orientation: Literal["-x", "+x", "-y", "+y"]

    _name_formatter = {
        **BaseRmsExecMetadata._name_formatter,
        "waves": "Wavelengths",
    }

    _exclude_from_title = (*BaseRmsExecMetadata._exclude_from_title, "waves")

    _title_base_levels: ClassVar[int] = 1


class RmsFieldOutput(BaseRmsOutput[RmsFieldExecMetadata]):
    """Analysis results class for RMS vs Field analysis executions."""

    def __init__(self, TheResults, metadata: RmsFieldExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(TheResults, analysis_type=AnalysisType.RMSField, metadata=metadata, *args, **kwargs)
        nwaves = len(self.metadata.waves)
        has_diff_lim = self.metadata.includes_diff_lim

        dtypes = []
        if self.has_poly_data:
            dtypes.append(("poly", float))
        for wave in self.metadata.waves:
            dtypes.append((wave, float))
        if has_diff_lim:
            dtypes.append(("diff_lim", float))
        dtypes = np.dtype(dtypes)

        Series = self.TheResults.DataSeries[0]

        assert Series.YData.Cols == nwaves + int(has_diff_lim) + int(self.has_poly_data)
        y = np.zeros(self._x.m.size, dtype=dtypes)

        ydata = np.array(Series.YData.Data)
        for i, wave_name in enumerate(dtypes.names):  # pyright: ignore[reportArgumentType]
            y[wave_name][:] = ydata[:, i]

        self.__y: StructArrayQuantityTy = Quantity(y, self.units_y)

    def __getitem__(self, key: Wavelength | str) -> DoubleArrayQuantityTy:
        """Get RMS data array by wavelength object or identifying name.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            This can be: a wavelength object, the name of a wavelength, "diff_lim"
            for diffraction limited data (if held), or "poly" for poly-chromatic
            data (if applicable).

        Returns
        -------
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The array containing the relevant data, as outlined above.

        Raises
        ------
        KeyError
            If `key` is a string that does not correspond to any valid entry in the output.
        TypeError
            If `key` is not a :class:`.Wavelength` object or a string.
        """
        if not isinstance(key, (Wavelength, str)):
            raise TypeError("Expected key to be a Wavelength object or a string.")

        y = self.y

        if isinstance(key, Wavelength):
            return y[key.name]  # pyright: ignore[reportIndexIssue]

        if key in self.keys():
            return y[key]  # pyright: ignore[reportIndexIssue]

        if key.casefold() == "diff_lim":
            if not self.has_diff_lim_data:
                raise KeyError("This RMS vs. Field output does not contain diffraction limited data.")

            return y["diff_lim"]  # pyright: ignore[reportIndexIssue]
        if key.casefold() == "poly":
            if not self.has_poly_data:
                raise KeyError("This RMS vs. Field output does not contain polychromatic data.")

            return y["poly"]  # pyright: ignore[reportIndexIssue]

        raise KeyError(f"Invalid key string: {key}")

    @property
    def labels(self) -> list[str]:
        """A list of labels for each wavelength."""
        own_label = f" [{self.name}]" if self.name else ""

        labels = []
        if self.has_poly_data:
            labels.append("Polychromatic" + own_label)
        for wdata in self.metadata.waves.values():
            labels.append(wdata.description + own_label)
        if self.metadata.includes_diff_lim:
            labels.append("Diff. Lim." + own_label)
        return labels

    @property
    def description(self) -> str:
        """A brief description of what this RMS vs Field output represents."""
        return f"RMS {self.metadata.data_type.capitalize()} versus Field Angle"

    @property
    def has_poly_data(self) -> bool:
        """Whether the output holds RMS response data for the polychromatic case."""
        return len(self.metadata.waves) > 1

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return f"{self.metadata.orientation.upper()} Field [{self.units_x:~P}]"

    @property
    def y(self) -> StructArrayQuantityTy:
        """The RMS data values as a structured :class:`numpy.ndarray`."""
        return self.__y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x (field) data."""
        return Unit("degrees")

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        maybe_dl = ("diff_lim",) if self.has_diff_lim_data else ()
        maybe_poly = ("poly",) if self.has_poly_data else ()
        return self.keys() + maybe_dl + maybe_poly

    def _pre_cycle_or_scan_plot_hook(self, param_name: str):
        fig, ax = get_fig_ax()
        ax = fig.gca()

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        return fig

    def __cycle_or_scan_plot_hook_base(self, fig: "Figure", color: tuple[float, float, float, float]):
        ax = fig.gca()

        wave_name = self.keys()[0]
        ax.plot(self._x.m, self.__y.m[wave_name], color=color)

    def _cycle_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamCycleSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def _scan_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamScanSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def get(self, key: Wavelength | str) -> DoubleArrayQuantityTy | None:
        """Retrieve the RMS data for a given wavelength, or other identifying name.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            This can be: a wavelength object, the name of a wavelength, "diff_lim"
            for diffraction limited data (if held), or "poly" for poly-chromatic
            data (if applicable).

        Returns
        -------
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The array containing the relevant data, as outlined above. If the output does
            not hold data corresponding to `key`, then `None` will be returned instead.
        """
        try:
            return self[key]
        except KeyError:
            return None

    def has_wave_data(self, wave: Wavelength | str) -> bool:
        """Check whether the output holds RMS data for the specified wavelength / wave-name.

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

        return wave in self.keys()

    def keys(self) -> tuple[str, ...]:
        """Retrieve the entry names of the structured array :attr:`.RmsFieldOutput.y`."""
        return self.__y.m.dtype.names or ()

    def make_spline(self, key: Wavelength | str, **kwargs):
        """Construct an interpolating B-spline for the results corresponding to `key`.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            This can be: a wavelength object, the name of a wavelength, "diff_lim"
            for diffraction limited data (if held), or "poly" for poly-chromatic
            data (if applicable).

        kwargs : Keyword Arguments
            Optional arguments to forward to :func:`scipy.interpolate.make_interp_spline`.

        Returns
        -------
        bspline : :class:`scipy.interpolate.BSpline`
            A BSpline object constructed from the specified data.

        Examples
        --------
        Run an RMS vs. Field analysis; get the x data, and y data for the primary
        wavelength; construct a B-spline for these data; plot the results:

        .. jupyter-execute::

            import ansys.zemax.opticstudio as zmx
            import matplotlib.pyplot as plt
            import numpy as np

            with zmx.launch_zos() as zos:
                zos.load_sample("Sequential/Objectives/Double Gauss 28 degree field")
                opsys: zmx.typing.SeqSystem = zos.primary_system

                # Run a RMS vs. Field analysis with default settings
                out = opsys.analyses.run_rms_field()

                x = out.x
                y = out[opsys.primary_wavelength]  # get RMS data for primary wavelength

                fig, (ax, ax_d) = plt.subplots(nrows=2, sharex=True)

                ax.plot(x.m, y.m, 'o', label="Data")  # using .m as x, y are Quantity objects

                # Define new x space (the field angles) with 10x as many points
                x_new = np.linspace(x.min(), x.max(), x.size * 10)

                # Construct the B-spline for data at the primary wavelength...
                y_spl = out.make_spline(opsys.primary_wavelength)

                # ... and evaluate the spline at these points
                y_new = y_spl(x_new.m)  # again using .m as x_new will also be a Quantity

                ax.plot(x_new.m, y_new, '-', label="B-spline")
                ax.legend()
                ax.set_ylabel(out.ylabel)

                # Can also easily compute derivatives from spline
                dy_new = y_spl(x_new.m, nu=1)  # 1st derivative

                ax_d.plot(x_new.m, dy_new, '--', label="1st derivative")
                ax_d.legend()
                ax_d.set_ylabel(f"dRMS {out.metadata.data_type.capitalize()}/dField [Waves/deg]")
                ax_d.set_xlabel(out.xlabel)

                fig.set_size_inches(1.5 * fig.get_size_inches())
        """
        return super().make_spline(key, **kwargs)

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
    ) -> tuple["Figure", "Axes"]:
        """Plot the RMS vs Field output results on a single figure.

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

        ax : :class:`matplotlib.Axes`
            The corresponding axes object(s).
        """
        from matplotlib.axes import Axes
        import matplotlib.pyplot as plt

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        y = self.__y.m
        num_entries = len(self.keys()) - int(self.has_poly_data) - int(self.has_diff_lim_data)
        cmap_ = plt.get_cmap(cmap, num_entries)
        colors = []
        if self.has_poly_data:
            colors.append("w" if has_dark_background() else "k")
        colors.extend([cmap_(i) for i in range(cmap_.N)])
        if self.has_diff_lim_data:
            colors.append("gray")

        default_lw = plt.rcParams["lines.linewidth"]
        for wave_name, label, color in zip(self.keys(), self.labels, colors):
            lw = 2 * default_lw if wave_name == "poly" else default_lw
            if wave_name == "diff_lim":
                ls = "--"
            else:
                ls = "-"
            ax.plot(self._x.m, y[wave_name], color=color, label=label, lw=lw, ls=ls)

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        ax.legend()

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        ax.autoscale(enable=True, tight=tight_autoscale)

        return fig, ax


##### RMS vs Wavelength #####


@dataclass(frozen=True, eq=False)
class RmsWaveExecMetadata(BaseRmsWithFieldKeyExecMetadata):
    """RMS vs Wavelength analysis execution metadata."""

    _title_base_levels: ClassVar[int] = 2


class RmsWavelengthOutput(BaseRmsFieldKeyOutput[RmsWaveExecMetadata]):
    """Analysis results class for RMS vs Wavelength analysis executions."""

    def __init__(self, TheResults, metadata: RmsWaveExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.RMSLambdaDiagram,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this RMS vs Wavelength output represents."""
        return f"RMS {self.metadata.data_type.capitalize()} versus Wavelength"

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return f"Wavelength [{self.units_x:~P}]"

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x (wavelength) data."""
        return Unit("um")


##### RMS vs Focus #####


@dataclass(frozen=True, eq=False)
class RmsFocusExecMetadata(BaseRmsWithFieldKeyExecMetadata):
    """RMS vs Focus analysis execution metadata."""

    waves: dict[str, WavelengthData]
    defocus_units: PlainUnit

    _name_formatter = {
        **BaseRmsWithFieldKeyExecMetadata._name_formatter,
        "waves": "Wavelengths",
    }

    _exclude_from_title = (*BaseRmsWithFieldKeyExecMetadata._exclude_from_title, "defocus_units")

    _title_base_levels: ClassVar[int] = 2


class RmsFocusOutput(BaseRmsFieldKeyOutput[RmsFocusExecMetadata]):
    """Analysis results class for RMS vs Focus analysis executions."""

    def __init__(self, TheResults, metadata: RmsFocusExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.RMSFocus,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this RMS vs Focus output represents."""
        dt = self.metadata.data_type.capitalize()
        return f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic RMS {dt} versus Focus"

    @property
    def is_polychromatic(self) -> bool:
        """Whether the output represents polychromatic MTF data."""
        return len(self.metadata.waves) > 1

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return f"Defocus [{self.units_x:~P}]"

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x (defocus) data."""
        return self.metadata.defocus_units
