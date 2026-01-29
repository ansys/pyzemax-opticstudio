"""Logic associated with holding and performing convenient actions on multiple outputs."""

from collections import defaultdict
from itertools import chain
import logging
from typing import Iterable, overload

from ..env import is_jupyter
from ..utilities._type_aliases import DoubleArrayQuantityTy, RealQuantityTy
from ..utilities.plotting import auto_process_figure, get_fig_ax
from .outputs import Output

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
        """Retrieve a :class:`.Output` object by name, or a list of outputs by type."""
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
        """Add the specified `output` object to this solution."""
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

    def plot(self, show: bool = True, **kwargs):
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
        from matplotlib.figure import Figure
        import matplotlib.pyplot as plt

        figs: list[Figure] = []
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


class ParamScanSolution(Solution):
    """Solution from a parameter scan action."""

    def __init__(
        self,
        name: str,
        param,
        scan_array: DoubleArrayQuantityTy,
        scan_results: list,
        delta_mode: bool,
    ):
        """Construct the solution."""
        from ..parameter.base import NumericParameter

        if not isinstance(param, NumericParameter):
            raise TypeError()

        super().__init__(name)
        self.__param = param
        self.__param_name = self.param.name
        self.__initial_pvalue = param.value
        self.__x = scan_array
        self.__y = scan_results
        self.__delta_mode = delta_mode

    @property
    def initial_param_value(self) -> RealQuantityTy:
        """The initial value of the parameter (immediately before and after scan)."""
        return self.__initial_pvalue

    @property
    def min_x(self) -> RealQuantityTy:
        """Smallest value of the parameter scan range."""
        return self.x[0]  # pyright: ignore[reportIndexIssue]

    @property
    def max_x(self) -> RealQuantityTy:
        """Largest value of the parameter scan range."""
        return self.x[-1]  # pyright: ignore[reportIndexIssue]

    @property
    def num_points(self) -> int:
        """Number of scan points."""
        return self.__x.m.size

    @property
    def param(self):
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
    def y(self) -> list:
        """The results from the scan."""
        return self.__y


class OutputParamScanSolution(ParamScanSolution):
    """Solution from a parameter scan action performed on an analysis object."""

    def __init__(
        self,
        param,
        scan_arr: DoubleArrayQuantityTy,
        outputs: list[Output],
        delta_mode: bool,
    ):
        """Construct the solution."""
        super().__init__(
            f"{outputs[0].description} across {param.name}",
            param=param,
            scan_array=scan_arr,
            scan_results=outputs,
            delta_mode=delta_mode,
        )
        self.__output_type = type(outputs[0])

    @property
    def outputs(self) -> list[Output]:
        """The output objects generated by the scan at each step."""
        return self.y

    @auto_process_figure()
    def plot(self, show: bool = True, **kwargs):
        """Plot the results for each output produced by the parameter scan.

        Parameters
        ----------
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

        ax : :class:`matplotlib.Axes`
            The corresponding axes object(s).
        """
        from matplotlib.axes import Axes
        import matplotlib.cm as cm
        from matplotlib.colors import Normalize
        from matplotlib.figure import Figure
        import matplotlib.pyplot as plt
        from mpl_toolkits.axes_grid1 import make_axes_locatable

        if not hasattr(self.__output_type, "_scan_solution_plot_hook"):
            msg = (
                f"Output class {self.__output_type.__name__} has no plot hook method "
                "for scan solution plotting functionality."
            )
            logger.error(msg)
            raise RuntimeError(msg)

        kwargs.setdefault("constrained_layout", False)
        fig, ax = get_fig_ax(**kwargs)
        assert isinstance(fig, Figure)
        assert isinstance(ax, Axes)

        # Define a sequence of cmaps which will be used for each colorbar corresponding
        # to each entry of the list of labels which the Output produces
        if self.was_delta_scan:  # Use diverging colormaps for delta scans
            cmap_names = ("seismic", "BrBG", "PiYG", "Spectral", "RdGy")
        else:
            cmap_names = ("viridis", "cividis", "plasma", "inferno", "magma")

        cmap_labels: list[str] | None = getattr(self.outputs[0], "labels", None)
        if not cmap_labels:
            msg = (
                f"Output class {self.__output_type.__name__} has no labels property, or this "
                "is an empty list. Cannot continue with scan solution plotting."
            )
            logger.error(msg)
            raise RuntimeError(msg)

        n_maps = len(cmap_labels)
        if n_maps > len(cmap_names):
            msg = (
                f"Output class {self.__output_type.__name__} has {n_maps} labels, which is greater"
                f" than the current limit ({len(cmap_names)}). Aborting scan solution plotting."
            )
            logger.error(msg)
            raise RuntimeError(msg)

        cmaps = tuple(  # Construct the Colormap objects that we need
            plt.get_cmap(cmap, self.num_points) for i, cmap in enumerate(cmap_names) if i < n_maps
        )
        # Get the colors themselves from these maps for each point in the scan range
        all_colors = [tuple(cmap(i) for cmap in cmaps) for i in range(self.num_points)]

        for output, colors in zip(self.outputs, all_colors):
            output._scan_solution_plot_hook(fig, colors=colors)  # pyright: ignore[reportAttributeAccessIssue]

        # Make the colorbars, stacking them up on the RHS of the figure
        norm = Normalize(
            vmin=self.min_x.m - (self.initial_param_value.m if self.was_delta_scan else 0),
            vmax=self.max_x.m - (self.initial_param_value.m if self.was_delta_scan else 0),
        )
        divider = make_axes_locatable(ax)
        pad = 0.1
        pm = r"$\pm$" if self.was_delta_scan else ""
        pre_label = r"$\Delta$ " if self.was_delta_scan else ""
        for cmap, label in zip(cmaps, cmap_labels):
            cax = divider.append_axes("right", size="5%", pad=pad)
            fig.colorbar(
                cm.ScalarMappable(norm=norm, cmap=cmap),
                cax=cax,
                orientation="vertical",
                label=pre_label + f"{self.param_name} [{pm}{self.x.u:~P}] for {label}",
            )
            pad += 0.7

        ax.set_title(self.name)
        ax.autoscale(enable=True, tight=True)

        return fig, ax
