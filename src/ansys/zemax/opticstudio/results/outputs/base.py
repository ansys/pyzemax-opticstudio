"""Base output object and associated logic."""

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class Output:
    """Base class for storing any kind of results."""

    def __init__(self, key: str = None, label: str = None):
        """Construct the output."""
        if key is None and label:
            key = label
        elif label is None and key:
            label = key

        self.__key = key
        self.__label = label

    @property
    def description(self) -> str:
        """A brief description of what the output represents."""
        return ""

    @property
    def key(self) -> str | None:
        """The key that was given to the output object on creation."""
        return self.__key

    @property
    def label(self) -> str | None:
        """The label that was given to the output object on creation."""
        return self.__label

    def save_plot(self, filename: str | Path, **kwargs):
        """Save the resulting figure from a :meth:`.Output.plot` call to `filename`.

        If the output does not have plotting functionality defined, then this method
        will log an error and do nothing else.

        Parameters
        ----------
        filename : str | Path
            File to save the generated figure image to.

        kwargs : Keyword Arguments
            Arguments to forward to :meth:`.Output.plot`.
        """
        import matplotlib.pyplot as plt

        if kwargs.pop("show", False):
            logger.warning(
                "Ignoring keyword argument 'show=True' in save_plot call, the figure "
                "will only be saved not displayed."
            )
        res = self.plot(show=False, **kwargs)
        if res is None:
            logger.error("Nothing to save - no plot has been generated!")
        else:
            fig, _ = res
            fig.savefig(filename, bbox_inches="tight")
            logger.info("Saved %s figure to: '%s'", type(self).__name__, Path(filename).resolve())
            plt.close(fig)

    def plot(self, fig=None, title: str | bool = True, show: bool = True, **kwargs):
        """Plot the results.

        .. warning::

            Calling this method will only issue a log error, stating that no plotting functionality
            has been defined for the output, if the method has not been overridden in a sub-class.

        Parameters
        ----------
        fig : :class:`matplotlib.Figure`
            A pre-existing figure to plot the results onto. The current axis of this figure will
            be used.

            Default: None, such that a new figure is created.

        title : str | bool
            A custom title string, or flag indicating whether to generate a default title.

            Default: True, such that the default title (if applicable) is used.

        show : bool
            Whether to display the resulting figure. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots will automatically
            be shown anyway after the execution of a cell.

            Default: True

        Returns
        -------
        fig : :class:`matplotlib.Figure`
            The figure object.

        ax : :class:`matplotlib.Axes`
            The corresponding axes object(s).
        """
        logger.error("Output class %s has no plotting functionality defined.", type(self).__name__)
