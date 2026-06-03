"""MTF output classes."""

from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING, ClassVar, Literal, Optional, Union

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity, Unit
from ...._typing import TypeVar
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field, FieldData
from ....sysdata.wavelength import WavelengthData
from ....utilities._type_aliases import (
    DoubleArrayQuantityTy,
    DoubleOrStructArrayQuantityTy,
    RealQuantityTy,
    StructArrayQuantityTy,
)
from ....utilities.misc import batched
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
class BaseMtfExecMetadata(BaseExecMetadata):
    """Base metadata for MTF analysis executions."""

    fields: dict[str, FieldData]
    waves: dict[str, WavelengthData]
    used_pol: bool
    mtf_units: PlainUnit

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "waves": "Wavelengths",
        "used_pol": "Polarization",
        "mtf_units": "Spatial Frequency Units",
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("fields", "mtf_units")


T_MtfExecMetaData = TypeVar("T_MtfExecMetaData", bound=BaseMtfExecMetadata, default=BaseMtfExecMetadata)


class BaseMtfOutput(AnalysisOutput[T_MtfExecMetaData]):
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
        if getattr(self.metadata, "includes_diff_lim", False):
            dtypes = [("diff_lim_tan", float), ("diff_lim_sag", float)]
        for field_name in self.metadata.fields:
            dtypes.append((f"{field_name}_tan", float))
            dtypes.append((f"{field_name}_sag", float))
        dtypes = np.dtype(dtypes)
        assert dtypes.names is not None

        self._x: DoubleArrayQuantityTy = Quantity(np.array(self.TheResults.DataSeries[0].XData.Data), self.units_x)
        num_points = self._x.m.size
        y = np.zeros(num_points, dtype=dtypes)

        for (tan, sag), Series in zip(batched(dtypes.names, 2), self.TheResults.DataSeries):
            assert np.allclose(self._x.m, np.array(Series.XData.Data))
            assert Series.YData.Rows == num_points
            assert Series.YData.Cols == 2

            ydata = np.array(Series.YData.Data)
            y[tan][:] = ydata[:, 0]
            y[sag][:] = ydata[:, 1]

        self._y: StructArrayQuantityTy = Quantity(y, self.units_y)

    def __getitem__(self, key: Field | str) -> DoubleOrStructArrayQuantityTy:
        """Get MTF data array(s) by field object or identifying name.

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
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The array(s) containing the relevant data, as outlined above.

        Raises
        ------
        KeyError
            If `key` is a string that does not match any of the expected formats, or if it
            is a field object whose name does not match any of the fields in this output.
        TypeError
            If `key` is not a string or a field object.
        ValueError
            If `key` is None. This likely indicates that the 'get_field' method was used with an invalid input.
        """
        if key is None:
            raise ValueError(
                "Key cannot be None. This likely indicates that you used "
                "the 'get_field' method with an invalid input."
            )

        if not isinstance(key, (Field, str)):
            raise TypeError("Expected key to be a Field object or a string.")

        y = self.y

        if isinstance(key, Field):
            key = key.name

        if key in self.metadata.fields:
            ym = y.m
            y_tan, y_sag = ym[f"{key}_tan"], ym[f"{key}_sag"]
            return Quantity(np.array([y_tan, y_sag]), self.units_y)

        if key in self.keys():
            return y[key]  # pyright: ignore[reportIndexIssue]

        if key.casefold() == "tan":
            return self.tan
        if key.casefold() == "sag":
            return self.sag

        raise KeyError(f"Invalid key string: '{key}'")

    @property
    def labels(self) -> list[str]:
        """A list of labels for each field."""
        own_label = f" [{self.name}]" if self.name else ""

        labels = []
        if getattr(self.metadata, "includes_diff_lim", False):
            labels.append("Diff. Lim." + own_label)
        for field_data in self.metadata.fields.values():
            labels.append(field_data.description + own_label)
        return labels

    @property
    def is_polychromatic(self) -> bool:
        """Whether the output represents polychromatic MTF data."""
        return len(self.metadata.waves) > 1

    @property
    def sag(self) -> DoubleOrStructArrayQuantityTy:
        """An array mapping field names to sagittal MTF data."""
        dtypes = []
        if getattr(self.metadata, "includes_diff_lim", False):
            dtypes = [("diff_lim", float)]
        for fld in self.metadata.fields:
            dtypes.append((fld, float))

        if len(dtypes) == 1:  # just one field, return a standard array of the data
            name, _ = dtypes[0]
            return self.y[f"{name}_sag"]  # pyright: ignore[reportIndexIssue]

        dtypes = np.dtype(dtypes)
        arr = np.zeros(self._x.m.size, dtype=dtypes)
        for name in dtypes.names:  # pyright: ignore[reportOptionalIterable]
            arr[name][:] = self._y.m[f"{name}_sag"]
        return Quantity(arr, self.units_y)

    @property
    def tan(self) -> DoubleOrStructArrayQuantityTy:
        """An array mapping field names to tangential MTF data."""
        dtypes = []
        if getattr(self.metadata, "includes_diff_lim", False):
            dtypes = [("diff_lim", float)]
        for fld in self.metadata.fields:
            dtypes.append((fld, float))

        if len(dtypes) == 1:  # just one field, return a standard array of the data
            name, _ = dtypes[0]
            return self.y[f"{name}_tan"]  # pyright: ignore[reportIndexIssue]

        dtypes = np.dtype(dtypes)
        arr = np.zeros(self._x.m.size, dtype=dtypes)
        for name in dtypes.names:  # pyright: ignore[reportOptionalIterable]
            arr[name][:] = self._y.m[f"{name}_tan"]
        return Quantity(arr, self.units_y)

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The spatial frequency values."""
        return self._x.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        mtf_u_str = f"{self.metadata.mtf_units:~P}".replace("1/", "cycles/")
        return f"{self.__xlabel} [{mtf_u_str}]"

    @property
    def y(self) -> StructArrayQuantityTy:
        """The Modulus of the OFT (MTF) values as a structured :class:`numpy.ndarray`."""
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x (spatial frequency) data."""
        return self.metadata.mtf_units

    @property
    def units_y(self) -> PlainUnit:
        """Units of the y (MTF) data."""
        if getattr(self.metadata, "mtf_type", None) == "phase":
            return Unit("degrees")
        return Unit("")

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        return tuple(self.metadata.fields.keys()) + ("tan", "sag") + self.keys()

    def _pre_cycle_or_scan_plot_hook(self, param_name: str):
        from matplotlib.lines import Line2D

        fig, ax = get_fig_ax()
        ax = fig.gca()

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        def_color = "w" if has_dark_background() else "k"
        ax.legend(
            handles=[
                Line2D([0], [0], color=def_color, linestyle="-", label="Tangential"),
                Line2D([0], [0], color=def_color, linestyle="--", label="Sagittal"),
            ]
        )

        return fig

    def __cycle_or_scan_plot_hook_base(self, fig: "Figure", color: tuple[float, float, float, float]):
        ax = fig.gca()

        tan, sag = next(batched(self.keys(), 2))
        ax.plot(self._x.m, self._y.m[tan], color=color, ls="-")
        ax.plot(self._x.m, self._y.m[sag], color=color, ls="--")

    def _cycle_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamCycleSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def _scan_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamScanSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def get(self, key: Field | str) -> DoubleOrStructArrayQuantityTy | None:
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
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The array(s) containing the relevant data, as outlined above. If no data is found for
            the given key, then None is returned.
        """
        try:
            return self[key]
        except KeyError:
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

        return field in self.metadata.fields

    def keys(self) -> tuple[str, ...]:
        """Retrieve the entry names of the structured array :attr:`.BaseMtfOutput.y`."""
        return self._y.m.dtype.names or ()

    @requires_package("scipy", opt_group="sci-extra")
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
        from scipy.interpolate import BSpline, make_interp_spline

        if isinstance(key, str) and (key.casefold() == "tan" or key.casefold() == "sag"):
            raise NotImplementedError(
                f"Constructing splines for all '{key}' data at once not yet supported. Call "
                "this method in a loop over the fields instead."
            )

        if ax := kwargs.pop("axis", None):
            logger.warning("Ignoring 'axis=%s' argument as this is determined automatically.", ax)

        axis = 0
        if isinstance(key, Field) or (
            isinstance(key, str) and (key in self.metadata.fields or key.casefold() == "diff_lim")
        ):
            # output is two arrays (tan, sag) in this case
            axis = 1

        spl: BSpline = make_interp_spline(self._x.m, self[key].m, axis=axis, **kwargs)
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
        """Plot the MTF versus spatial frequency output results on a single figure.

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

        has_diff_lim = getattr(self.metadata, "includes_diff_lim", False)
        cmap_ = plt.get_cmap(cmap, int(len(self.keys()) / 2) - int(has_diff_lim))
        colors = []
        if has_diff_lim:
            colors.append("k")
        colors.extend([cmap_(i) for i in range(cmap_.N)])

        legend_elements = []
        for (tan, sag), label, color in zip(batched(self.keys(), 2), self.labels, colors):
            plot_func(self._x.m, self._y.m[tan], color=color, ls="-")
            plot_func(self._x.m, self._y.m[sag], color=color, ls="--")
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

        ax.autoscale(enable=True, tight=tight_autoscale)

        return fig, ax


@dataclass(frozen=True, eq=False)
class BaseThroughFocusMtfExecMetadata(BaseExecMetadata):
    """Base metadata for MTF analysis executions."""

    fields: dict[str, FieldData]
    waves: dict[str, WavelengthData]
    used_pol: bool
    delta_focus: RealQuantityTy
    freq: RealQuantityTy
    num_of_steps: int

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "waves": "Wavelengths",
        "used_pol": "Polarization",
        "delta_focus": "Delta Focus",
        "freq": "Frequency",
        "num_of_steps": "Number of Steps",
    }

    _value_formatter = {
        "freq": lambda v: str(v).replace("/ ", "cycles/"),
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("fields", "delta_focus", "num_of_steps")


T_TfmExecMetaData = TypeVar(
    "T_TfmExecMetaData", bound=BaseThroughFocusMtfExecMetadata, default=BaseThroughFocusMtfExecMetadata
)


class BaseThroughFocusMtfOutput(AnalysisOutput[T_TfmExecMetaData]):
    """Base class for MTF versus focus shift output analysis executions."""

    __xlabel = "Focus Shift"
    __ylabel = "Modulus of the OTF"

    def __init__(
        self,
        TheResults,
        analysis_type: AnalysisType,
        metadata: T_TfmExecMetaData,
        *args,
        **kwargs,
    ):
        """Construct the output."""
        super().__init__(TheResults, analysis_type, metadata, *args, **kwargs)

        dtypes = []
        for field_name in self.metadata.fields:
            dtypes.append((f"{field_name}_tan", float))
            dtypes.append((f"{field_name}_sag", float))
        dtypes = np.dtype(dtypes)
        assert dtypes.names is not None

        if len(self.TheResults.DataSeries) == 0:
            raise RuntimeError("No data series found in the results.")

        self._x: DoubleArrayQuantityTy = Quantity(np.array(self.TheResults.DataSeries[0].XData.Data), self.units_x)
        num_points = self._x.m.size
        y = np.zeros(num_points, dtype=dtypes)

        for (tan, sag), Series in zip(batched(dtypes.names, 2), self.TheResults.DataSeries):
            assert np.allclose(self._x.m, np.array(Series.XData.Data))
            assert Series.YData.Rows == num_points
            assert Series.YData.Cols == 2

            ydata = np.array(Series.YData.Data)
            y[tan][:] = ydata[:, 0]
            y[sag][:] = ydata[:, 1]

        self._y: StructArrayQuantityTy = Quantity(y, self.units_y)

    def __getitem__(self, key: Field | str) -> DoubleOrStructArrayQuantityTy:
        """Get Through-Focus MTF data array(s) by field object or identifying name.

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
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The array(s) containing the relevant data, as outlined above.

        Raises
        ------
        KeyError
            If `key` is a string that does not match any of the expected formats, or if it
            is a field object whose name does not match any of the fields in this output.
        TypeError
            If `key` is not a string or a field object.
        """
        if not isinstance(key, (Field, str)):
            raise TypeError("Expected key to be a Field object or a string.")

        y = self.y

        if isinstance(key, Field):
            key = key.name

        if key in self.metadata.fields:
            ym = y.m
            y_tan, y_sag = ym[f"{key}_tan"], ym[f"{key}_sag"]
            return Quantity(np.array([y_tan, y_sag]), self.units_y)

        if key in self.keys():
            return y[key]  # pyright: ignore[reportIndexIssue]

        if key.casefold() == "tan":
            return self.tan
        if key.casefold() == "sag":
            return self.sag

        raise KeyError(f"Invalid key string: '{key}'")

    @property
    def labels(self) -> list[str]:
        """A list of labels for each field."""
        own_label = f" [{self.name}]" if self.name else ""

        labels = []
        for field_data in self.metadata.fields.values():
            labels.append(field_data.description + own_label)
        return labels

    @property
    def is_polychromatic(self) -> bool:
        """Whether the output represents polychromatic MTF data."""
        return len(self.metadata.waves) > 1

    @property
    def sag(self) -> DoubleOrStructArrayQuantityTy:
        """An array mapping field names to sagittal MTF data."""
        dtypes = []
        for fld in self.metadata.fields:
            dtypes.append((fld, float))

        if len(dtypes) == 1:  # just one field, return a standard array of the data
            name, _ = dtypes[0]
            return self.y[f"{name}_sag"]  # pyright: ignore[reportIndexIssue]

        dtypes = np.dtype(dtypes)
        arr = np.zeros(self._x.m.size, dtype=dtypes)
        for name in dtypes.names:  # pyright: ignore[reportOptionalIterable]
            arr[name][:] = self._y.m[f"{name}_sag"]
        return Quantity(arr, self.units_y)

    @property
    def tan(self) -> DoubleOrStructArrayQuantityTy:
        """An array mapping field names to tangential MTF data."""
        dtypes = []
        for fld in self.metadata.fields:
            dtypes.append((fld, float))

        if len(dtypes) == 1:  # just one field, return a standard array of the data
            name, _ = dtypes[0]
            return self.y[f"{name}_tan"]  # pyright: ignore[reportIndexIssue]

        dtypes = np.dtype(dtypes)
        arr = np.zeros(self._x.m.size, dtype=dtypes)
        for name in dtypes.names:  # pyright: ignore[reportOptionalIterable]
            arr[name][:] = self._y.m[f"{name}_tan"]
        return Quantity(arr, self.units_y)

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The shift focus values."""
        return self._x.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return f"{self.__xlabel} [{self.units_x}]"

    @property
    def y(self) -> StructArrayQuantityTy:
        """The Modulus of the OFT (MTF) values as a structured :class:`numpy.ndarray`."""
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x (focus shift) data."""
        return self.metadata.delta_focus.u

    @property
    def units_y(self) -> PlainUnit:
        """Units of the y (MTF) data."""
        if getattr(self.metadata, "mtf_type", None) == "phase":
            return Unit("degrees")
        return Unit("")

    def _ipython_key_completions_(self):
        return tuple(self.metadata.fields.keys()) + ("tan", "sag") + self.keys()

    def _pre_cycle_or_scan_plot_hook(self, param_name: str):
        from matplotlib.lines import Line2D

        fig, ax = get_fig_ax()
        ax = fig.gca()

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        def_color = "w" if has_dark_background() else "k"
        ax.legend(
            handles=[
                Line2D([0], [0], color=def_color, linestyle="-", label="Tangential"),
                Line2D([0], [0], color=def_color, linestyle="--", label="Sagittal"),
            ]
        )
        ax.set_title(f"{self.description}, at spatial frequency {self.metadata.freq:~P}, vs {param_name}")

        return fig

    def __cycle_or_scan_plot_hook_base(self, fig: "Figure", color: tuple[float, float, float, float]):
        ax = fig.gca()

        tan, sag = next(batched(self.keys(), 2))
        ax.plot(self._x.m, self._y.m[tan], color=color, ls="-")
        ax.plot(self._x.m, self._y.m[sag], color=color, ls="--")

    def _cycle_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamCycleSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def _scan_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamScanSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def get(self, key: Field | str) -> DoubleOrStructArrayQuantityTy | None:
        """Get Through-Focus MTF data array(s) by field object or identifying name.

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
        out : :class:`pint.Quantity`[:class:`numpy.ndarray`]
            The array(s) containing the relevant data, as outlined above. If no data is found for
            the given key, then None is returned.
        """
        try:
            return self[key]
        except KeyError:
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

        return field in self.metadata.fields

    def keys(self) -> tuple[str, ...]:
        """Retrieve the entry names of the structured array :attr:`.BaseThroughFocusMtfOutput.y`."""
        return self._y.m.dtype.names or ()

    @requires_package("scipy", opt_group="sci-extra")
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
        from scipy.interpolate import BSpline, make_interp_spline

        if isinstance(key, str) and (key.casefold() == "tan" or key.casefold() == "sag"):
            raise NotImplementedError(
                f"Constructing splines for all '{key}' data at once not yet supported. Call "
                "this method in a loop over the fields instead."
            )

        if ax := kwargs.pop("axis", None):
            logger.warning("Ignoring 'axis=%s' argument as this is determined automatically.", ax)

        axis = 0
        if isinstance(key, Field):
            # output is two arrays (tan, sag) in this case
            axis = 1

        spl: BSpline = make_interp_spline(self._x.m, self[key].m, axis=axis, **kwargs)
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

        cmap_ = plt.get_cmap(cmap, int(len(self.keys()) / 2))
        colors = []
        colors.extend([cmap_(i) for i in range(cmap_.N)])

        legend_elements = []
        for (tan, sag), label, color in zip(batched(self.keys(), 2), self.labels, colors):
            plot_func(self._x.m, self._y.m[tan], color=color, ls="-")
            plot_func(self._x.m, self._y.m[sag], color=color, ls="--")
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

        ax.autoscale(enable=True, tight=tight_autoscale)

        return fig, ax


##### FFT-MTF #####


@dataclass(frozen=True, eq=False)
class FftMtfExecMetadata(BaseMtfExecMetadata):
    """FFT-MTF analysis execution metadata."""

    surf_info: BasicEditorRowInfo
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


class FftMtfOutput(BaseMtfOutput[FftMtfExecMetadata]):
    """Analysis results class for FFT-MTF analysis executions."""

    def __init__(self, TheResults, metadata: FftMtfExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(TheResults, analysis_type=AnalysisType.FftMtf, metadata=metadata, *args, **kwargs)

    def __getitem__(self, key):  # pyright: ignore[reportIncompatibleMethodOverride]
        """Get MTF data array(s) by field object or identifying name."""
        if isinstance(key, str) and key.casefold() == "diff_lim":
            if not self.has_diff_lim_data:
                raise KeyError("This FFT-MTF output does not contain diffraction limited data.")

            ym = self.y.m
            y_tan, y_sag = ym["diff_lim_tan"], ym["diff_lim_sag"]
            return Quantity(np.array([y_tan, y_sag]), self.units_y)

        return super().__getitem__(key)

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


@dataclass(frozen=True, eq=False)
class FftThroughFocusMtfExecMetadata(BaseThroughFocusMtfExecMetadata):
    """FFT Through Focus MTF analysis execution metadata."""

    mtf_type: Literal["modulation", "real", "imag", "phase", "square"]

    _name_formatter = {
        **BaseThroughFocusMtfExecMetadata._name_formatter,
        "mtf_type": "Response Type",
    }

    _value_formatter = {
        **BaseThroughFocusMtfExecMetadata._value_formatter,
        "mtf_type": lambda v: v.capitalize(),
    }

    _exclude_from_title = (*BaseThroughFocusMtfExecMetadata._exclude_from_title,)

    _title_base_levels: ClassVar[int] = 1


class FftThroughFocusMtfOutput(BaseThroughFocusMtfOutput[FftThroughFocusMtfExecMetadata]):
    """Analysis results class for FFT Through Focus MTF analysis executions."""

    def __init__(self, TheResults, metadata: FftThroughFocusMtfExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.FftThroughFocusMtf,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this FFT Through Focus MTF output represents."""
        return f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic MTF"


##### Huygens MTF #####


@dataclass(frozen=True, eq=False)
class HuygensMtfExecMetadata(BaseMtfExecMetadata):
    """Huygens MTF analysis execution metadata."""

    _title_base_levels: ClassVar[int] = 1


class HuygensMtfOutput(BaseMtfOutput[HuygensMtfExecMetadata]):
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
    def description(self) -> str:
        """A brief description of what this Huygens MTF output represents."""
        return f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic Diffraction MTF"


@dataclass(frozen=True, eq=False)
class HuygensThroughFocusMtfExecMetadata(BaseThroughFocusMtfExecMetadata):
    """Huygens Through Focus MTF analysis execution metadata."""

    _exclude_from_title = (*BaseThroughFocusMtfExecMetadata._exclude_from_title,)

    _title_base_levels: ClassVar[int] = 1


class HuygensThroughFocusMtfOutput(BaseThroughFocusMtfOutput[HuygensThroughFocusMtfExecMetadata]):
    """Analysis results class for Huygens Through Focus MTF analysis executions."""

    def __init__(self, TheResults, metadata: HuygensThroughFocusMtfExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.HuygensThroughFocusMtf,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this Huygens Through Focus MTF output represents."""
        return f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic MTF"


##### Geometric MTF #####


@dataclass(frozen=True, eq=False)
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


class GeometricMtfOutput(BaseMtfOutput[GeometricMtfExecMetadata]):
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
    def description(self) -> str:
        """A brief description of what this Geometric MTF output represents."""
        pre = ""
        if self.metadata.mult_by_diff_lim:
            pre = "Diff. Lim. Scaled "
        return pre + f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic Geometric MTF"


@dataclass(frozen=True, eq=False)
class GeometricThroughFocusMtfExecMetadata(BaseThroughFocusMtfExecMetadata):
    """Geometric Through Focus MTF analysis execution metadata."""

    mult_by_diff_lim: bool
    scattered_rays: bool

    _name_formatter = {
        **BaseThroughFocusMtfExecMetadata._name_formatter,
        "mult_by_diff_lim": "Diff. Lim. Scaled",
        "scattered_rays": "Ray Scattering",
    }

    _exclude_from_title = (
        *BaseThroughFocusMtfExecMetadata._exclude_from_title,
        "mult_by_diff_lim",
    )

    _title_base_levels: ClassVar[int] = 1


class GeometricThroughFocusMtfOutput(BaseThroughFocusMtfOutput[GeometricThroughFocusMtfExecMetadata]):
    """Analysis results class for Geometric Through Focus MTF analysis executions."""

    def __init__(self, TheResults, metadata: GeometricThroughFocusMtfExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults,
            analysis_type=AnalysisType.GeometricThroughFocusMtf,
            metadata=metadata,
            *args,
            **kwargs,
        )

    @property
    def description(self) -> str:
        """A brief description of what this Geometric Through Focus MTF output represents."""
        return f"{'Poly' if self.is_polychromatic else 'Mono'}chromatic MTF"
