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

"""Plotting utility functions."""

from collections.abc import Callable
from contextlib import contextmanager
from functools import wraps
import importlib.resources as pkg_resources
from io import BytesIO
import logging
import math
import numbers
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, Optional, Sequence, Union
import warnings

import numpy as np

from .. import Quantity
from ..env import get_current_theme, get_windows_theme, is_jupyter
from ..utilities._type_aliases import AnyArrayTy
from .reqs import requires_package

if TYPE_CHECKING:
    from PIL.Image import Image as PILImage
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure
    from matplotlib.image import FigureImage
    from matplotlib.text import Text
    from mpl_toolkits.mplot3d import Axes3D
    from pyvista import Plotter
    from pyvista.jupyter import JupyterBackendOptions

logger = logging.getLogger(__name__)

_GIF_DEFAULT_FRAME_TIME = 0.1
_GIF_MAX_FRAME_PIXELS = 1280  # longest side of a frame, unless this would render it at less than the minimum dpi
_GIF_MIN_DPI = 48


def add_logo_to_figure(fig: "Figure", **kwargs: Any) -> Optional["FigureImage"]:
    """Embed the PyZemax logo in the lower-left (default) corner of the matplotlib figure ``fig``.

    Parameters
    ----------
    fig : :class:`matplotlib.figure.Figure`
        A handle to a figure object.

    kwargs : Keyword Arguments
        Optional arguments to forward to :meth:`matplotlib.Figure.figimage`.

    Returns
    -------
    figimage : :class:`matplotlib.image.FigureImage`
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


def add_header_to_figure(fig: "Figure", header: str) -> "Text":
    """Set ``header`` as the super-title of the matplotlib figure ``fig``, using the current theme color.

    Parameters
    ----------
    fig : :class:`matplotlib.figure.Figure`
        A handle to a figure object.

    header : str
        The header text.

    Returns
    -------
    text : :class:`matplotlib.text.Text`
        The super-title text object.
    """
    color = "#FFB71B" if get_current_theme() == "dark" else "#573885"
    return fig.suptitle(header, color=color)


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
                add_header_to_figure(fig, header_)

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
    """Automatically plot 2D data from the ``z`` attribute of the object ``out``."""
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
    """Automatically plot 2D data from the ``z`` attribute of the object ``out`` onto a PyVista plotter."""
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
    fig : :class:`matplotlib.figure.Figure`
        A pre-existing figure. The current Axes of this figure is used.

        Default: None, such that a new figure is created with one Axes is created.

    kwargs : Keyword Arguments
        Arguments to pass to :func:`matplotlib.pyplot.subplots` if ``fig`` is None.

    Returns
    -------
    fig : :class:`matplotlib.figure.Figure`
        The figure object.

    ax : :class:`matplotlib.axes.Axes`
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
    fig : :class:`matplotlib.figure.Figure`
        A pre-existing figure. The current Axes3D of this figure is used
        (or replaced with a new Axes3D if not in 3D projection).

        Default: None, such that a new figure is created with one Axes is created.

    Returns
    -------
    fig : :class:`matplotlib.figure.Figure`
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


def _check_gif_frame_time(frame_time: float) -> float:
    """Validate the time, in seconds, that each frame of an animated GIF is shown for."""
    if isinstance(frame_time, bool) or not isinstance(frame_time, numbers.Real):
        raise TypeError("gif_frame_time must be a number of seconds")
    if not math.isfinite(frame_time) or frame_time <= 0:
        raise ValueError(f"gif_frame_time must be a positive, finite, number of seconds, but got {frame_time}")
    return float(frame_time)


class _GifRecorder:
    """Collects frames of a matplotlib figure, to be saved as a looping animated GIF."""

    def __init__(self, filepath: Path, frame_time: float = _GIF_DEFAULT_FRAME_TIME):
        self.filepath = filepath
        self._frame_time = _check_gif_frame_time(frame_time)
        self._frames: list["PILImage"] = []

    @property
    def num_frames(self) -> int:
        """The number of frames recorded so far."""
        return len(self._frames)

    def grab_frame(self, fig: "Figure"):
        """Record the current state of ``fig`` as the next frame."""
        from PIL import Image

        # Large frames add up to a lot of memory, and to very large files, over a long animation
        dpi = min(fig.dpi, max(_GIF_MIN_DPI, _GIF_MAX_FRAME_PIXELS / max(fig.get_size_inches())))

        buf = BytesIO()
        fig.savefig(buf, format="png", dpi=dpi)  # renders independently of the backend, even if the window is closed
        buf.seek(0)
        with Image.open(buf) as img:
            frame = img.convert("RGB")

        if self._frames and frame.size != self._frames[0].size:  # e.g. the user resized the window mid-scan
            frame = frame.resize(self._frames[0].size)

        # A palette image needs a quarter of the memory of an RGBA one, which adds up over many frames
        self._frames.append(frame.quantize(colors=256))

    def save(self):
        """Write the recorded frames to :attr:`.filepath`, then discard them."""
        if not self._frames:
            logger.warning("No frames were recorded, so the animation GIF '%s' will not be saved.", self.filepath)
            return

        if self.filepath.is_file():
            logger.warning("The file '%s' already exists, and will be overwritten.", self.filepath)

        first, *others = self._frames
        first.save(
            self.filepath,
            save_all=True,
            append_images=others,
            duration=self.frame_duration_ms,
            loop=0,
        )
        self._frames.clear()
        logger.info("Saved animation GIF to: '%s'", self.filepath)

    @property
    def frame_duration_ms(self) -> int:
        """The time each frame is shown for, in milliseconds, at the 10 ms resolution that GIF files support."""
        return max(1, round(self._frame_time * 100)) * 10


class LiveFigure:
    """A matplotlib figure which is redrawn in place, frame by frame, from within a running loop.

    Each call to :meth:`.LiveFigure.draw_frame` removes the axes of the previous frame, calls a user
    supplied function to draw the new frame, updates a label shown in the top-left corner of the
    figure, and then refreshes the display. Figure-level decorations, such as the header and logo,
    persist between frames.

    The display method adapts to the environment: in a Jupyter notebook with an inline backend the
    figure is displayed once then updated in place, otherwise the figure window is shown and its GUI
    event loop is serviced between frames. If the figure window is closed by the user, then the
    figure is no longer updated (:attr:`.LiveFigure.is_active` becomes False) but no error is raised.
    Any frames recorded up until that point are still saved to the GIF.

    Parameters
    ----------
    fig : :class:`matplotlib.figure.Figure` | None
        A pre-existing figure to draw the frames onto.

        Default: None, such that a new figure is created.

    pause : float
        Time, in seconds, to allow the GUI event loop to run after each frame is drawn.

        Default: 0.001

    gif : pathlib.Path | None
        File to save an animated GIF of all the frames to, when :meth:`.LiveFigure.finish` is called.

        Default: None, such that the frames are not recorded.

    gif_frame_time : float
        Time, in seconds, that each frame is shown for in the animated GIF. This is rounded to the nearest
        0.01 s, which is the resolution of the GIF format. Ignored if ``gif`` is not given.

        Default: 0.1
    """

    def __init__(
        self,
        fig: Optional["Figure"] = None,
        pause: float = 0.001,
        gif: Path | None = None,
        gif_frame_time: float = _GIF_DEFAULT_FRAME_TIME,
    ):
        """Initialize the live figure and display it."""
        import matplotlib as mpl
        from matplotlib.figure import Figure
        import matplotlib.pyplot as plt

        # Created first, as it validates its arguments, so that no figure is left open if these are invalid
        self._recorder = _GifRecorder(Path(gif), gif_frame_time) if gif else None

        if fig is None:
            width, height = mpl.rcParams["figure.figsize"]
            fig = plt.figure(figsize=(1.3 * width, height), layout="constrained")
            self._owns_fig = True
        elif not isinstance(fig, Figure):
            raise TypeError("Expected fig to be a matplotlib Figure object")
        else:
            self._owns_fig = False

        self._fig = fig
        self._pause = max(float(pause), 0.0)
        self._label: Optional["Text"] = None
        self._header: Optional["Text"] = None
        self._num_frames = 0
        self._display_handle = None
        self._active = True
        self._inline = is_jupyter() and "inline" in mpl.get_backend().lower()

        # Adding the logo up-front (rather than in each frame) means the logo-adding step of
        # automated plotting methods sees it as already present, so it persists between frames.
        add_logo_to_figure(fig)

        if not self._inline and getattr(fig.canvas, "manager", None) is not None:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)  # non-interactive backends can't show figures
                fig.show()

    @property
    def fig(self) -> "Figure":
        """The figure being updated."""
        return self._fig

    @property
    def is_active(self) -> bool:
        """Whether the figure is still being updated, i.e. it has not been closed."""
        return self._active and self._is_window_open()

    def close(self):
        """Stop updating the figure and close it."""
        import matplotlib.pyplot as plt

        self._active = False
        plt.close(self._fig)

    def draw_frame(
        self,
        draw: Callable[["Figure"], Any],
        label: str | None = None,
        header: str | None = None,
    ):
        """Replace the contents of the figure with a new frame.

        Parameters
        ----------
        draw : Callable[[:class:`matplotlib.figure.Figure`], Any]
            A function which draws the frame onto the figure it is given. This figure has
            no axes when ``draw`` is called.

        label : str | None
            Text to show in the top-left corner of the figure.

            Default: None, such that any existing label is left unchanged.

        header : str | None
            Text to show as the super-title of the figure.

            Default: None, such that any existing header is left unchanged.
        """
        if not self.is_active:
            return

        fig = self._fig
        self._clear_frame()
        with self._figure_size_locked():
            draw(fig)
        self._num_frames += 1

        if header is not None:
            self._header = add_header_to_figure(fig, header)

        if label is not None:
            if self._label is None:
                self._label = fig.text(
                    0.01,
                    0.99,
                    label,
                    ha="left",
                    va="top",
                    fontweight="bold",
                    bbox={"boxstyle": "round", "facecolor": fig.get_facecolor(), "edgecolor": "0.5", "alpha": 0.9},
                )
            else:
                self._label.set_text(label)

        self._keep_header_clear_of_label()
        if self._recorder is not None:
            self._recorder.grab_frame(fig)
        self._refresh()

    def finish(self, block: bool = False):
        """Finish the live updating of the figure.

        If the frames were recorded, then they are saved as an animated GIF. This is done before any
        waiting for the window to be closed, so that the file is available as soon as the animation ends.

        In a Jupyter notebook with an inline backend, the final frame remains displayed and the figure
        is closed so that it is not shown a second time when the cell completes. A figure created by
        this object, on which no frame was ever drawn, is also closed.

        Parameters
        ----------
        block : bool
            Whether to wait, outside of a Jupyter notebook, for the figure window to be closed by
            the user. This is ignored if the figure is no longer being updated.

            Default: False
        """
        import matplotlib.pyplot as plt

        try:
            if self._recorder is not None:
                self._recorder.save()
        except BaseException:
            block = False  # don't wait for the user to close the window if the GIF could not be saved
            raise
        finally:
            if self._inline or (self._owns_fig and self._num_frames == 0):
                self.close()
            elif block and self.is_active and not is_jupyter():
                plt.show(block=True)

    def _clear_frame(self):
        """Remove everything the previous frame drew, except for the persistent header, label and logo."""
        fig = self._fig
        persistent = (self._header, self._label)
        for artist in (*fig.axes, *fig.legends, *fig.texts, *fig.lines, *fig.patches, *fig.artists):
            if all(artist is not other for other in persistent):
                artist.remove()

    @contextmanager
    def _figure_size_locked(self):
        """Prevent the size of the figure being changed after the first frame.

        Plotting methods may scale the current figure size according to how many subplots they draw. Doing
        that on every frame would make the figure grow, and would override any resizing done by the user.
        """
        if self._num_frames == 0:
            yield
            return

        fig = self._fig
        fig.set_size_inches = lambda *args, **kwargs: None  # pyright: ignore[reportAttributeAccessIssue]
        try:
            yield
        finally:
            del fig.set_size_inches

    def _keep_header_clear_of_label(self):
        """Shift the header to the right, if necessary, so that it does not overlap the label."""
        header, label = self._header, self._label
        if header is None or label is None:
            return

        header.set_x(0.5)
        fig_width = self._fig.bbox.width
        label_right = label.get_window_extent().x1 / fig_width + 0.015
        header_box = header.get_window_extent()
        if header_box.x0 / fig_width < label_right:
            half_width = header_box.width / fig_width / 2
            header.set_x(min(max(label_right + half_width, 0.5), 1 - half_width))

    def _is_window_open(self) -> bool:
        import matplotlib.pyplot as plt

        if self._inline:
            return True
        number = getattr(self._fig, "number", None)  # only exists for figures managed by pyplot
        return number is None or plt.fignum_exists(number)

    def _refresh(self):
        canvas = self._fig.canvas
        try:
            if self._inline:
                from IPython.display import display

                if self._display_handle is None:
                    self._display_handle = display(self._fig, display_id=True)
                else:
                    self._display_handle.update(self._fig)
                return

            canvas.draw_idle()
            canvas.flush_events()
            if self._pause:
                canvas.start_event_loop(self._pause)
        except Exception as ex:
            logger.warning("Could not update the live figure, so it will no longer be updated: %s", ex)
            self._active = False


def has_dark_background(color: tuple[float, float, float] | str | None = None, lum_thresh: float = 0.5) -> bool:
    """Check whether the background ``color`` is dark.

    Parameters
    ----------
    color : tuple[float] | str
        A color value.

        Default: None, such that ``matplotlib.rcParams["figure.facecolor"]`` is used.

    lum_thresh : float
        The threshold for luminance. If the luminance of ``color`` is below ``lum_thresh``
        then the color is considered dark.

        Default: 0.5

    Returns
    -------
    flag : bool
        True if the luminance of ``color`` is less than ``lum_thresh``, False otherwise.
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
    style : str | dict[str] | pathlib.Path
        The style specification to use. This is simply forwarded to the
        function :func:`matplotlib.style.use`, except in the cases where
        ``style`` matches a `.mplstyle` file name in the assets of this
        package. In that case, the matching style sheet file is used.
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


def register_cet_colormaps():
    """Register the colorcet colormaps necessary for visualizations."""
    try:
        # Need to import colorcet to register the cet_* colormaps with matplotlib,
        # which are used as default colormaps for numeric parameters.
        # This is an optional dependency, so if it's not installed we can just skip
        # it and the default colormaps will not be available.
        import colorcet  # noqa: F401 -- registers cet_* colormaps with matplotlib
    except ImportError:
        return False
    return True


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

    register_cet_colormaps()

    return True


def default_header_text(opsys=None) -> str:
    """Construct a string of default super-title / header text for the given ``opsys``."""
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
