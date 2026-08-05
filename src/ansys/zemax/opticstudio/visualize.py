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

"""Visualization utilities for OpticStudio systems."""

from collections.abc import Callable
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from rich.progress import Progress

from .env import tighten_log_level
from .opsys.nsc import NscSystem
from .utilities.misc import random_system_name
from .utilities.plotting import get_fig_ax
from .utilities.reqs import requires_package

if TYPE_CHECKING:
    from matplotlib.figure import Figure
    from pyvista import Plotter

    from .opsys import OpticalSystem

logger = logging.getLogger(__name__)


def _default_titler(i: int, opsys: "OpticalSystem") -> str:
    """Generate a default title for design files."""
    mf_value = opsys.calculate_merit_function()
    return f"Design {i+1}: {mf_value:.5g}"


@requires_package("pyvista", opt_group="graphics")
def draw_design_files(
    directory: Path | str,
    *,
    file_pattern: str = "*.zmx",
    max_designs: int | None = None,
    nrows: int = 2,
    titler: Callable[[int, "OpticalSystem"], str] | None = _default_titler,
    on_load_callback: Callable[[int, "OpticalSystem"], None] | None = None,
    link_views: bool = True,
    show: bool = True,
    show_progress: bool = True,
    **kwargs,
) -> "Plotter":
    """Draw a sequence of OpticStudio design files, loaded from a specified directory, in a grid layout.

    .. note::

        This function will typically be much slower than :func:`static_draw_design_files`, as it will render
        the full 3D layout of each design using PyVista - providing fully interactive 3D visualizations at the
        cost of performance. If you only need quick static images of the designs, consider using
        :func:`static_draw_design_files` instead.

    Parameters
    ----------
    directory : Path | str
        The directory containing the design files.

    file_pattern : str, optional
        The glob pattern to match design files, by default "*.zmx".

    max_designs : int | None, optional
        The maximum number of designs to draw. If None, all matching designs will be drawn.

        If this argument is not provided, or is set to a large number, and the directory contains a large number of
        design files, then this function may take a long time to complete, and may consume a large amount of memory.

        Default: None

    nrows : int, optional
        The number of rows in the grid layout.

        Default: 2

    titler : Callable[[int, :class:`.OpticalSystem`], str] | None, optional
        A function that takes the index of the design and the system object, and returns a title
        string for the subplot.

        Default: a function that returns the design number and its merit function value.

    on_load_callback : Callable[[int, :class:`.OpticalSystem`], None] | None, optional
        A callback function that is called after each design is loaded, with the index of the design
        and the system object as arguments.

        Default: None

    link_views : bool, optional
        Whether to link the views of the subplots, so that they rotate and zoom together.

        Default: True

    show : bool, optional
        Whether to show the plotter after drawing the designs.

        Default: True

    **kwargs
        Additional keyword arguments to pass to the :meth:`.SeqSystem.draw` or
        :meth:`.NscSystem.draw` method calls.

    Returns
    -------
    Plotter
        The PyVista plotter object containing the drawn designs.
    """
    import pyvista as pv

    from .launcher import get_zos

    zos = get_zos()
    target_dir = Path(directory)
    seq_samples = list(target_dir.glob(file_pattern))
    if not seq_samples:
        raise RuntimeError(f"No design files found in '{target_dir}' matching pattern '{file_pattern}'.")

    logger.info(f"Found {len(seq_samples)} design files in '{target_dir}' matching pattern '{file_pattern}'.")
    if max_designs is not None:
        if max_designs < 1:
            raise ValueError("max_designs must be a positive integer.")
        seq_samples = seq_samples[:max_designs]

    if nrows < 1:
        raise ValueError("nrows must be a positive integer.")
    ncols = (len(seq_samples) + nrows - 1) // nrows
    pl = pv.Plotter(shape=(nrows, ncols))
    logger.info(f"Designs will be drawn in a grid layout of {nrows} rows and {ncols} columns.")

    with tighten_log_level("WARNING"):
        with zos.make_new_system("seq", random_system_name()) as tmpsys:
            with Progress(transient=True, disable=not show_progress) as progress:
                task = progress.add_task("Drawing designs...", total=len(seq_samples))

                for i, sample in enumerate(seq_samples):
                    opsys = zos.load(sample, opsys=tmpsys, no_analyses=True)
                    if on_load_callback is not None:
                        on_load_callback(i, opsys)

                    if isinstance(opsys, NscSystem):
                        sys_kwargs = kwargs.copy()
                        sys_kwargs.setdefault("show_ray_read_progress", False)
                        if ray_color_by := sys_kwargs.pop("ray_color_by", None):
                            if ray_color_by == "field":
                                sys_kwargs["ray_color_by"] = "source"
                            else:
                                sys_kwargs["ray_color_by"] = ray_color_by
                    else:
                        sys_kwargs = kwargs

                    pl.subplot(*divmod(i, ncols))
                    opsys.draw(
                        plotter=pl,
                        title=titler(i, opsys) if titler else True,
                        show=False,
                        **sys_kwargs,
                    )

                    if show_progress:
                        progress.advance(task)

    if link_views:
        pl.link_views()
    if show:
        pl.show()

    return pl


@requires_package("matplotlib", opt_group="graphics")
def static_draw_design_files(
    directory: Path | str,
    mode: Literal["cross-section", "3d layout", "shaded model"],
    *,
    file_pattern: str = "*.zmx",
    max_designs: int | None = None,
    nrows: int = 2,
    titler: Callable[[int, "OpticalSystem"], str] | None = _default_titler,
    on_load_callback: Callable[[int, "OpticalSystem"], None] | None = None,
    header: str | bool = True,
    show: bool = True,
    show_progress: bool = True,
    **kwargs,
) -> "Figure":
    """Draw a sequence of OpticStudio design file images, loaded from a specified directory, in a grid layout.

    .. note::

        This function will typically be much faster than :func:`draw_design_files`, as it will render static images
        of each design using Matplotlib - providing quick visualizations at the cost of interactivity. If you need
        fully interactive 3D visualizations of the designs, consider using :func:`draw_design_files` instead.

    Parameters
    ----------
    directory : Path | str
        The directory containing the design files.

    mode : {"cross-section", "3d layout", "shaded model"}
        The mode in which to export the design file images.

        Note that if "cross-section" is specified, and any design files are non-sequential, the function will
        automatically switch to "3d layout" mode for those designs, as cross-section images are not supported for
        non-sequential systems.

    file_pattern : str, optional
        The glob pattern to match design files, by default "*.zmx".

    max_designs : int | None, optional
        The maximum number of designs to draw. If None, all matching designs will be drawn.

        Default: None

    nrows : int, optional
        The number of rows in the grid layout.

        Default: 2

    titler : Callable[[int, :class:`.OpticalSystem`], str] | None, optional
        A function that takes the index of the design and the system object, and returns a title
        string for the subplot.

        Default: a function that returns the design number and its merit function value.

    on_load_callback : Callable[[int, :class:`.OpticalSystem`], None] | None, optional
        A callback function that is called after each design is loaded, with the index of the design
        and the system object as arguments.

        Default: None

    header : str | bool, optional
        A string to use as the header for the figure, or True to use a default header.

        Default: True

    show : bool, optional
        Whether to show the plotter after drawing the designs.

        Default: True

    **kwargs
        Additional keyword arguments to pass to the :meth:`.SeqSystem.static_draw` or
        :meth:`.NscSystem.static_draw` method calls.

    Returns
    -------
    Figure
        The matplotlib figure object containing the drawn designs.
    """
    import matplotlib.pyplot as plt

    from .launcher import get_zos

    zos = get_zos()
    target_dir = Path(directory)
    seq_samples = list(target_dir.glob(file_pattern))
    if not seq_samples:
        raise RuntimeError(f"No design files found in '{target_dir}' matching pattern '{file_pattern}'.")

    logger.info(f"Found {len(seq_samples)} design files in '{target_dir}' matching pattern '{file_pattern}'.")
    if max_designs is not None:
        if max_designs < 1:
            raise ValueError("max_designs must be a positive integer.")
        seq_samples = seq_samples[:max_designs]

    if nrows < 1:
        raise ValueError("nrows must be a positive integer.")
    ncols = (len(seq_samples) + nrows - 1) // nrows
    fig, axes = get_fig_ax(nrows=nrows, ncols=ncols, squeeze=False)
    logger.info(f"Designs will be drawn in a grid layout of {nrows} rows and {ncols} columns.")

    with tighten_log_level("WARNING"):
        with zos.make_new_system("seq", random_system_name()) as tmpsys:
            with Progress(transient=True, disable=not show_progress) as progress:
                task = progress.add_task("Drawing design images...", total=len(seq_samples))

                for i, sample in enumerate(seq_samples):
                    opsys = zos.load(sample, opsys=tmpsys, no_analyses=True)
                    if on_load_callback is not None:
                        on_load_callback(i, opsys)

                    ax = axes[divmod(i, ncols)]  # type: ignore
                    fig.sca(ax)

                    if isinstance(opsys, NscSystem):
                        opsys.static_draw(
                            "3d layout" if mode == "cross-section" else mode,
                            fig=fig,
                            title=titler(i, opsys) if titler else True,
                            show=False,
                            **kwargs,
                        )
                    else:
                        opsys.static_draw(
                            mode,
                            fig=fig,
                            title=titler(i, opsys) if titler else True,
                            show=False,
                            **kwargs,
                        )

                    if show_progress:
                        progress.advance(task)

    axes = axes.flatten()  # type: ignore
    for ax in axes[len(seq_samples) :]:
        ax.axis("off")

    if header is True:
        existing_header = (fig.get_suptitle() or "").split("\n", 1)[0]
        header_text = (
            f"{existing_header}\n{len(seq_samples)} designs from {target_dir}"
            if existing_header
            else f"{len(seq_samples)} designs from {target_dir}"
        )
        fig.suptitle(header_text)
    elif isinstance(header, str):
        fig.suptitle(header)

    if show:
        plt.show()

    return fig
