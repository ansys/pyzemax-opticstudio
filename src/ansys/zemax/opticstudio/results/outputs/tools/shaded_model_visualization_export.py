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

"""Result classes for shaded model visualization export tool executions."""

from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING, Literal, Mapping, Optional, Sequence, Union

from ....enums.tools import ToolType
from ....utilities._type_aliases import DoubleArrayQuantityTy, DoubleArrayTy, Int32ArrayTy
from ....utilities.plotting import auto_plot_pv_ray_data, auto_plot_pv_triangle_data, auto_process_plotter
from ..base import BaseExecMetadata
from .generic import ToolOutput

if TYPE_CHECKING:
    from matplotlib.colors import Colormap
    from pyvista import Plotter
    from pyvista.jupyter import JupyterBackendOptions

    from .tracing import (
        StructuredMultiRayCollection,
        StructuredRaySegmentArray,
    )

logger = logging.getLogger(__name__)


def _format_surface_or_object_filter(value: int) -> str:
    if value == -1:
        return "All"
    return str(value)


@dataclass(frozen=True, eq=False)
class ShadedModelVisualizationExportExecMetadata(BaseExecMetadata):
    """Execution metadata for shaded model visualization export tool executions."""

    start_surface: int
    """The starting surface for the shaded model visualization export."""
    end_surface: int
    """The ending surface for the shaded model visualization export."""
    object_number: int
    """The object number for the shaded model visualization export."""
    number_of_triangles: int
    """The number of triangles in the shaded model visualization export."""
    number_of_surfaces: int
    """The number of surfaces in the shaded model visualization export."""
    total_number_of_objects: int
    """The total number of objects in the shaded model visualization export."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "start_surface": "Start Surface",
        "end_surface": "End Surface",
        "object_number": "Object",
        "number_of_triangles": "Number of Triangles",
        "number_of_surfaces": "Number of Surfaces",
        "total_number_of_objects": "Total Number of Objects",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "start_surface": _format_surface_or_object_filter,
        "end_surface": _format_surface_or_object_filter,
        "object_number": _format_surface_or_object_filter,
    }


class ShadedModelVisualizationExportOutput(ToolOutput[ShadedModelVisualizationExportExecMetadata]):
    """Output for shaded model visualization export tool executions."""

    def __init__(
        self,
        metadata: ShadedModelVisualizationExportExecMetadata,
        coords: DoubleArrayQuantityTy,
        normals: DoubleArrayTy,
        surface_index: Int32ArrayTy,
        object_index: Int32ArrayTy,
        *args,
        **kwargs,
    ):
        """Initialize the output from triangle coordinate and normal arrays."""
        super().__init__(ToolType.ShadedModelVisualizationExport, metadata, *args, **kwargs)

        self._validate_arrays(coords.m, normals, surface_index, object_index, metadata)

        self.__coords: DoubleArrayQuantityTy = coords
        self.__normals: DoubleArrayTy = normals
        self.__surface_index: Int32ArrayTy = surface_index
        self.__object_index: Int32ArrayTy = object_index

    @staticmethod
    def _validate_arrays(
        coords: DoubleArrayTy,
        normals: DoubleArrayTy,
        surface_index: Int32ArrayTy,
        object_index: Int32ArrayTy,
        metadata: ShadedModelVisualizationExportExecMetadata,
    ):
        if coords.ndim != 3 or coords.shape[1:] != (3, 3):
            raise ValueError(f"Expected coords array shape (N, 3, 3), got {coords.shape}.")

        if normals.ndim != 3 or normals.shape[1:] != (3, 3):
            raise ValueError(f"Expected normals array shape (N, 3, 3), got {normals.shape}.")

        if surface_index.ndim != 2 or surface_index.shape[1:] != (3,):
            raise ValueError(f"Expected surface_index array shape (N, 3), got {surface_index.shape}.")

        if object_index.ndim != 2 or object_index.shape[1:] != (3,):
            raise ValueError(f"Expected object_index array shape (N, 3), got {object_index.shape}.")

        n_triangles = coords.shape[0]
        if normals.shape[0] != n_triangles:
            raise ValueError(
                "Mismatch between number of triangles in coords and normals arrays: "
                f"{n_triangles} != {normals.shape[0]}."
            )

        if surface_index.shape[0] != n_triangles:
            raise ValueError(
                "Mismatch between number of triangles in coords and surface_index arrays: "
                f"{n_triangles} != {surface_index.shape[0]}."
            )

        if object_index.shape[0] != n_triangles:
            raise ValueError(
                "Mismatch between number of triangles in coords and object_index arrays: "
                f"{n_triangles} != {object_index.shape[0]}."
            )

        if metadata.number_of_triangles != n_triangles:
            raise ValueError(
                "Mismatch between metadata number_of_triangles and array data: "
                f"{metadata.number_of_triangles} != {n_triangles}."
            )

    @property
    def description(self) -> str:
        """Description of the output."""
        return "Shaded Model Visualization Export"

    @property
    def num_triangles(self) -> int:
        """Number of triangles in this output."""
        return self.__coords.m.shape[0]

    @property
    def coords(self) -> DoubleArrayQuantityTy:
        """Triangle coordinates as a ``(N, 3, 3)`` array ordered by ``[triangle, vertex, xyz]``."""
        return self.__coords.copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def normals(self) -> DoubleArrayTy:
        """Vertex normals as a ``(N, 3, 3)`` array ordered by ``[triangle, vertex, xyz]``."""
        return self.__normals.copy()

    @property
    def surface_index(self) -> Int32ArrayTy:
        """Surface index at each triangle vertex as a ``(N, 3)`` array."""
        return self.__surface_index.copy()

    @property
    def object_index(self) -> Int32ArrayTy:
        """Object index at each triangle vertex as a ``(N, 3)`` array."""
        return self.__object_index.copy()

    @property
    def triangle_surface_index(self) -> Int32ArrayTy:
        """Surface index per triangle as a ``(N,)`` array."""
        return self.__surface_index[:, 0].copy()

    @property
    def triangle_object_index(self) -> Int32ArrayTy:
        """Object index per triangle as a ``(N,)`` array."""
        return self.__object_index[:, 0].copy()

    @property
    def vertex_coords(self) -> DoubleArrayQuantityTy:
        """Flattened vertex coordinates as a ``(3N, 3)`` array."""
        return self.__coords.reshape(-1, 3).copy()  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def vertex_normals(self) -> DoubleArrayTy:
        """Flattened vertex normals as a ``(3N, 3)`` array."""
        return self.__normals.reshape(-1, 3).copy()

    @auto_process_plotter()
    def pvplot(
        self,
        plotter: Optional["Plotter"] = None,
        title: str | bool = True,
        color: Optional[str] = "grey",
        color_by: Optional[Literal["surface", "object"]] = None,
        cmap: Optional[Union[str, "Colormap"]] = None,
        surface_opacity: float | dict[int, float] | None = None,
        rays: Optional[
            Union[
                "StructuredMultiRayCollection",
                "StructuredRaySegmentArray",
                Mapping[int, Union["StructuredMultiRayCollection", "StructuredRaySegmentArray"]],
                Sequence[Union["StructuredRaySegmentArray", "StructuredMultiRayCollection"]],
            ]
        ] = None,
        ray_color: str = "gold",
        ray_color_by: Optional[Literal["segment", "wavelength", "source"]] = None,
        ray_cmap: Optional[Union[str, "Colormap"]] = None,
        ray_opacity: float = 0.85,
        ray_line_width: float = 1.5,
        ray_render_lines_as_tubes: bool = True,
        ray_tube_radius: float | None = None,
        ray_split_on_level_reset: bool = True,
        ray_max: int | None = None,
        mark_ray_intercepts: bool | Literal["only"] = False,
        show_edges: bool = False,
        smooth_shading: bool = True,
        show_scalar_bar: bool = True,
        lighting: bool = True,
        off_screen: bool | None = None,
        show: bool = True,
        jupyter_backend: Optional["JupyterBackendOptions"] = None,
        **kwargs,
    ) -> "Plotter":
        """Plot the shaded model visualization export output using PyVista.

        Parameters
        ----------
        plotter : :class:`pyvista.Plotter`, optional
            The plotter instance to use for visualization. If None, a new plotter is created.

            Default: None

        title : str | bool
            The title of the plot. If True, uses the system title or file name.

            Default: True

        color : str | None
            The color to use for the surface meshes. Ignored if ``color_by`` is specified.

            Default: "gray"

        color_by : {"object"} | None
            The attribute to color surface meshes by.

            Default: None, which colors all meshes the same color specified by ``color``.

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            The colormap to use for surface mesh coloring. Ignored if ``color_by`` is None. The default
            colormap is defined by the underlying plotting library.

            Default: None

        surface_opacity : float | dict[int, float] | None
            The opacity of the surfaces.

            - If a float, this opacity is applied to all objects.
            - If a dict, keys are object numbers and values are per-object opacity fractions.
                The key ``-1`` acts as a default for objects not explicitly listed.

            Default: 0.85

        rays : ray-like data or ray trace options
            The rays to visualize. This can be either:

            - A single :class:`StructuredMultiRayCollection` or :class:`StructuredRaySegmentArray`.
            - A sequence of :class:`StructuredMultiRayCollection` or :class:`StructuredRaySegmentArray` objects, for
              visualizing multiple ray sets in the same plot.
            - A :class:`NscDrawRayTraceOptions` object, which specifies options for performing an automatic ray trace
              to obtain rays for visualization.
            - A boolean, where True means to perform an automatic ray trace with default options (equivalent to
              using a :class:`NscDrawRayTraceOptions` object with default values) and False means to not visualize
              any rays.

            Default: True, which means to perform an automatic ray trace with default options.

        ray_color : str
            The color of the rays. Ignored if ``ray_color_by`` is specified.

            Default: "gold", though this is ignored if ``ray_color_by`` is not changed from the default "segment".

        ray_color_by : {"segment", "wavelength", "source"} | None
            The attribute to color rays by.

            Default: "segment", which colors rays by their individual segments, resulting in rays which change color
            at each surface interaction.

        ray_cmap : str | :class:`matplotlib.colors.Colormap` | None
            The colormap to use for rays. Ignored if ``ray_color_by`` is None. The default colormap is defined
            by the underlying plotting library.

            Default: None

        ray_opacity : float
            The opacity of the rays.

            Default: 1.0

        ray_line_width : float
            The line width of the rays.

            Default: 1.0

        ray_render_lines_as_tubes : bool
            Whether to render rays as tubes.

            Default: False

        ray_tube_radius : float | None
            The radius of the ray tubes.

            Default: None

        ray_split_on_level_reset : bool
            Whether to split rays on level reset.

            Default: False

        ray_max : int | None
            The maximum number of rays to visualize.

            Default: None

        mark_ray_intercepts : bool | "only" = False
            Whether to mark ray intercept points on the shaded model mesh. If there are no
            rays then this option is ignored.

            - ``False``: draw only the ray line segments.
            - ``True``: draw both ray line segments and intercept points.
            - ``"only"``: draw only intercept points.

            Default: False

        show_edges : bool
            Whether to show edges.

            Default: False

        smooth_shading : bool
            Whether to use smooth shading.

            Default: True

        show_scalar_bar : bool
            Whether to show the scalar bar.

            Default: True

        lighting : bool
            Whether to use lighting.

            Default: True

        off_screen : bool | None
            Whether to render off-screen. If ``None``, uses PyVista's global off-screen
            setting (for example, set via the ``PYVISTA_OFF_SCREEN`` environment variable).

            Default: None

        show : bool
            Whether to show the plot.

            Default: True

        **kwargs
            Additional keyword arguments.

        Returns
        -------
        pl : :class:`pyvista.Plotter`
            The plotter instance used for visualization.
        """
        import pyvista as pv

        if plotter is None:
            plotter = pv.Plotter(off_screen=off_screen)

        if color_by is None and color is not None:
            kwargs.setdefault("color", color)

        plotter = auto_plot_pv_triangle_data(
            self,
            plotter,
            color_by=color_by,
            cmap=cmap,
            show_edges=show_edges,
            smooth_shading=smooth_shading,
            show_scalar_bar=show_scalar_bar,
            lighting=lighting,
            surface_opacity=surface_opacity,
            **kwargs,
        )

        if rays is not None:
            kwargs.pop("color", None)  # Ensure ray_color is used instead of color for ray plotting
            auto_plot_pv_ray_data(
                rays,
                plotter,
                color=ray_color,
                color_by=ray_color_by,
                cmap=ray_cmap,
                opacity=ray_opacity,
                line_width=ray_line_width,
                render_lines_as_tubes=ray_render_lines_as_tubes,
                tube_radius=ray_tube_radius,
                split_on_level_reset=ray_split_on_level_reset,
                max_rays=ray_max,
                mark_intercepts=mark_ray_intercepts,
                **kwargs,
            )

        if title == True:
            title = self.title
        if title:
            plotter.add_title(title, font_size=10)

        return plotter
