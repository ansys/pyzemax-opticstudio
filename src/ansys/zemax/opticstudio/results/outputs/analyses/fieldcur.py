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

"""Field curvature and distortion output results."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Literal, Optional, Union

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity, Unit
from ....enums.analyses import AnalysisType
from ....sysdata.wavelength import Wavelength, WavelengthData
from ....utilities._type_aliases import DoubleArrayQuantityTy, DoubleOrStructArrayQuantityTy, StructArrayQuantityTy
from ....utilities.arrays import check_arrays_match
from ....utilities.misc import batched
from ....utilities.plotting import auto_process_figure, get_fig_ax, has_dark_background
from ..base import BaseExecMetadata, _StateBasedSerializationMixin
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure


@dataclass(frozen=True, eq=False)
class FieldCurvatureAndDistortionExecMetadata(BaseExecMetadata):
    """Execution metadata for field curvature and distortion analyses."""

    waves: dict[str, WavelengthData]
    """The wavelengths used in the analysis."""
    orientation: Literal["-x", "+x", "-y", "+y"]
    """The orientation of the field used in the analysis."""
    distortion_type: Literal["ftan-theta", "ftheta", "calibrated-fthan-theta", "calibrated-ftheta", "smia-tv"]
    """The type of distortion used in the analysis."""
    used_relative_distortion: bool
    """Whether relative distortion was used in the analysis."""
    curvature_units: PlainUnit
    """The units used for curvature measurements."""
    distortion_units: PlainUnit
    """The units used for distortion measurements."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "waves": "Wavelengths",
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = (
        "curvature_units",
        "distortion_units",
        "used_relative_distortion",
        "max_curvature",
        "max_distortion",
    )


class FieldCurvatureResults(_StateBasedSerializationMixin):
    """Structured field curvature results."""

    def __init__(self, owner: "FieldCurvatureAndDistortionOutput", y_curv: StructArrayQuantityTy):
        """Initialize the field curvature results wrapper."""
        self._owner = owner
        self._y = y_curv

    def __eq__(self, other) -> bool:
        """Check equality of curvature results, ignoring the owner reference."""
        if self is other:
            return True

        if type(self) == type(other):
            if self._y.units != other._y.units:
                return False

            return check_arrays_match(self._y.m, other._y.m)

        return False

    def __getstate__(self):
        """Copy object state with owner reference removed."""
        state = super().__getstate__()
        del state["_owner"]  # avoid circular reference in serialization
        return state

    def __getitem__(self, key: Wavelength | str) -> DoubleOrStructArrayQuantityTy:
        """Allow direct indexing of curvature results by wavelength.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            The wavelength for which to retrieve curvature data. This can be specified either as a
            :class:`.Wavelength` object or as a string matching the wavelength name.

        Returns
        -------
        data : pint.Quantity
            The curvature data for the specified wavelength.

        Raises
        ------
        KeyError
            If curvature data for the specified wavelength is not found in the results.
        """
        if isinstance(key, Wavelength):
            key = key.name

        y = self.y

        if key in self._owner.metadata.waves:
            ym = y.m
            y_tan, y_sag = ym[f"{key}_tan"], ym[f"{key}_sag"]
            return Quantity(np.column_stack((y_tan, y_sag)), y.u)

        if key in self.keys():
            return y[key]  # pyright: ignore[reportIndexIssue]

        raise KeyError(f"Curvature data for wavelength '{key}' not found.")

    @property
    def header(self) -> str:
        """A header describing the field curvature data."""
        return self._owner.header

    @property
    def title(self) -> str:
        """A title describing the field curvature data."""
        s = "Field Curvature\n"
        s += "Orientation: " + self._owner.metadata.format_value("orientation")
        return s

    @property
    def labels(self) -> list[str]:
        """The labels for the field curvature data."""
        own_label = f" [{self._owner.name}]" if self._owner.name else ""
        return [wave_data.description + own_label for wave_data in self._owner.metadata.waves.values()]

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The x data, which is the field height."""
        return self._owner.x

    @property
    def y(self) -> StructArrayQuantityTy:
        """The y data, which contains the tangential and sagittal curvature values for each wavelength."""
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    def keys(self) -> tuple[str, ...]:
        """Retrieve the entry names of the structured array :attr:`.FieldCurvatureResults.y`."""
        return self._y.m.dtype.names or ()

    def get(self, key: Wavelength | str) -> Optional[DoubleOrStructArrayQuantityTy]:
        """Get curvature data for a specific wavelength, returning None if not found.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            The wavelength for which to retrieve curvature data. This can be specified either as a
            :class:`.Wavelength` object or as a string matching the wavelength name.

        Returns
        -------
        data : pint.Quantity
            The curvature data for the specified wavelength. If curvature data for the specified wavelength
            is not found, returns None.
        """
        try:
            return self[key]
        except KeyError:
            return None

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        cmap: Optional[Union[str, "Colormap"]] = None,
        tight_autoscale: bool = False,
        **_,
    ) -> tuple["Figure", "Axes"]:
        """Plot the field curvature results.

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

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself. This is sampled from
            to plot the individual wavelength data traces.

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

        cmap_ = plt.get_cmap(cmap, int(len(self.keys()) / 2))
        colors = [cmap_(i) for i in range(cmap_.N)]

        legend_elements = []
        for (tan, sag), label, color in zip(batched(self.keys(), 2), self.labels, colors):
            ax.plot(self._y.m[tan], self.x.m, label=tan, color=color, ls="-")
            ax.plot(self._y.m[sag], self.x.m, label=sag, color=color, ls="--")
            legend_elements.extend(
                (
                    Line2D([0], [0], color=color, lw=3, label=label),
                    Line2D([0], [0], color=color, lw=2, linestyle="-", label="  Tangential"),
                    Line2D([0], [0], color=color, lw=2, linestyle="--", label="  Sagittal"),
                )
            )

        ax.set_xlabel(f"Curvature [{self._owner.metadata.curvature_units:~P}]")
        ax.set_ylabel(f"Field Height ({self._owner.metadata.orientation}) [{self._owner.units_x:~P}]")
        ax.legend(handles=legend_elements)

        ax.axvline(0, color="w" if has_dark_background() else "k")

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        if tight_autoscale:
            ax.autoscale(enable=True, tight=tight_autoscale)
        else:
            max_curv = np.max([np.abs(self._y.m[k]) for k in self.keys()])
            ax.set_xlim(-max_curv, max_curv)
            ax.autoscale(enable=True, axis="y", tight=True)

        return fig, ax


class DistortionResults(_StateBasedSerializationMixin):
    """Structured distortion results."""

    def __init__(self, owner: "FieldCurvatureAndDistortionOutput", y_dist: StructArrayQuantityTy):
        """Initialize the distortion results wrapper."""
        self._owner = owner
        self._y = y_dist

    def __eq__(self, other) -> bool:
        """Check equality of distortion results, ignoring the owner reference."""
        if self is other:
            return True

        if type(self) == type(other):
            if self._y.units != other._y.units:
                return False

            return check_arrays_match(self._y.m, other._y.m)

        return False

    def __getstate__(self):
        """Copy object state with owner reference removed."""
        state = super().__getstate__()
        del state["_owner"]  # avoid circular reference in serialization
        return state

    def __getitem__(self, key: Wavelength | str) -> DoubleArrayQuantityTy:
        """Allow direct indexing of distortion results by wavelength.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            The wavelength for which to retrieve distortion data. This can be specified either as a
            :class:`.Wavelength` object or as a string matching the wavelength name.

        Returns
        -------
        data : pint.Quantity
            The distortion data for the specified wavelength.

        Raises
        ------
        KeyError
            If distortion data for the specified wavelength is not found in the results.
        """
        if isinstance(key, Wavelength):
            key = key.name
        if key not in self.keys():
            raise KeyError(f"Distortion data for wavelength '{key}' not found.")
        return self.y[key]  # pyright: ignore[reportIndexIssue]

    @property
    def header(self) -> str:
        """A header describing the distortion data."""
        return self._owner.header

    @property
    def title(self) -> str:
        """A title describing the distortion data."""
        s = "Distortion\n"
        s += "Type: " + self._owner.metadata.format_value("distortion_type")
        return s

    @property
    def labels(self) -> list[str]:
        """The labels for the distortion data."""
        own_label = f" [{self._owner.name}]" if self._owner.name else ""
        return [wave_data.description + own_label for wave_data in self._owner.metadata.waves.values()]

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The x data, which is the field height."""
        return self._owner.x

    @property
    def y(self) -> StructArrayQuantityTy:
        """The y data, which contains the distortion values for each wavelength."""
        return self._y.copy()  # pyright: ignore[reportAttributeAccessIssue]

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        """Enable tab-completion of wavelength keys in interactive environments."""
        return self.keys()

    def keys(self) -> tuple[str, ...]:
        """Retrieve the entry names of the structured array :attr:`.DistortionResults.y`."""
        return self._y.m.dtype.names or ()

    def get(self, key: Wavelength | str) -> Optional[DoubleArrayQuantityTy]:
        """Get distortion data for a specific wavelength, returning None if not found.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            The wavelength for which to retrieve distortion data. This can be specified either as a
            :class:`.Wavelength` object or as a string matching the wavelength name.

        Returns
        -------
        data : pint.Quantity
            The distortion data for the specified wavelength. If distortion data for the specified wavelength
            is not found, returns None.
        """
        try:
            return self[key]
        except KeyError:
            return None

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        cmap: Optional[Union[str, "Colormap"]] = None,
        tight_autoscale: bool = False,
        **_,
    ) -> tuple["Figure", "Axes"]:
        """Plot the distortion results.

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

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself. This is sampled from
            to plot the individual wavelength data traces.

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
        import matplotlib.pyplot as plt

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        cmap_ = plt.get_cmap(cmap, len(self.keys()))
        colors = [cmap_(i) for i in range(cmap_.N)]

        for wave_name, label, color in zip(self.keys(), self.labels, colors):
            ax.plot(self._y.m[wave_name], self.x.m, label=label, color=color)

        ax.set_xlabel(f"Distortion [{self._owner.metadata.distortion_units:~P}]")
        ax.set_ylabel(f"Field Height ({self._owner.metadata.orientation}) [{self._owner.units_x:~P}]")
        ax.legend()

        ax.axvline(0, color="w" if has_dark_background() else "k")

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        if tight_autoscale:
            ax.autoscale(enable=True, tight=tight_autoscale)
        else:
            max_dist = np.max([np.abs(self._y.m[k]) for k in self.keys()])
            ax.set_xlim(-max_dist, max_dist)
            ax.autoscale(enable=True, axis="y", tight=True)

        return fig, ax


class FieldCurvatureAndDistortionOutput(AnalysisOutput[FieldCurvatureAndDistortionExecMetadata]):
    """Field curvature and distortion analysis results."""

    def __init__(self, TheResults, metadata: FieldCurvatureAndDistortionExecMetadata, *args, **kwargs):
        """Initialize the field curvature and distortion results from the raw Zemax output data."""
        super().__init__(TheResults, AnalysisType.FieldCurvatureAndDistortion, metadata, *args, **kwargs)

        assert len(self.TheResults.DataSeries) == len(self.metadata.waves)
        self._x: DoubleArrayQuantityTy = Quantity(np.array(self.TheResults.DataSeries[0].XData.Data), self.units_x)
        num_points = self._x.m.size

        dtypes_curv = []
        dtypes_dist = []
        for wave_name in self.metadata.waves:
            dtypes_curv.append((f"{wave_name}_tan", float))
            dtypes_curv.append((f"{wave_name}_sag", float))
            dtypes_dist.append((wave_name, float))

        y_curv = np.zeros(num_points, dtype=np.dtype(dtypes_curv))
        y_dist = np.zeros(num_points, dtype=np.dtype(dtypes_dist))
        assert y_curv.dtype.names is not None
        assert y_dist.dtype.names is not None

        for (curv_tan, curv_sag), dist, Series in zip(
            batched(y_curv.dtype.names, 2), y_dist.dtype.names, self.TheResults.DataSeries
        ):
            assert np.allclose(self._x.m, np.array(Series.XData.Data))
            assert Series.YData.Rows == num_points
            assert Series.YData.Cols == 5

            ydata = np.array(Series.YData.Data)
            y_curv[curv_tan][:] = ydata[:, 0]
            y_curv[curv_sag][:] = ydata[:, 1]
            y_dist[dist][:] = ydata[:, 4]

        self.__curvature = FieldCurvatureResults(self, Quantity(y_curv, self.metadata.curvature_units))
        self.__distortion = DistortionResults(self, Quantity(y_dist, self.metadata.distortion_units))

    def __setstate__(self, state):
        """Restore instance attributes."""
        super().__setstate__(state)

        self.__curvature._owner = self  # restore owner reference after deserialization
        self.__distortion._owner = self  # restore owner reference after deserialization

    @property
    def labels(self) -> list[str]:
        """The labels for the field curvature and distortion data."""
        own_label = f" [{self.name}]" if self.name else ""
        return [wave_data.description + own_label for wave_data in self.metadata.waves.values()]

    @property
    def description(self) -> str:
        """A description of the analysis results."""
        return "Field curvature and distortion results"

    @property
    def curvature(self) -> FieldCurvatureResults:
        """Structured field curvature results."""
        return self.__curvature

    @property
    def distortion(self) -> DistortionResults:
        """Structured distortion results."""
        return self.__distortion

    @property
    def is_polychromatic(self) -> bool:
        """Whether the output represents polychromatic curvature and distortion data."""
        return len(self.metadata.waves) > 1

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x data."""
        return Unit("deg")

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The x data, which is the field height."""
        return self._x.copy()  # pyright: ignore[reportAttributeAccessIssue]

    def _pre_cycle_or_scan_plot_hook(self, param_name: str):
        from matplotlib.lines import Line2D

        fig, _ = get_fig_ax(nrows=1, ncols=2, sharey=True)
        ax_curv, ax_dist = fig.get_axes()
        def_color = "w" if has_dark_background() else "k"

        ax_curv.axvline(0, color=def_color, zorder=np.inf)
        ax_curv.set_xlabel(f"Curvature [{self.metadata.curvature_units:~P}]")
        ax_curv.set_ylabel(f"Field Height ({self.metadata.orientation}) [{self.units_x:~P}]")
        ax_curv.legend(
            handles=[
                Line2D([0], [0], color=def_color, linestyle="-", label="Tangential"),
                Line2D([0], [0], color=def_color, linestyle="--", label="Sagittal"),
            ]
        )
        ax_curv.set_title(f"Field Curvature vs {param_name}")

        ax_dist.axvline(0, color=def_color, zorder=np.inf)
        ax_dist.set_xlabel(f"Distortion [{self.metadata.distortion_units:~P}]")
        ax_dist.set_title(f"Distortion vs {param_name}")

        return fig

    def __cycle_or_scan_plot_hook_base(self, fig: "Figure", color: tuple[float, float, float, float]):
        ax_curv, ax_dist = fig.get_axes()

        tan, sag = next(batched(self.curvature.keys(), 2))
        ax_curv.plot(self.curvature._y.m[tan], self.curvature.x.m, color=color, ls="-")
        ax_curv.plot(self.curvature._y.m[sag], self.curvature.x.m, color=color, ls="--")

        wave_name = self.distortion.keys()[0]
        ax_dist.plot(self.distortion._y.m[wave_name], self.distortion.x.m, color=color)

    def _cycle_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamCycleSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def _scan_solution_plot_hook(self, fig: "Figure", color: tuple[float, float, float, float]):
        """Plot hook method used by :class:`AnalysisParamScanSolution` for automated plotting."""
        self.__cycle_or_scan_plot_hook_base(fig, color)

    def _animate_scan_hook(self, fig: "Figure", **plot_kwargs) -> None:
        """Animation hook method used by :func:`.animate_analysis_scan`."""
        fig.subplots(nrows=1, ncols=2, sharey=True)  # plot only shares the y-axis if it creates the axes itself
        super()._animate_scan_hook(fig, **plot_kwargs)

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        cmap: Optional[Union[str, "Colormap"]] = None,
        tight_autoscale: bool = False,
        **_,
    ) -> tuple["Figure", tuple["Axes", "Axes"]]:
        """Plot the field curvature and distortion results on separate axes.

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

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself. This is sampled from
            to plot the individual wavelength data traces.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        tight_autoscale : bool
            See the ``tight`` argument in :meth:`matplotlib.Axes.autoscale`.

            Default: True

        Returns
        -------
        fig : :class:`matplotlib.figure.Figure`
            The figure object.

        axes : tuple[:class:`matplotlib.axes.Axes`, :class:`matplotlib.axes.Axes`]
            The corresponding axes objects for curvature and distortion plots.
        """
        from matplotlib.axes import Axes

        fig, axes = get_fig_ax(fig, nrows=1, ncols=2, sharey=True)
        axes = np.asarray(axes).reshape(-1)  # an existing figure gives axes in a (1, 2) array, rather than (2,)
        assert axes.shape == (2,)
        assert all(isinstance(ax, Axes) for ax in axes)

        fig.sca(axes[1])  # switch to the second subplot for distortion
        self.distortion.plot(fig=fig, header=False, title=title, show=False, cmap=cmap, tight_autoscale=tight_autoscale)
        axes[1].set_ylabel("")  # remove y-label from distortion plot since it's shared
        fig.sca(axes[0])  # switch to the first subplot for curvature
        self.curvature.plot(fig=fig, header=False, title=title, show=False, cmap=cmap, tight_autoscale=tight_autoscale)

        return fig, (axes[0], axes[1])
