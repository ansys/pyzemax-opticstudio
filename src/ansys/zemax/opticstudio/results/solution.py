# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Logic associated with holding and performing convenient actions on multiple outputs."""

from collections import defaultdict
from itertools import chain
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any, Generic, Iterable, Optional, Union, overload

from .._typing import TypeVar
from ..env import is_jupyter
from ..parameter.base import NumericParameter, Parameter, T_NumericValueType, T_ValueType
from ..utilities._type_aliases import DoubleArrayQuantityTy, RealQuantityTy
from ..utilities.plotting import add_logo_to_plotter, auto_process_figure, get_fig_ax
from ..utilities.reqs import requires_package
from ..utilities.strings import quoted
from ..utilities.units import value_magnitude
from .outputs import Output
from .outputs.analyses.generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure

logger = logging.getLogger(__name__)


class Solution:
    """Base object storing results from multiple actions (e.g. analysis executions)."""

    def __init__(self, name: str):
        """Construct the solution."""
        self.__name = name

    @property
    def name(self):
        """Name of the solution."""
        return self.__name

    @name.setter
    def name(self, value: str):
        self.__name = str(value)


class OutputSolution(Solution):
    """A wrapper around multiple :class:`.Output` (or output-like) objects.

    This provides a convenient interface through which results from several analysis
    executions can be accessed, serialized, and plotted. If a `name` was provided to
    an :class:`.Output` when performing the analysis run call, then the corresponding
    output can be obtained from the solution via ``solution[name]`` or ``solution.get(name)``.

    An example pattern with this class is to inform an :class:`.Analysis` instance
    to use a solution via :meth:`.Analysis.attach_solution`. All :class:`.Output` objects,
    generated via calls to :meth:`.Analysis.run`, will then be stored in the solution
    object associated with the analysis (which can be obtained via :attr:`.Analysis.solution`).
    """

    def __init__(self, name: str, outputs: Iterable[Output] | None = None):
        """Construct the solution."""
        super().__init__(name)

        self.__outputs: defaultdict[type, list[Output]] = defaultdict(list)
        if outputs is not None:
            for out in outputs:
                self.append(out)

    @overload
    def __getitem__(self, key: str) -> Output: ...
    @overload
    def __getitem__(self, key: type[Output]) -> list[Output]: ...

    def __getitem__(self, key):
        """Retrieve a :class:`.Output` object by name, or a list of outputs by type.

        Parameters
        ----------
        key : str | type[:class:`.Output`]
            The name of an output, or an output class type.

        Returns
        -------
        out : :class:`.Output` | list[:class:`.Output`]
            An output object (by name), or list of these (by type).

        Raises
        ------
        KeyError
            If no output matches the specified name or type.
        """
        if isinstance(key, str):
            for outs in self.__outputs.values():
                if out := next((obj for obj in outs if obj.name == key)):
                    return out

            raise KeyError(f"No output in solution '{self.name}' with name: {key}")

        try:
            return self.__outputs[key].copy()
        except KeyError:
            raise KeyError(f"No output(s) in solution '{self.name}' with type: {key.__name__}")

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        return tuple(out.name for out in chain.from_iterable(self.__outputs.values()) if out.name)

    def append(self, output: Output):
        """Add the specified `output` object to this solution.

        Parameters
        ----------
        output : :class:`.Output`
            The output object to add to the solution.
        """
        typ = type(output)
        self.__outputs[typ].append(output)

        if output.name:
            logger.debug("Added an output (name: '%s') to solution '%s'", output.name, self.name)
        else:
            logger.debug("Added an output to solution '%s'", self.name)

    @overload
    def get(self, key: str) -> Output | None: ...
    @overload
    def get(self, key: type[Output]) -> list[Output] | None: ...

    def get(self, key):
        """Retrieve a :class:`.Output` object by name, or a list of outputs by type.

        Parameters
        ----------
        key : str | type[:class:`.Output`]
            The name of an output, or an output class type.

        Returns
        -------
        out : :class:`.Output` | list[:class:`.Output`] | None
            An output object (by name), or list of these (by type); or None if no matches.
        """
        try:
            return self[key]
        except KeyError:
            return None

    @requires_package("matplotlib", opt_group="graphics")
    def plot(self, show: bool = True, **kwargs) -> list["Figure"]:
        """Plot all output objects which have the same type on the same figure.

        Parameters
        ----------
        show : bool
            Whether to display the resulting figures. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots will automatically
            be shown anyway after the execution of a cell.

            Default: True

        Returns
        -------
        figs : list[:class:`matplotlib.Figure`]
            The figure objects.
        """
        import matplotlib.pyplot as plt

        figs: list["Figure"] = []
        for typ, outputs in self.__outputs.items():
            if not hasattr(typ, "plot"):
                continue

            fig, _ = plt.subplots(constrained_layout=True)
            for out in outputs:
                out.plot(fig=fig, header=False, show=False, **kwargs)

            fig.suptitle(self.name)
            figs.append(fig)

        if show and not is_jupyter():
            plt.show(block=True)

        return figs


T_ResultsInnerType = TypeVar("T_ResultsInnerType", default=Any)


class ParamCycleSolution(Solution, Generic[T_ValueType, T_ResultsInnerType]):
    """Solution from a parameter cycle action."""

    def __init__(
        self,
        name: str,
        param: Parameter[T_ValueType],
        cycle_values: list[T_ValueType],
        cycle_results: list[T_ResultsInnerType],
    ):
        """Construct the solution."""
        super().__init__(name)
        self.__param: Parameter[T_ValueType] = param
        self.__param_name = self.param.name
        self.__initial_pvalue: T_ValueType = param.value
        self.__values = cycle_values
        self.__results = cycle_results

    @property
    def initial_param_value(self) -> T_ValueType:
        """The initial value of the parameter (immediately before and after cycle)."""
        return self.__initial_pvalue

    @property
    def param(self) -> Parameter[T_ValueType]:
        """The derivative object of :class:`.Parameter` which was cycled."""
        return self.__param

    @property
    def param_name(self) -> str:
        """Name of the cycled parameter."""
        return self.__param_name

    @property
    def x(self) -> list[T_ValueType]:
        """The cycle values."""
        return self.__values

    @property
    def y(self) -> list[T_ResultsInnerType]:
        """The results from the cycle."""
        return self.__results


class ParamScanSolution(Solution, Generic[T_NumericValueType, T_ResultsInnerType]):
    """Solution from a parameter scan action."""

    def __init__(
        self,
        name: str,
        param: NumericParameter[T_NumericValueType],
        scan_array: DoubleArrayQuantityTy,
        scan_results: list[T_ResultsInnerType],
        delta_mode: bool,
    ):
        """Construct the solution."""
        super().__init__(name)
        self.__param: NumericParameter[T_NumericValueType] = param
        self.__param_name = self.param.name
        self.__initial_pvalue: T_NumericValueType = param.value
        self.__x = scan_array
        self.__y = scan_results
        self.__delta_mode = delta_mode

    @property
    def initial_param_value(self) -> T_NumericValueType:
        """The initial value of the parameter (immediately before and after scan)."""
        return self.__initial_pvalue

    @property
    def min_x(self) -> RealQuantityTy:
        """Smallest value of the parameter scan range."""
        return self.x.min()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def max_x(self) -> RealQuantityTy:
        """Largest value of the parameter scan range."""
        return self.x.max()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def num_points(self) -> int:
        """Number of scan points."""
        return self.__x.m.size

    @property
    def param(self) -> NumericParameter[T_NumericValueType]:
        """The derivative object of :class:`.NumericParameter` which was scanned."""
        return self.__param

    @property
    def param_name(self) -> str:
        """Name of the scanned parameter."""
        return self.__param_name

    @property
    def was_delta_scan(self) -> bool:
        """Whether the scan was a delta (deviation from initial value) scan type."""
        return self.__delta_mode

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The scan array values."""
        return self.__x

    @property
    def y(self) -> list[T_ResultsInnerType]:
        """The results from the scan."""
        return self.__y


T_AnalysisResultsInnerType = TypeVar("T_AnalysisResultsInnerType", bound=AnalysisOutput, default=AnalysisOutput)


class AnalysisParamCycleSolution(ParamCycleSolution[T_ValueType, T_AnalysisResultsInnerType]):
    """Solution from a parameter cycle action performed on an analysis object."""

    def __init__(
        self,
        param: Parameter[T_ValueType],
        cycle_values: list[T_ValueType],
        outputs: list[T_AnalysisResultsInnerType],
    ):
        """Construct the solution."""
        dummy_output = next(out for out in outputs if out is not None)
        super().__init__(
            f"{dummy_output.description} across {param.name}",
            param=param,
            cycle_values=cycle_values,
            cycle_results=outputs,
        )
        self.__output_type = type(dummy_output)

    @property
    def outputs(self) -> list[T_AnalysisResultsInnerType]:
        """The output objects generated by the cycle at each step."""
        return self.y

    @requires_package("matplotlib", opt_group="graphics")
    def save_plot(self, filename: str | Path, **kwargs):
        """Save the resulting figure from a :meth:`.AnalysisParamCycleSolution.plot` call to `filename`.

        Parameters
        ----------
        filename : str | Path
            File to save the generated figure image to.

        kwargs : Keyword Arguments
            Arguments to forward to :meth:`.AnalysisParamCycleSolution.plot`.
        """
        import matplotlib.pyplot as plt

        if kwargs.pop("show", False):
            logger.warning(
                "Ignoring keyword argument 'show=True' in save_plot call, the figure "
                "will only be saved not displayed."
            )
        fig, _ = self.plot(show=False, **kwargs)
        fig.savefig(filename, bbox_inches="tight")
        logger.info("Saved '%s' figure to: '%s'", self.name, Path(filename).resolve())
        plt.close(fig)

    @auto_process_figure()
    def plot(self, show: bool = True, **kwargs) -> tuple["Figure", list["Axes"]]:
        """Plot results from an analysis parameter cycle.

        This mirrors the scan solution plotting, but produces a discrete colorbar whose
        sections correspond to each cycled parameter value. If an output class defines
        ``_cycle_solution_plot_hook`` it will be used to render its content on the axes.

        Parameters
        ----------
        show : bool
            Whether to show the figure after plotting (ignored in notebooks if inline).
        kwargs : dict
            Additional keyword arguments forwarded to output-specific plot hooks.

        Returns
        -------
        fig : :class:`matplotlib.figure.Figure`
            The figure object containing the plot.
        axes : list[:class:`matplotlib.axes.Axes`]
            The list of axes objects in the figure.

        Raises
        ------
        RuntimeError
            If the output class does not support the required plot hook methods.
        """
        from matplotlib.colors import BoundaryNorm, ListedColormap
        from matplotlib.figure import Figure
        import matplotlib.pyplot as plt
        import numpy as np

        if not hasattr(self.__output_type, "_cycle_solution_plot_hook"):
            msg = (
                f"Output class {self.__output_type.__name__} has no plot hook method "
                "for cycle solution plotting functionality."
            )
            logger.error(msg)
            raise RuntimeError(msg)

        if hasattr(self.__output_type, "_pre_cycle_or_scan_plot_hook"):
            fig = self.outputs[0]._pre_cycle_or_scan_plot_hook(self.param_name)  # type: ignore
        else:
            fig, _ = get_fig_ax(**kwargs)
        assert isinstance(fig, Figure)

        outputs = self.outputs
        dummy_output = next(out for out in outputs if out is not None)
        cmap_labels: list[str] | None = getattr(dummy_output, "labels", None)
        if not cmap_labels:
            msg = (
                f"Output class {self.__output_type.__name__} has no labels property, or this "
                "is an empty list. Cannot continue with scan solution plotting."
            )
            logger.error(msg)
            raise RuntimeError(msg)

        n_labels = len(cmap_labels)
        if n_labels > 1:
            logger.warning(
                "Output class %s has %d independent series, only the first (%s) will be plotted in "
                "the automated plot method of cycle solution %s.",
                self.__output_type.__name__,
                n_labels,
                quoted(cmap_labels[0]),
                quoted(self.name, '"'),
            )

        # Build a discrete colormap with one color per cycle value
        n = len(self.x)

        # Use a default palette; allow override via kwargs
        default_cmap_small = plt.get_cmap("tab10")
        if hasattr(default_cmap_small, "colors"):
            small_colors = list(getattr(default_cmap_small, "colors"))
        else:
            small_colors = [default_cmap_small(i / max(n, 1)) for i in range(n)]
        spectral = plt.get_cmap("nipy_spectral")
        spectral_colors = [spectral(v) for v in np.linspace(0, 1, n)]
        colors = kwargs.pop("colors", small_colors[:n] if n <= 10 else spectral_colors)
        cmap = ListedColormap(colors[:n])
        boundaries = np.arange(0, n + 1)
        norm = BoundaryNorm(boundaries, cmap.N, clip=True)

        for i, out in enumerate(self.outputs):
            if out is not None:
                color = cmap(i / max(n - 1, 1))  # Normalize index to [0, 1] for colormap
                out._cycle_solution_plot_hook(fig, color=color)  # pyright: ignore[reportAttributeAccessIssue]

        mappable = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
        mappable.set_array([])

        # Build tick positions centered in each discrete segment
        tick_positions = np.arange(0.5, n + 0.5)

        def _label(v):
            try:
                return str(value_magnitude(v))
            except Exception:
                return str(v)

        tick_labels = tuple(_label(v) for v in self.x)

        axes = fig.get_axes()

        cbar = fig.colorbar(mappable, ax=axes[-1], boundaries=boundaries, ticks=tick_positions)
        cbar.ax.set_yticklabels(tick_labels)
        cbar.set_label(f"{self.param_name} for {cmap_labels[0]}")

        for ax in axes:
            if not ax.get_title():
                ax.set_title(self.name)
            ax.autoscale(enable=True, tight=True)

        return fig, axes


class AnalysisParamScanSolution(ParamScanSolution[T_NumericValueType, T_AnalysisResultsInnerType]):
    """Solution from a parameter scan action performed on an analysis object."""

    def __init__(
        self,
        param: NumericParameter[T_NumericValueType],
        scan_arr: DoubleArrayQuantityTy,
        outputs: list[T_AnalysisResultsInnerType],
        delta_mode: bool,
    ):
        """Construct the solution."""
        dummy_output = next(out for out in outputs if out is not None)
        super().__init__(
            f"{dummy_output.description} across {param.name}",
            param=param,
            scan_array=scan_arr,
            scan_results=outputs,
            delta_mode=delta_mode,
        )
        self.__output_type = type(dummy_output)

    @property
    def outputs(self) -> list[T_AnalysisResultsInnerType]:
        """The output objects generated by the scan at each step."""
        return self.y

    @requires_package("matplotlib", opt_group="graphics")
    def save_plot(self, filename: str | Path, **kwargs):
        """Save the resulting figure from a :meth:`.AnalysisParamScanSolution.plot` call to `filename`.

        Parameters
        ----------
        filename : str | Path
            File to save the generated figure image to.

        kwargs : Keyword Arguments
            Arguments to forward to :meth:`.AnalysisParamScanSolution.plot`.
        """
        import matplotlib.pyplot as plt

        if kwargs.pop("show", False):
            logger.warning(
                "Ignoring keyword argument 'show=True' in save_plot call, the figure "
                "will only be saved not displayed."
            )
        fig, _ = self.plot(show=False, **kwargs)
        fig.savefig(filename, bbox_inches="tight")
        logger.info("Saved '%s' figure to: '%s'", self.name, Path(filename).resolve())
        plt.close(fig)

    @auto_process_figure()
    def plot(
        self,
        cmap: Optional[Union[str, "Colormap"]] = None,
        show: bool = True,
        **kwargs,
    ) -> tuple["Figure", list["Axes"]]:
        """Plot the results for each output produced by the parameter scan.

        Parameters
        ----------
        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself. This will be sampled from
            to plot the individual parameter scan results in a gradient of colors.

            Default: None, such that a default colormap is chosen based on the scan type (delta or absolute).

        show : bool
            Whether to display the resulting figure. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots will automatically
            be shown anyway after the execution of a cell.

            Default: True

        **kwargs
            Additional keyword arguments passed to :func:`matplotlib.pyplot.subplots`.

        Returns
        -------
        fig : :class:`matplotlib.Figure`
            The figure object.

        axes : list[:class:`matplotlib.Axes`]
            The corresponding axes object(s).

        Raises
        ------
        RuntimeError
             If the output class does not support the required plot hook methods.
        """
        import matplotlib.cm as cm
        from matplotlib.colors import Normalize
        from matplotlib.figure import Figure
        import matplotlib.pyplot as plt

        if not hasattr(self.__output_type, "_scan_solution_plot_hook"):
            msg = (
                f"Output class {self.__output_type.__name__} has no plot hook method "
                "for scan solution plotting functionality."
            )
            logger.error(msg)
            raise RuntimeError(msg)

        if hasattr(self.__output_type, "_pre_cycle_or_scan_plot_hook"):
            fig = self.outputs[0]._pre_cycle_or_scan_plot_hook(self.param_name)  # type: ignore
        else:
            fig, _ = get_fig_ax(**kwargs)
        assert isinstance(fig, Figure)

        outputs = self.outputs
        dummy_output = next(out for out in outputs if out is not None)
        cmap_labels: list[str] | None = getattr(dummy_output, "labels", None)
        if not cmap_labels:
            msg = (
                f"Output class {self.__output_type.__name__} has no labels property, or this "
                "is an empty list. Cannot continue with scan solution plotting."
            )
            logger.error(msg)
            raise RuntimeError(msg)

        n_labels = len(cmap_labels)
        if n_labels > 1:
            logger.warning(
                "Output class %s has %d independent series, only the first (%s) will be plotted in "
                "the automated plot method of scan solution %s.",
                self.__output_type.__name__,
                n_labels,
                quoted(cmap_labels[0]),
                quoted(self.name, '"'),
            )
        label = cmap_labels[0]

        if cmap is None:
            cmap = "seismic" if self.was_delta_scan else plt.get_cmap()
        cmap = plt.get_cmap(cmap, self.num_points)

        for i, output in enumerate(self.outputs):
            if output is not None:
                color = cmap(i / max(self.num_points - 1, 1))  # Normalize index to [0, 1] for colormap
                output._scan_solution_plot_hook(fig, color=color)  # pyright: ignore[reportAttributeAccessIssue]

        axes = fig.get_axes()

        norm = Normalize(
            vmin=self.min_x.m - (value_magnitude(self.initial_param_value) if self.was_delta_scan else 0),
            vmax=self.max_x.m - (value_magnitude(self.initial_param_value) if self.was_delta_scan else 0),
        )
        pm = r"$\pm$" if self.was_delta_scan else ""
        pre_label = r"$\Delta$ " if self.was_delta_scan else ""
        fig.colorbar(
            cm.ScalarMappable(norm=norm, cmap=cmap),
            ax=axes[-1],
            orientation="vertical",
            label=pre_label + f"{self.param_name} [{pm}{self.x.u:~P}]\nfor {label}",
        )

        for ax in axes:
            if not ax.get_title():
                ax.set_title(self.name)
            ax.autoscale(enable=True, tight=True)

        return fig, axes

    @requires_package("pyvista", opt_group="graphics")
    def pvgif(self, filename: str | Path | None = None, show: bool = False, **kwargs) -> Path:
        """Save a parameter scan solution as a PyVista plotter GIF.

        This method produces a GIF where each frame corresponds to a step in the parameter
        scan, showing the evolution of the output mesh as the parameter is scanned. The
        resulting GIF is saved to `filename`.

        Parameters
        ----------
        filename : str | Path | None
            The file path to save the resulting GIF to.

            Default: None, such that the GIF will be saved to the current working directory
            with a default name based on the solution name.

        kwargs : dict
            Additional keyword arguments forwarded to :meth:`pyvista.Plotter.add_mesh`.

        Returns
        -------
        filepath : Path
            The path to the saved GIF file.

        Raises
        ------
        RuntimeError
             If the output class does not support the required properties for generating
             mesh-based GIFs from scan solutions.
        """
        import pyvista as pv

        if not hasattr(self.__output_type, "mesh"):
            msg = (
                f"Output class {self.__output_type.__name__} has no 'mesh' property, which is required "
                "for generating evolving GIFs from scan solutions."
            )
            logger.error(msg)
            raise RuntimeError(msg)

        plotter = pv.Plotter(off_screen=True)
        plotter.add_axes()  # pyright: ignore[reportCallIssue]

        if filename is None:
            safe_name = "".join(c if c.isalnum() or c in " _-" else "_" for c in self.name).rstrip()
            filename = f"{safe_name}.gif"
        filepath = Path(filename).resolve()
        plotter.open_gif(filepath)

        logger.info("Generating evolving GIF of scan solution '%s' at: '%s'", self.name, filepath)
        for pvalue, output in zip(self.x, self.outputs):
            if output is not None:
                plotter.clear()

                X, Y = value_magnitude(output.mesh)  # pyright: ignore[reportAttributeAccessIssue]
                Z = value_magnitude(output.z)  # pyright: ignore[reportAttributeAccessIssue]
                zlabel = output.zlabel  # pyright: ignore[reportAttributeAccessIssue]
                grid = pv.StructuredGrid(X, Y, Z)
                grid.point_data[zlabel] = Z.ravel(order="F")

                plotter.add_mesh(grid, **kwargs)
                plotter.add_text(f"{self.param_name} = {pvalue:.5f~P}", font_size=12)

                if title := output.title:
                    plotter.add_title(title, font_size=14)
                add_logo_to_plotter(plotter, avoid_duplicate=False)
                plotter.write_frame()

        plotter.close()
        if filepath.is_file():
            logger.info("Saved evolving GIF of scan solution '%s' to: '%s'", self.name, filepath)
        else:
            logger.error("Failed to save evolving GIF of scan solution '%s' to: '%s'", self.name, filepath)

        if show:
            if is_jupyter():
                from IPython.display import Image, display

                display(Image(str(filepath), width=600, height=400))
            else:
                logger.warning(
                    "Argument 'show=True' in pvgif method is currently only supported in Jupyter environments."
                )

        return filepath
