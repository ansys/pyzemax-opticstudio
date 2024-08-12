"""Logic associated with holding and performing convenient actions on multiple outputs."""

import logging

from .output import BaseOutput, MultiGridOutput, MultiSeriesOutput

logger = logging.getLogger(__name__)


class Solution:
    """A wrapper around multiple :class:`.Output` (or output-like) objects.

    This provides a convenient interface through which results from several analysis
    executions can be accessed, serialized, and plotted. If a `key` was provided to
    an :class:`.Output` when performing the analysis run call, then the corresponding
    output can be obtained from the solution via ``solution[key]``.

    A typical pattern with this class is to inform an :class:`.Analysis` instance
    to use a solution via :meth:`.Analysis.use_solution`. All :class:`.Output` objects,
    generated via calls to :meth:`.Analysis.run`, will then be stored in the solution
    object associated with the analysis (which can be obtained via :attr:`.Analysis.solution`).
    """

    def __init__(self, name: str):
        """Construct the solution."""
        self.__name = name
        self.__outputs: list[BaseOutput] = []
        self.__aliases = {}

    def __getitem__(self, key):
        """Retrieve the :class:`.Output` object by key or index."""
        try:
            return self.__aliases.get(key) or self.__outputs[int(key)]
        except IndexError:
            raise KeyError(f"Could not find an Output object corresponding to key / index: {key}")

    @property
    def name(self):
        """Name of the solution."""
        return self.__name

    def append(self, output: BaseOutput):
        """Add the specified `output` object to this solution."""
        self.__outputs.append(output)
        if output.key:
            self.__aliases[output.key] = output
            logger.debug("Added an output (key: '%s') to solution \"%s\"", output.key, self.name)
        else:
            logger.debug('Added an output to solution "%s"', self.name)

    def plot_series(self, fig=None, **kwargs):
        """Plot all 1D type data, across all the child outputs, on a single figure."""
        import matplotlib.pyplot as plt

        if fig is None:
            fig = plt.figure()

        for out in filter(lambda x: isinstance(x, MultiSeriesOutput), self.__outputs):
            out.plot(fig=fig, **kwargs)

        plt.title(self.name)
        return fig

    def plot_grids(self, **kwargs):
        """Plot all 2D type data, across all the child outputs, on multiple image plot figures."""
        import matplotlib.pyplot as plt

        figs = []
        for out in filter(lambda x: isinstance(x, MultiGridOutput), self.__outputs):
            figs.extend(out.plot(**kwargs))
            plt.title(self.name)

        return figs
