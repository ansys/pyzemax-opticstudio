"""Plotting utility functions."""

from functools import wraps
import importlib.resources as pkg_resources
from typing import Literal

from ..env import is_jupyter


def add_logo_to_figure(fig, **kwargs):
    """Embed the PyZOS logo in the lower-left (default) corner of the matplotlib figure `fig`.

    Parameters
    ----------
    fig : :class:`matplotlib.Figure`
        A handle to a figure object.

    kwargs : Keyword Arguments
        Optional arguments to forward to :meth:`matplotlib.Figure.figimage`.

    Returns
    -------
    figimage : :class:`matplotlib.FigureImage`
        The image object added to the figure.
    """
    import matplotlib.image as mpimg
    import matplotlib.pyplot as plt

    assert isinstance(fig, plt.Figure)

    kwargs.setdefault("alpha", 0.8)
    kwargs.setdefault("xo", 2)
    kwargs.setdefault("yo", 2)
    with pkg_resources.path("ansys.zos.com._assets", "pyzos_logo_dark.png") as path:
        logo = mpimg.imread(path)
        return fig.figimage(logo, **kwargs)


def auto_process_figure(show: bool = True, add_logo: bool = True):
    """Decorate automated plotting functions."""
    import matplotlib.pyplot as plt

    def decorator(plot_func):
        @wraps(plot_func)
        def wrapper(*args, **kwargs):
            fig, ax = plot_func(*args, **kwargs)
            add_logo_ = kwargs.pop("add_logo", add_logo)
            if add_logo_:
                add_logo_to_figure(fig)

            show_ = kwargs.pop("show", show)
            if show_ and not is_jupyter():
                plt.show(block=True)

            return fig, ax

        return wrapper

    return decorator


def make_scaled_colorbar(
    ax,
    mappable,
    position: Literal["left", "right", "bottom", "top"] = "right",
    size="5%",
    pad=0.05,
    **kwargs,
):
    """Attach a colorbar to a matplotlib Axes object with default scaling."""
    from matplotlib.pyplot import Axes
    from mpl_toolkits.axes_grid1 import make_axes_locatable

    ax_: Axes = ax
    divider = make_axes_locatable(ax_)
    cax = divider.append_axes(position, size=size, pad=pad)
    return ax_.figure.colorbar(mappable, cax=cax, **kwargs)
