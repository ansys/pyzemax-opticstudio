"""Plotting utility functions."""

from functools import wraps
import importlib.resources as pkg_resources
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, Optional, Sequence, Union

import numpy as np

from .. import Quantity
from ..env import get_windows_theme, is_jupyter
from ..utilities._type_aliases import AnyArrayTy
from .misc import is_path_like

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure
    from matplotlib.image import FigureImage
    from mpl_toolkits.mplot3d import Axes3D
    from pyvista import Plotter

logger = logging.getLogger(__name__)


def add_logo_to_figure(fig: "Figure", **kwargs: Any) -> Optional["FigureImage"]:
    """Embed the PyZemax logo in the lower-left (default) corner of the matplotlib figure `fig`.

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

    if getattr(fig, "has_pyzemax_logo", False):
        return None

    kwargs.setdefault("alpha", 0.8)
    kwargs.setdefault("xo", 2)
    kwargs.setdefault("yo", 2)

    assets_root = pkg_resources.files("ansys.zemax.opticstudio._assets")
    if has_dark_background():
        file = assets_root / "pyzemax_logo_light.png"
    else:
        file = assets_root / "pyzemax_logo_dark.png"

    logo = mpimg.imread(file)  # pyright: ignore[reportArgumentType]
    img = fig.figimage(logo, **kwargs)

    setattr(fig, "has_pyzemax_logo", True)
    return img


def auto_process_figure(show: bool = True, add_header: bool = True, add_logo: bool = True):
    """Decorate automated plotting functions."""
    import matplotlib.pyplot as plt

    def decorator(plot_func):
        @wraps(plot_func)
        def wrapper(self, *args, **kwargs):
            fig, ax = plot_func(self, *args, **kwargs)
            add_logo_ = kwargs.pop("add_logo", add_logo)
            if add_logo_:
                add_logo_to_figure(fig)

            header_ = kwargs.pop("header", add_header)
            if header_ == True:
                header_ = getattr(self, "header", None) or default_header_text()
            if header_:
                fig.suptitle(header_, color="#E6B800", alpha=0.5)

            show_ = kwargs.pop("show", show)
            if show_ and not is_jupyter():
                plt.show(block=True)

            return fig, ax

        return wrapper

    return decorator


def auto_process_plotter(show: bool = True, add_logo: bool = True):
    """Decorate automated PyVista plotting functions.

    This is the PyVista equivalent of :func:`auto_process_figure`. It wraps a
    plotting method that returns a :class:`pyvista.Plotter`, optionally adding
    the PyZemax logo and calling :meth:`pyvista.Plotter.show`.

    Parameters
    ----------
    show : bool
        Whether to call :meth:`pyvista.Plotter.show` after the plot function
        has returned.

        Default: True

    add_logo : bool
        Whether to embed the PyZemax logo in the plotter window.

        Default: True
    """

    def decorator(plot_func):
        @wraps(plot_func)
        def wrapper(self, *args, **kwargs):
            plotter: "Plotter" = plot_func(self, *args, **kwargs)

            add_logo_ = kwargs.pop("add_logo", add_logo)
            if add_logo_:
                add_logo_to_plotter(plotter)

            show_ = kwargs.pop("show", show)
            if show_:
                logger.info("Displaying PyVista plotter. This may take a moment if the grid resolution is high.")
                plotter.show()

            return plotter

        return wrapper

    return decorator


def add_logo_to_plotter(plotter: "Plotter") -> None:
    """Embed the PyZemax logo in the lower-left corner of a PyVista plotter.

    Parameters
    ----------
    plotter : :class:`pyvista.Plotter`
        A PyVista plotter instance.
    """
    import pyvista as pv

    if getattr(plotter, "has_pyzemax_logo", False):
        return

    assets_root = pkg_resources.files("ansys.zemax.opticstudio._assets")
    if has_dark_background(color=plotter.background_color.float_rgb):
        file = assets_root / "pyzemax_logo_light.png"
    else:
        file = assets_root / "pyzemax_logo_dark.png"

    try:
        plotter.add_logo_widget(str(file), position=(0.005, 0.005), size=(0.15, 0.05), opacity=0.8)
    except Exception:
        logger.debug("Could not add logo widget to PyVista plotter.", exc_info=True)

    pv.set_new_attribute(plotter, "has_pyzemax_logo", True)


def auto_plot_output_2D_data(
    out,
    ax: "Axes",
    plot_type: Literal["image", "surface", "contour", "contourf"] = "image",
    log: bool = False,
    cmap: str | None = None,
    **surface_kwargs,
):
    """Automatically plot 2D data from the `z` attribute of the object `out`."""
    import matplotlib.colors as _colors
    import matplotlib.pyplot as plt

    getattr_out = lambda attr, default=None: (
        out.get(attr, default) if isinstance(out, dict) else getattr(out, attr, default)
    )
    get_q_mag = lambda q: q.m if isinstance(q, Quantity) else q

    try:
        z = get_q_mag(getattr_out("z"))
    except:
        raise RuntimeError(f"Object {repr(out)} has no 'z' attribute!")

    if not isinstance(z, np.ndarray) or z.ndim != 2:
        raise RuntimeError(f"Expected 'z' attribute of object {repr(out)} to be a 2D numpy array")

    cmap_ = plt.get_cmap(cmap)
    norm = _colors.LogNorm() if log else None

    im_kwargs = {"origin": "lower", "cmap": cmap_, "norm": norm}
    try:
        extent = get_q_mag(getattr_out("extent"))
        im_kwargs["extent"] = extent
    except:
        pass

    match plot_type:
        case "image":
            surf = ax.imshow(z, **im_kwargs)
            make_scaled_colorbar(ax, surf, label=getattr_out("zlabel", ""))
        case "surface":
            try:
                mesh = get_q_mag(getattr_out("mesh"))
            except:
                raise RuntimeError(f"Object {repr(out)} has no 'mesh' attribute!")

            surface_kwargs["cmap"] = cmap_
            if surface_kwargs.get("shade", False) or (
                "color" in surface_kwargs or "facecolors" in surface_kwargs or "edgecolor" in surface_kwargs
            ):
                surface_kwargs.pop("cmap")

            X, Y = mesh
            Z = np.log10(z) if log else z

            ax = replace_with_3d_ax(ax)
            surf = ax.plot_surface(X, Y, Z, **surface_kwargs)

            xmin = get_q_mag(getattr_out("xmin", None))
            xmax = get_q_mag(getattr_out("xmax", None))
            ymin = get_q_mag(getattr_out("ymin", None))
            ymax = get_q_mag(getattr_out("ymax", None))
            ax.set_xlim(xmin, xmax)
            ax.set_ylim(ymin, ymax)

            if zlabel := getattr_out("zlabel", None):
                if log:
                    ax.set_zlabel("log10 " + zlabel)
                else:
                    ax.set_zlabel(zlabel)
        case "contour" | "contourf":
            try:
                mesh = get_q_mag(getattr_out("mesh"))
            except:
                raise RuntimeError(f"Object {repr(out)} has no 'mesh' attribute!")

            X, Y = mesh
            plotter = ax.contour if plot_type == "contour" else ax.contourf
            surf = plotter(X, Y, z, **im_kwargs)
            make_scaled_colorbar(ax, surf, label=getattr_out("zlabel", ""))
        case _:
            raise ValueError(
                f"Unrecognized plot_type argument '{plot_type}', expected one "
                "of: 'image', 'surface', 'contour', 'contourf'."
            )

    return ax, surf


def auto_plot_pv_mesh_data(out, plotter: "Plotter", **kwargs) -> "Plotter":
    """Automatically plot 2D data from the `z` attribute of the object `out` onto a PyVista plotter."""
    import pyvista as pv

    getattr_out = lambda attr, default=None: (
        out.get(attr, default) if isinstance(out, dict) else getattr(out, attr, default)
    )
    get_q_mag = lambda q: q.m if isinstance(q, Quantity) else q

    try:
        z = get_q_mag(getattr_out("z"))
    except:
        raise RuntimeError(f"Object {repr(out)} has no 'z' attribute!")

    if not isinstance(z, np.ndarray) or z.ndim != 2:
        raise RuntimeError(f"Expected 'z' attribute of object {repr(out)} to be a 2D numpy array")

    try:
        mesh = get_q_mag(getattr_out("mesh"))
    except:
        raise RuntimeError(f"Object {repr(out)} has no 'mesh' attribute!")

    X, Y = mesh
    Z = z

    # Replace NaNs with zero for meshing, but track the mask for display
    nan_mask = np.isnan(Z)
    Z_filled = np.where(nan_mask, 0.0, Z)

    zlabel = out.zlabel if hasattr(out, "zlabel") else out.get("zlabel", "")
    mesh_kwargs = dict(
        show_edges=False,
        show_scalar_bar=True,
        lighting=True,
        nan_color="lightgray",
        nan_opacity=0.0,
        scalars=zlabel,
    )
    mesh_kwargs.update(kwargs)

    grid = pv.StructuredGrid(X, Y, Z_filled)
    scalars = Z.ravel(order="F")
    grid.point_data[zlabel] = scalars
    plotter.add_mesh(grid, **mesh_kwargs)  # type: ignore
    plotter.add_axes()  # pyright: ignore[reportCallIssue]

    return plotter


def get_fig_ax(
    fig: Optional["Figure"] = None, **kwargs
) -> tuple["Figure", Union["Axes", Sequence["Axes"], AnyArrayTy]]:
    """Retrieve or construct a figure and its current Axes handle.

    Parameters
    ----------
    fig : :class:`matplotlib.Figure`
        A pre-existing figure. The current Axes of this figure will
        be used.

        Default: None, such that a new figure is created with one Axes is created.

    kwargs : Keyword Arguments
        Arguments to pass to :func:`matplotlib.pyplot.subplots` if `fig` is None.

    Returns
    -------
        fig : :class:`matplotlib.Figure`
            The figure object.

        ax : :class:`matplotlib.Axes`
            The corresponding current axes object.
    """
    from matplotlib.figure import Figure
    import matplotlib.pyplot as plt

    if fig is None:
        kwargs.setdefault("constrained_layout", True)
        return plt.subplots(**kwargs)

    if not isinstance(fig, Figure):
        raise TypeError("Expected fig to be a matplotlib Figure object")

    reqd_rows = kwargs.get("nrows", 0)
    reqd_cols = kwargs.get("ncols", 0)

    if reqd_rows or reqd_cols:
        reqd_rows = max(reqd_rows, 1)
        reqd_cols = max(reqd_cols, 1)

        num_axes = len(fig.axes)
        reqd_axes = reqd_rows * reqd_cols
        if num_axes < reqd_axes:
            for _ in range(reqd_axes - num_axes):
                fig.add_subplot(reqd_rows, reqd_cols, num_axes + 1)
                num_axes += 1

        ax = np.array(fig.axes).reshape(reqd_rows, reqd_cols)
    else:
        ax = fig.gca()

    return fig, ax  # pyright: ignore[reportReturnType]


def get_fig_ax3d(fig: Optional["Figure"] = None) -> tuple["Figure", "Axes3D"]:
    """Retrieve or construct a figure and its current Axes3D handle.

    Parameters
    ----------
    fig : :class:`matplotlib.Figure`
        A pre-existing figure. The current Axes3D of this figure will
        be used (or replaced with a new Axes3D if not in 3D projection).

        Default: None, such that a new figure is created with one Axes is created.

    Returns
    -------
        fig : :class:`matplotlib.Figure`
            The figure object.

        ax : :class:`matplotlib.Axes3D`
            The corresponding current axes object.
    """
    import matplotlib.pyplot as plt

    if fig is None:
        fig = plt.figure()
        ax = fig.add_subplot(projection="3d")
    else:
        from matplotlib.figure import Figure

        if not isinstance(fig, Figure):
            raise TypeError("Expected fig to be a matplotlib Figure object")
        ax = replace_with_3d_ax(fig.gca())

    return fig, ax


def has_dark_background(color: tuple[float, float, float] | str | None = None, lum_thresh: float = 0.5) -> bool:
    """Check whether the background `color` is dark.

    Parameters
    ----------
    color : tuple[float] | str
        A color value.

        Default: None, such that ``matplotlib.rcParams["figure.facecolor"]`` is used.

    lum_thresh : float
        The threshold for luminance. If the luminance of `color` is below `lum_thresh`
        then the color will be considered dark.

        Default: 0.5

    Returns
    -------
    flag : bool
        True if the luminance of `color` is less than `lum_thresh`, False otherwise.
    """
    import matplotlib as mpl
    from matplotlib.colors import to_rgba

    if color is None:
        color_ = mpl.rcParams.get("figure.facecolor", "white")
    else:
        color_ = color

    r, g, b, _ = to_rgba(color_)

    # standard formula for luminance
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return luminance < lum_thresh


def load_style_sheet(style: str | dict[str, Any] | Path):
    """Load a matplotlib style sheet via :func:`matplotlib.style.use`.

    Parameters
    ----------
    style : str | dict[str] | Path
        The style specification to use. This is simply forwarded to the
        function :func:`matplotlib.style.use`, except in the cases where
        `style` matches a `.mplstyle` file name in the assets of this
        package. In that case, the matching style sheet file will be used.
    """
    import matplotlib.pyplot as plt

    if isinstance(style, str):
        assets_root = pkg_resources.files("ansys.zemax.opticstudio._assets")

        if style == "pyzemax-auto":
            # Automatically select the theme based on the current Windows theme
            style = "pyzemax-dark" if get_windows_theme() == "dark" else "pyzemax-default"

        for file in assets_root.iterdir():
            if file.is_file() and file.name == f"{style}.mplstyle":
                style = file  # pyright: ignore[reportAssignmentType]
                break

    plt.style.use(style)
    if isinstance(style, (str, Path)):
        logger.info("Using matplotlib style: '%s'", Path(style).name if is_path_like(style) else style)


def make_scaled_colorbar(
    ax: "Axes",
    mappable,
    position: Literal["left", "right", "bottom", "top"] = "right",
    size="5%",
    pad=0.05,
    **kwargs,
):
    """Attach a colorbar to a matplotlib Axes object with default scaling."""
    from mpl_toolkits.axes_grid1 import make_axes_locatable

    divider = make_axes_locatable(ax)
    cax = divider.append_axes(position, size=size, pad=pad)
    return ax.figure.colorbar(mappable, cax=cax, **kwargs)


def replace_with_3d_ax(ax: "Axes") -> "Axes3D":
    """Replace the given Axes object with a new one in 3D projection mode."""
    from mpl_toolkits.mplot3d import Axes3D

    if isinstance(ax, Axes3D):  # already in 3D projection, do nothing
        return ax

    fig = ax.figure

    row, col, start, _ = ax.get_subplotspec().get_geometry()  # pyright: ignore[reportOptionalMemberAccess]
    fig.delaxes(ax)

    return fig.add_subplot(row, col, start + 1, projection="3d")


def default_header_text(opsys=None) -> str:
    """Construct a string of default super-title / header text for the given `opsys`."""
    from .. import _SESSION

    if _SESSION.active:
        zos = _SESSION.zos
        assert zos is not None
        if opsys is None:
            opsys = zos.primary_system

        license = zos.license_type
        version = zos.version
        lens_file = opsys.filepath
        lens_title = opsys.title
        lens_author = opsys.author
    else:
        license = _SESSION.cache.get("license")
        version = _SESSION.cache.get("zos_version")
        lens_file = None  # currently no way to tell which file an output came from after closing
        lens_title = None
        lens_author = None

    txt = "Ansys Zemax OpticStudio"
    if license:
        license = license.name.replace("Edition", "")
        txt += " " + license
    if version:
        txt += " " + str(version.info)
    if lens_file:
        txt += "\n" + lens_file.name
    if lens_title:
        txt += f"\n\n{lens_title}"
    if lens_author:
        txt += f"\nAuthor: {lens_author}"

    return txt
