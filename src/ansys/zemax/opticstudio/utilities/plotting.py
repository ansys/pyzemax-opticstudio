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
from .reqs import requires_package

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure
    from matplotlib.image import FigureImage
    from mpl_toolkits.mplot3d import Axes3D
    from pyvista import Plotter
    from pyvista.jupyter import JupyterBackendOptions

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

    def decorator(plot_func):
        @requires_package("matplotlib", opt_group="graphics", feature_name="automated plotting")
        @wraps(plot_func)
        def wrapper(self, *args, **kwargs):
            import matplotlib.pyplot as plt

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


def auto_process_plotter(
    show: bool = True, add_logo: bool = True, jupyter_backend: Optional["JupyterBackendOptions"] = None
):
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

    jupyter_backend : str
        The name of the Jupyter backend to use when displaying the plotter in a Jupyter notebook.

        Default: None, such that PyVista chooses the default backend based on the environment.
    """

    def decorator(plot_func):
        @requires_package("pyvista", opt_group="graphics", feature_name="3D visualization")
        @wraps(plot_func)
        def wrapper(self, *args, **kwargs):
            plotter: "Plotter" = plot_func(self, *args, **kwargs)

            add_logo_ = kwargs.pop("add_logo", add_logo)
            if add_logo_:
                add_logo_to_plotter(plotter)

            show_ = kwargs.pop("show", show)
            if show_:
                logger.info("Displaying PyVista plotter. This may take a moment...")
                plotter.show(jupyter_backend=kwargs.pop("jupyter_backend", jupyter_backend))

            return plotter

        return wrapper

    return decorator


def add_logo_to_plotter(plotter: "Plotter", avoid_duplicate: bool = True) -> None:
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
        plotter.add_logo_widget(str(file), position=(0.005, 0.005), size=(0.15, 0.05), opacity=0.8)  # type: ignore
    except Exception:
        logger.debug("Could not add logo widget to PyVista plotter.", exc_info=True)

    if avoid_duplicate:
        pv.set_new_attribute(plotter, "has_pyzemax_logo", True)


def auto_plot_output_2D_data(
    out,
    ax: "Axes",
    plot_type: Literal["image", "surface", "contour", "contourf"] = "image",
    log: bool = False,
    cmap: Optional[Union[str, "Colormap"]] = None,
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

    grid = pv.StructuredGrid(X, Y, Z)
    scalars = Z.ravel(order="F")
    grid.point_data[zlabel] = scalars
    plotter.add_mesh(grid, **mesh_kwargs)  # type: ignore
    plotter.add_axes()  # pyright: ignore[reportCallIssue]

    return plotter


def auto_plot_pv_triangle_data(
    out,
    plotter: "Plotter",
    color_by: Optional[Literal["surface", "object", "none"]] = "surface",
    surface_opacity: float | dict[int, float] | None = None,
    **kwargs,
) -> "Plotter":
    """Automatically plot triangle mesh data from a shaded-model-like output onto a PyVista plotter.

    The object ``out`` is expected to expose these attributes:

    - ``coords`` with shape ``(N, 3, 3)``
    - ``normals`` with shape ``(N, 3, 3)`` (optional but recommended)
    - ``surface_index`` with shape ``(N, 3)``
    - ``object_index`` with shape ``(N, 3)``

    Parameters
    ----------
    color_by : {"surface", "object", "none"} | None
        Categorical index to use for mesh coloring.

        - ``"surface"``: color by triangle surface index.
        - ``"object"``: color by triangle object index.
        - ``"none"`` or ``None``: use a uniform mesh color.

        Default: "surface"

    surface_opacity : float | dict[int, float] | None
        Mesh opacity as a fraction in [0, 1].

        - If a float, this is applied to all surfaces.
        - If a dict, keys are surface numbers and values are per-surface opacity fractions.
          The special key ``-1`` acts as the default for surfaces not explicitly listed.

        Default: None, such that standard PyVista opacity behavior applies.
    """
    import pyvista as pv

    def _to_alpha_fraction(value: float, label: str) -> float:
        try:
            p = float(value)
        except Exception as ex:
            raise TypeError(f"Expected {label} to be a numeric fraction, got {value!r}.") from ex

        if not np.isfinite(p):
            raise ValueError(f"Expected {label} to be finite, got {p!r}.")
        if p < 0.0 or p > 1.0:
            raise ValueError(f"Expected {label} in [0, 1], got {p}.")
        return p

    color_mode = "none" if color_by is None else color_by
    if color_mode not in {"surface", "object", "none"}:
        raise ValueError("Expected color_by to be one of 'surface', 'object', or 'none', " f"got '{color_by}'.")

    getattr_out = lambda attr, default=None: (
        out.get(attr, default) if isinstance(out, dict) else getattr(out, attr, default)
    )
    get_q_mag = lambda q: q.m if isinstance(q, Quantity) else q

    try:
        qcoords = getattr_out("coords")
        if not isinstance(qcoords, Quantity):
            raise RuntimeError(
                f"Expected 'coords' attribute of object {repr(out)} to be a Quantity, got {type(qcoords).__name__}."
            )
        length_units = qcoords.units
        coords = np.asarray(get_q_mag(qcoords), dtype=np.float64)
    except Exception as ex:
        raise RuntimeError(f"Object {repr(out)} has no usable 'coords' attribute.") from ex

    if coords.ndim != 3 or coords.shape[1:] != (3, 3):
        raise RuntimeError(f"Expected 'coords' to have shape (N, 3, 3), got {coords.shape}.")

    if coords.shape[0] == 0:
        raise RuntimeError("Cannot render triangle mesh as there are no triangles in the output.")

    normals = np.asarray(get_q_mag(getattr_out("normals", np.zeros_like(coords))), dtype=np.float64)
    if normals.shape != coords.shape:
        raise RuntimeError(f"Expected 'normals' to have shape {coords.shape}, got {normals.shape}.")

    surface_index = np.asarray(get_q_mag(getattr_out("surface_index")), dtype=np.int32)
    object_index = np.asarray(get_q_mag(getattr_out("object_index")), dtype=np.int32)
    if surface_index.shape != coords.shape[:2]:
        raise RuntimeError(f"Expected 'surface_index' to have shape {coords.shape[:2]}, got {surface_index.shape}.")
    if object_index.shape != coords.shape[:2]:
        raise RuntimeError(f"Expected 'object_index' to have shape {coords.shape[:2]}, got {object_index.shape}.")

    num_triangles = coords.shape[0]
    points = coords.reshape(-1, 3)
    faces = np.hstack(
        (
            np.full((num_triangles, 1), 3, dtype=np.int64),
            np.arange(num_triangles * 3, dtype=np.int64).reshape(num_triangles, 3),
        )
    ).ravel()

    mesh = pv.PolyData(points, faces)

    normals_flat = normals.reshape(-1, 3)
    if np.all(np.isfinite(normals_flat)):
        mesh.point_data["Normals"] = normals_flat

    mesh.point_data["vertex_surface_index"] = surface_index.reshape(-1)
    mesh.point_data["vertex_object_index"] = object_index.reshape(-1)

    # Surface and object indices are expected to be constant per-triangle in typical usage.
    mesh.cell_data["surface_index"] = surface_index[:, 0]
    mesh.cell_data["object_index"] = object_index[:, 0]

    scalars_name = None
    if color_mode == "surface":
        scalars_name = "surface_index"
    elif color_mode == "object":
        scalars_name = "object_index"

    mesh_kwargs: dict[str, Any] = dict(
        show_edges=False,
        smooth_shading=True,
        show_scalar_bar=(scalars_name is not None),
        lighting=True,
    )
    mesh_kwargs.update(kwargs)

    if scalars_name is not None:
        mesh_kwargs.setdefault("scalars", scalars_name)
        mesh_kwargs.setdefault("preference", "cell")
        mesh_kwargs.setdefault("scalar_bar_args", {"title": scalars_name.replace("_", " ").title()})

    if surface_opacity is not None:
        if isinstance(surface_opacity, dict):
            opacity_map = {int(k): _to_alpha_fraction(v, f"surface_opacity[{k}]") for k, v in surface_opacity.items()}
            default_alpha = opacity_map.get(-1, 1.0)
            cell_surface = np.asarray(mesh.cell_data["surface_index"], dtype=np.int32)
            cell_alpha = np.array([opacity_map.get(int(s), default_alpha) for s in cell_surface], dtype=np.float64)

            if color_mode == "none":
                from matplotlib.colors import to_rgba

                base_color = mesh_kwargs.pop("color", "lightgray")
                rgb = np.array(to_rgba(base_color)[:3], dtype=np.float64)
                cell_rgb = np.tile(rgb, (cell_surface.size, 1))
            else:
                import matplotlib.pyplot as plt

                assert scalars_name is not None

                color_values = np.asarray(mesh.cell_data[scalars_name], dtype=np.float64)
                unique_values = np.unique(color_values)
                cmap_obj = plt.get_cmap(mesh_kwargs.get("cmap", None))

                if unique_values.size == 1:
                    color_positions = np.array([0.5], dtype=np.float64)
                else:
                    color_positions = np.linspace(0.0, 1.0, unique_values.size, dtype=np.float64)

                lut = {
                    float(v): np.asarray(cmap_obj(float(pos))[:3], dtype=np.float64)
                    for v, pos in zip(unique_values, color_positions)
                }
                cell_rgb = np.vstack([lut[float(v)] for v in color_values])

            cell_rgba = np.empty((cell_surface.size, 4), dtype=np.uint8)
            cell_rgba[:, :3] = np.clip(np.rint(cell_rgb * 255.0), 0, 255).astype(np.uint8)
            cell_rgba[:, 3] = np.clip(np.rint(cell_alpha * 255.0), 0, 255).astype(np.uint8)

            mesh.cell_data["surface_rgba"] = cell_rgba
            mesh_kwargs["scalars"] = "surface_rgba"
            mesh_kwargs["rgba"] = True
            mesh_kwargs["preference"] = "cell"
            mesh_kwargs["show_scalar_bar"] = False
            mesh_kwargs.pop("opacity", None)
        else:
            mesh_kwargs["opacity"] = _to_alpha_fraction(surface_opacity, "surface_opacity")

    plotter.add_mesh(mesh, **mesh_kwargs)  # type: ignore
    plotter.add_axes()  # pyright: ignore[reportCallIssue]
    plotter.show_grid(
        xtitle=f"X [{length_units:~P}]",
        ytitle=f"Y [{length_units:~P}]",
        ztitle=f"Z [{length_units:~P}]",
    )  # pyright: ignore[reportCallIssue]
    if hasattr(plotter, "view_zy"):
        plotter.view_zy()  # pyright: ignore[reportCallIssue]

    return plotter


def auto_plot_pv_ray_data(
    rays,
    plotter: "Plotter",
    color: str = "gold",
    color_by: Optional[Literal["none", "segment", "wavelength", "source"]] = "none",
    cmap: Optional[Union[str, "Colormap"]] = None,
    opacity: float = 0.85,
    line_width: float = 1.5,
    render_lines_as_tubes: bool = True,
    tube_radius: float | None = None,
    split_on_level_reset: bool = True,
    max_rays: int | None = None,
    mark_intercepts: bool | Literal["only"] = False,
    **kwargs,
) -> "Plotter":
    """Automatically overlay ray segment data onto a PyVista plotter.

    Parameters
    ----------
    rays
        Ray data provided as one of:

        - :class:`.StructuredRaySegmentArray`
        - :class:`.StructuredMultiRayCollection`
        - sequence of :class:`.StructuredRaySegmentArray` or :class:`.StructuredMultiRayCollection`

        In each case, segment data must provide ``x``, ``y``, and ``z`` entries.

    plotter : :class:`pyvista.Plotter`
        Plotter on which to overlay line segments.

    color : str
        Color of overlaid rays.

        Default: "gold"

    color_by : {"none", "segment", "wavelength", "source"} | None
        Coloring mode for overlaid rays.

        - ``"none"`` or ``None``: use a single color for all rays.
        - ``"segment"``: color each consecutive interaction segment along a ray. Ray spans
          are determined from start until ``RayStatus.Terminated``.
        - ``"wavelength"``: color rays by wavelength (requires ``StructuredZRDRayData`` input).
        - ``"source"``: color rays by the starting object number of each ray.

        Default: "none"

    cmap : str | :class:`matplotlib.colors.Colormap` | None
        Colormap used when ``color_by`` is not ``"none"``.

        Default: None, such that matplotlib defaults are used.

    opacity : float
        Opacity of overlaid rays.

        Default: 0.85

    line_width : float
        Width of rendered ray lines when not using explicit tube geometry.

        Default: 1.5

    render_lines_as_tubes : bool
        Whether to render lines as tubes via PyVista line rendering.

        Default: True

    tube_radius : float | None
        Optional explicit tube radius. If set, each ray polyline is converted to tube geometry.

        Default: None

    split_on_level_reset : bool
        Whether to split a single segment block into separate rays when ``level == 0`` appears
        after index 0.

        Default: True

    max_rays : int | None
        Optional cap on number of rays drawn.

        Default: None

    mark_intercepts : bool | "only" = False
        Whether to mark intercept points where rendered ray segments end.

        - ``False``: draw only ray lines.
        - ``True``: draw ray lines and intercept markers.
        - ``"only"``: draw only intercept markers.

        Default: False

    kwargs : Keyword Arguments
        Additional keyword arguments forwarded to :meth:`pyvista.Plotter.add_mesh`.
    """
    import pyvista as pv

    from ..enums.tracing import RayStatus

    color_mode = "none" if color_by is None else color_by

    if color_mode not in {"none", "segment", "wavelength", "source"}:
        raise ValueError(
            "Expected color_by to be one of 'none', 'segment', 'wavelength', or 'source', " f"got '{color_by}'."
        )

    intercept_mode = "off" if mark_intercepts is False else "on" if mark_intercepts is True else mark_intercepts
    if intercept_mode not in {"off", "on", "only_intercepts", "only"}:
        raise ValueError("Expected mark_intercepts to be one of False, True, or 'only', " f"got '{mark_intercepts}'.")

    draw_lines = intercept_mode not in {"only_intercepts", "only"}
    draw_intercepts = intercept_mode != "off"

    get_q_mag = lambda q: q.m if isinstance(q, Quantity) else q
    to_float_array = lambda q: np.asarray(get_q_mag(q), dtype=np.float64).reshape(-1)

    def _is_segment_block(obj) -> bool:
        names = getattr(getattr(obj, "dtype", None), "names", None)
        return bool(names) and {"x", "y", "z"}.issubset(names)

    def _iter_blocks(ray_obj):
        # StructuredMultiRayCollection-like container
        if (
            hasattr(ray_obj, "num_rays")
            and hasattr(ray_obj, "__getitem__")
            and hasattr(ray_obj, "data")
            and hasattr(ray_obj, "wavelengths")
        ):
            wavelengths = to_float_array(ray_obj.wavelengths)
            for i in range(int(ray_obj.num_rays)):
                block = ray_obj[i]
                source_object = None
                if hasattr(block, "hit_obj"):
                    hit_obj = np.asarray(block.hit_obj).reshape(-1)
                    if hit_obj.size:
                        source_object = float(hit_obj[0])

                yield block, float(wavelengths[i]), source_object
            return

        # StructuredRaySegmentArray-like block
        if _is_segment_block(ray_obj):
            source_object = None
            if hasattr(ray_obj, "hit_obj"):
                hit_obj = np.asarray(ray_obj.hit_obj).reshape(-1)
                if hit_obj.size:
                    source_object = float(hit_obj[0])

            yield ray_obj, None, source_object
            return

        if isinstance(ray_obj, dict):
            for field_num, block in ray_obj.items():
                for b, w, _ in _iter_blocks(block):
                    yield b, w, field_num
            return

        # Sequence of segment blocks
        if isinstance(ray_obj, Sequence) and not isinstance(ray_obj, (str, bytes)):
            for block in ray_obj:
                if (
                    hasattr(block, "num_rays")
                    and hasattr(block, "__getitem__")
                    and hasattr(block, "data")
                    and hasattr(block, "wavelengths")
                ):
                    yield from _iter_blocks(block)
                else:
                    if not _is_segment_block(block):
                        raise TypeError(
                            "Expected each item in rays to be StructuredRaySegmentArray-like with x/y/z fields."
                        )

                    source_object = None
                    if hasattr(block, "hit_obj"):
                        hit_obj = np.asarray(block.hit_obj).reshape(-1)
                        if hit_obj.size:
                            source_object = float(hit_obj[0])

                    wavelength = None
                    if hasattr(block, "wavelength"):
                        w = to_float_array(block.wavelength)
                        if w.size:
                            wavelength = float(w[0])

                    yield block, wavelength, source_object
            return

        raise TypeError(
            "Expected rays to be StructuredRaySegmentArray, StructuredMultiRayCollection, or a sequence of "
            "StructuredRaySegmentArray or StructuredMultiRayCollection objects."
        )

    def _iter_ray_paths(block):
        x = np.asarray(get_q_mag(block.x), dtype=np.float64).reshape(-1)
        y = np.asarray(get_q_mag(block.y), dtype=np.float64).reshape(-1)
        z = np.asarray(get_q_mag(block.z), dtype=np.float64).reshape(-1)

        if not (x.size == y.size == z.size):
            raise ValueError("Ray segment arrays have inconsistent lengths. " f"x={x.size}, y={y.size}, z={z.size}.")

        hit_obj = None
        if hasattr(block, "hit_obj"):
            hit_obj = np.asarray(block.hit_obj, dtype=np.float64).reshape(-1)
            if hit_obj.size != x.size:
                raise ValueError(
                    "Ray segment arrays have inconsistent hit_obj length. " f"xyz={x.size}, hit_obj={hit_obj.size}."
                )

        n = x.size
        if n == 0:
            return

        def _is_terminated_status(v: Any) -> bool:
            try:
                iv = int(v.value) if hasattr(v, "value") else int(v)
            except Exception:
                return False

            return (iv & int(RayStatus.Terminated)) != 0

        if hasattr(block, "status"):
            status = np.asarray(block.status).reshape(-1)
            if status.size == n:
                start = 0
                saw_terminated = False
                for i, s in enumerate(status):
                    if _is_terminated_status(s):
                        saw_terminated = True
                        if i - start >= 1:
                            points = np.column_stack((x[start : i + 1], y[start : i + 1], z[start : i + 1]))
                            intercepts = points[1:].copy()
                            intercept_sources = (
                                None if hit_obj is None else np.asarray(hit_obj[start + 1 : i + 1], dtype=np.float64)
                            )
                            yield {
                                "points": points,
                                "intercepts": intercepts,
                                "intercept_sources": intercept_sources,
                            }
                        start = i + 1

                if saw_terminated:
                    # If the final ray in the block is not terminated, still render its partial path.
                    if n - start >= 2:
                        points = np.column_stack((x[start:n], y[start:n], z[start:n]))
                        intercepts = points[1:].copy()
                        intercept_sources = (
                            None if hit_obj is None else np.asarray(hit_obj[start + 1 : n], dtype=np.float64)
                        )
                        yield {
                            "points": points,
                            "intercepts": intercepts,
                            "intercept_sources": intercept_sources,
                        }
                    return

        if split_on_level_reset and hasattr(block, "level"):
            levels = np.asarray(block.level).reshape(-1)
            starts = np.flatnonzero(levels == 0)
            if starts.size == 0:
                starts = np.array([0], dtype=np.int64)
            elif starts[0] != 0:
                starts = np.insert(starts, 0, 0)

            ends = np.r_[starts[1:], n]
            for s, e in zip(starts, ends):
                if e - s >= 2:
                    points = np.column_stack((x[s:e], y[s:e], z[s:e]))
                    intercepts = points[1:].copy()
                    intercept_sources = None if hit_obj is None else np.asarray(hit_obj[s + 1 : e], dtype=np.float64)
                    yield {
                        "points": points,
                        "intercepts": intercepts,
                        "intercept_sources": intercept_sources,
                    }
        else:
            if n >= 2:
                points = np.column_stack((x, y, z))
                intercepts = points[1:].copy()
                intercept_sources = None if hit_obj is None else np.asarray(hit_obj[1:n], dtype=np.float64)
                yield {
                    "points": points,
                    "intercepts": intercepts,
                    "intercept_sources": intercept_sources,
                }

    ray_paths = []
    for block, wavelength, source_object in _iter_blocks(rays):
        for path in _iter_ray_paths(block):
            ray_paths.append(
                {
                    **path,
                    "wavelength": wavelength,
                    "source_object": source_object,
                }
            )

    if max_rays is not None:
        ray_paths = ray_paths[: max(0, int(max_rays))]

    if not ray_paths:
        return plotter

    def _sample_cmap(values: np.ndarray) -> list[Any]:
        import matplotlib.pyplot as plt

        cmap_obj = plt.get_cmap(cmap)
        if values.size == 1:
            return [tuple(cmap_obj(0.5)[:3])]

        vmin = float(np.nanmin(values))
        vmax = float(np.nanmax(values))
        if not np.isfinite(vmin) or not np.isfinite(vmax):
            raise ValueError("Cannot determine ray colors because color values are not finite.")

        if np.isclose(vmin, vmax):
            norm = np.full(values.shape, 0.5, dtype=np.float64)
        else:
            norm = (values - vmin) / (vmax - vmin)
        return [tuple(cmap_obj(float(v))[:3]) for v in norm]

    segment_point_scalars: list[float] = []
    segment_point_coords: list[AnyArrayTy] = []

    if color_mode == "segment":
        # Build one line-mesh containing all consecutive 2-point segments. This
        # is significantly faster than one add_mesh call per segment.
        segment_points: list[AnyArrayTy] = []
        segment_lines: list[int] = []
        segment_scalars: list[float] = []

        point_idx = 0
        for p in ray_paths:
            pts = np.asarray(p["points"], dtype=np.float64)
            num_segments = pts.shape[0] - 1
            if num_segments <= 0:
                continue

            if num_segments == 1:
                seg_progress = np.array([0.5], dtype=np.float64)
            else:
                seg_progress = np.linspace(0.0, 1.0, num_segments, dtype=np.float64)

            for i in range(num_segments):
                segment_points.append(pts[i])
                segment_points.append(pts[i + 1])
                segment_lines.extend((2, point_idx, point_idx + 1))
                segment_scalars.append(float(seg_progress[i]))
                point_idx += 2

            if draw_intercepts:
                for intercept_idx, intercept in enumerate(np.asarray(p["intercepts"], dtype=np.float64)):
                    segment_point_coords.append(intercept)
                    segment_point_scalars.append(float(seg_progress[intercept_idx]))

        if draw_lines and not segment_scalars:
            return plotter

        if draw_lines:
            line_mesh = pv.PolyData(
                np.asarray(segment_points, dtype=np.float64),
                lines=np.asarray(segment_lines, dtype=np.int64),
            )
            line_mesh.cell_data["segment_color"] = np.asarray(segment_scalars, dtype=np.float64)

            mesh = line_mesh
            mesh_kwargs: dict[str, Any] = dict(
                opacity=opacity,
                line_width=line_width,
                render_lines_as_tubes=render_lines_as_tubes,
                scalars="segment_color",
                cmap=cmap,
                preference="cell",
                show_scalar_bar=False,
            )

            if tube_radius is not None:
                if tube_radius <= 0:
                    raise ValueError(f"Expected tube_radius to be positive, got {tube_radius}.")
                mesh = line_mesh.tube(radius=float(tube_radius))

            mesh_kwargs.update(kwargs)
            mesh_kwargs.pop("point_size", None)
            mesh_kwargs.pop("render_points_as_spheres", None)
            mesh_kwargs.pop("color", None)
            plotter.add_mesh(mesh, **mesh_kwargs)  # type: ignore

        if draw_intercepts and segment_point_scalars:
            point_mesh = pv.PolyData(np.asarray(segment_point_coords, dtype=np.float64))
            point_mesh.point_data["segment_color"] = np.asarray(segment_point_scalars, dtype=np.float64)
            point_kwargs: dict[str, Any] = dict(
                opacity=opacity,
                scalars="segment_color",
                cmap=cmap,
                show_scalar_bar=False,
                render_points_as_spheres=True,
                point_size=max(4.0, line_width * 4.0),
            )
            point_kwargs.update(kwargs)
            point_kwargs.pop("line_width", None)
            point_kwargs.pop("render_lines_as_tubes", None)
            point_kwargs.pop("color", None)
            plotter.add_mesh(point_mesh, **point_kwargs)  # type: ignore
        return plotter

    draw_items = ray_paths

    if color_mode == "none":
        colors = [color] * len(draw_items)
    elif color_mode == "wavelength":
        values = np.array([p["wavelength"] for p in ray_paths], dtype=np.float64)
        if np.any(np.isnan(values)):
            raise ValueError(
                "Ray color mode 'wavelength' requires wavelength metadata. "
                "Pass StructuredMultiRayCollection (or blocks with wavelength metadata)."
            )
        colors = _sample_cmap(values)
    else:  # color_mode == "source"
        values = np.array([p["source_object"] for p in ray_paths], dtype=np.float64)
        if np.any(np.isnan(values)):
            raise ValueError("Ray color mode 'source' requires hit_obj data to infer each ray's starting object.")
        colors = _sample_cmap(values)

    if color_mode in {"wavelength", "source"}:
        draw_items = ray_paths

    if draw_intercepts:
        intercept_points = np.asarray(
            [point for p in draw_items for point in np.asarray(p["intercepts"], dtype=np.float64)],
            dtype=np.float64,
        )
        intercept_mesh = pv.PolyData(intercept_points)
        if color_mode == "none":
            intercept_kwargs: dict[str, Any] = dict(
                opacity=opacity,
                color=color,
                render_points_as_spheres=True,
                point_size=max(4.0, line_width * 4.0),
                show_scalar_bar=False,
            )
        else:
            point_colors = [
                rgb for p, rgb in zip(draw_items, colors) for _ in range(np.asarray(p["intercepts"]).shape[0])
            ]
            rgba = np.asarray(
                [
                    [int(round(float(ch) * 255.0)) for ch in tuple(rgb)] + [int(round(opacity * 255.0))]
                    for rgb in point_colors
                ],
                dtype=np.uint8,
            )
            intercept_mesh.point_data["ray_rgba"] = rgba
            intercept_kwargs = dict(
                opacity=opacity,
                scalars="ray_rgba",
                rgba=True,
                render_points_as_spheres=True,
                point_size=max(4.0, line_width * 4.0),
                show_scalar_bar=False,
            )

        intercept_kwargs.update(kwargs)
        intercept_kwargs.pop("line_width", None)
        intercept_kwargs.pop("render_lines_as_tubes", None)
        if color_mode != "none":
            intercept_kwargs.pop("color", None)
        plotter.add_mesh(intercept_mesh, **intercept_kwargs)  # type: ignore

    if not draw_lines:
        return plotter

    for points, poly_color in zip((p["points"] for p in draw_items), colors):
        if tube_radius is not None:
            if tube_radius <= 0:
                raise ValueError(f"Expected tube_radius to be positive, got {tube_radius}.")

            polyline = pv.lines_from_points(points, close=False)
            tube = polyline.tube(radius=float(tube_radius))
            mesh_kwargs: dict[str, Any] = dict(opacity=opacity)
        else:
            polyline = pv.lines_from_points(points, close=False)
            tube = polyline
            mesh_kwargs: dict[str, Any] = dict(
                opacity=opacity,
                line_width=line_width,
                render_lines_as_tubes=render_lines_as_tubes,
            )

        mesh_kwargs.update(kwargs)
        mesh_kwargs.pop("point_size", None)
        mesh_kwargs.pop("render_points_as_spheres", None)
        mesh_kwargs["color"] = poly_color
        plotter.add_mesh(tube, **mesh_kwargs)  # type: ignore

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


@requires_package("matplotlib", opt_group="graphics")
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


def _init_graphics_for_rich_tabulation() -> bool:
    try:
        import matplotlib  # noqa: F401
    except ImportError:
        logger.warning(
            "Application of colormaps to columns in rich tabulation output requires matplotlib, which is "
            "not currently installed. Skipping colormap application to the tabular output."
            "\n\nTo install the graphical dependency packages for PyZemax, run:"
            "\n    pip install ansys-zemax-opticstudio[graphics]"
        )
        return False

    try:
        # Need to import colorcet to register the cet_* colormaps with matplotlib,
        # which are used as default colormaps for numeric parameters.
        # This is an optional dependency, so if it's not installed we can just skip
        # it and the default colormaps will not be available.
        import colorcet  # noqa: F401 -- registers cet_* colormaps with matplotlib
    except ImportError:
        pass

    return True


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
