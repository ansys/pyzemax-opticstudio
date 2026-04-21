"""Result classes for shaded model visualization export tool executions."""

from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING, Literal, Optional, Sequence, Union

import numpy as np

from ....enums.tools import ToolType
from ....utilities._type_aliases import DoubleArrayTy, Int32ArrayTy
from ....utilities.plotting import auto_plot_pv_ray_data, auto_plot_pv_triangle_data, auto_process_plotter
from ..base import BaseExecMetadata
from .generic import ToolOutput

if TYPE_CHECKING:
    from matplotlib.colors import Colormap
    from pyvista import Plotter

    from .zrd import (
        StructuredZRDRayData,
        StructuredZRDSegmentData,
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
    end_surface: int
    object_number: int
    number_of_triangles: int
    number_of_surfaces: int
    total_number_of_objects: int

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
        coords: DoubleArrayTy,
        normals: DoubleArrayTy,
        surface_index: Int32ArrayTy,
        object_index: Int32ArrayTy,
        *args,
        **kwargs,
    ):
        """Construct the output from triangle coordinate and normal arrays."""
        super().__init__(ToolType.ShadedModelVisualizationExport, metadata, *args, **kwargs)

        coords = np.asarray(coords, dtype=np.float64)
        normals = np.asarray(normals, dtype=np.float64)
        surface_index = np.asarray(surface_index, dtype=np.int32)
        object_index = np.asarray(object_index, dtype=np.int32)

        self._validate_arrays(coords, normals, surface_index, object_index, metadata)

        self.__coords: DoubleArrayTy = coords.copy()
        self.__normals: DoubleArrayTy = normals.copy()
        self.__surface_index: Int32ArrayTy = surface_index.copy()
        self.__object_index: Int32ArrayTy = object_index.copy()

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
        return self.__coords.shape[0]

    @property
    def coords(self) -> DoubleArrayTy:
        """Triangle coordinates as a ``(N, 3, 3)`` array ordered by ``[triangle, vertex, xyz]``."""
        return self.__coords.copy()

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
    def vertex_coords(self) -> DoubleArrayTy:
        """Flattened vertex coordinates as a ``(3N, 3)`` array."""
        return self.__coords.reshape(-1, 3).copy()

    @property
    def vertex_normals(self) -> DoubleArrayTy:
        """Flattened vertex normals as a ``(3N, 3)`` array."""
        return self.__normals.reshape(-1, 3).copy()

    @auto_process_plotter()
    def pvplot(
        self,
        plotter: Optional["Plotter"] = None,
        title: str | bool = True,
        color_by: Literal["surface", "object", "none"] = "surface",
        rays: Optional[
            Union[
                "StructuredZRDSegmentData",
                "StructuredZRDRayData",
                Sequence[Union["StructuredZRDSegmentData", "StructuredZRDRayData"]],
            ]
        ] = None,
        cmap: Optional[Union[str, "Colormap"]] = None,
        show_edges: bool = False,
        smooth_shading: bool = True,
        show_scalar_bar: bool = True,
        lighting: bool = True,
        surface_opacity: float | dict[int, float] | None = None,
        ray_color: str = "gold",
        ray_color_by: Literal["none", "segment", "wavelength", "source_object"] = "none",
        ray_cmap: Optional[Union[str, "Colormap"]] = None,
        ray_opacity: float = 0.85,
        ray_line_width: float = 1.5,
        ray_render_lines_as_tubes: bool = True,
        ray_tube_radius: float | None = None,
        ray_split_on_level_reset: bool = True,
        ray_max: int | None = None,
        off_screen: bool = False,
        show: bool = True,
        **kwargs,
    ) -> "Plotter":
        """Plot the shaded model triangle data as a 3D mesh using PyVista.

        Parameters
        ----------
        plotter : :class:`pyvista.Plotter` | None
            An existing PyVista plotter to add the mesh to. If ``None``, a new plotter
            will be created.

            Default: None

        title : str | bool
            A custom title string, or flag indicating whether to use the default title.

            Default: True, such that the default title is used.

        color_by : {"surface", "object", "none"}
            Which categorical index to use for mesh coloring.

            Default: "surface"

        rays : :class:`.StructuredZRDSegmentData` | :class:`.StructuredZRDRayData` |
               Sequence[:class:`.StructuredZRDSegmentData`] | None
            Optional ray segment data to overlay as line segments on top of the shaded model mesh.

            Default: None

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself.

            Default: None, such that PyVista defaults are used.

        show_edges : bool
            Whether to show triangle edges.

            Default: False

        smooth_shading : bool
            Whether to enable smooth shading.

            Default: True

        show_scalar_bar : bool
            Whether to display the scalar bar.

            Default: True

        lighting : bool
            Whether to enable lighting on the mesh.

            Default: True

        surface_opacity : float | dict[int, float] | None
                Surface mesh opacity in percent.

                - If a float, this opacity is applied to all surfaces.
                - If a dict, keys are surface numbers and values are per-surface opacity percentages.
                    The key ``-1`` acts as a default for surfaces not explicitly listed.

                Default: None

        ray_color : str
            Color used for overlaid rays.

            Default: "gold"

        ray_color_by : {"none", "segment", "wavelength", "source_object"}
            Coloring mode for overlaid rays.

            - ``"none"``: use ``ray_color`` for all overlaid rays.
            - ``"segment"``: assign different colors to each rendered segment/polyline.
            - ``"wavelength"``: color by ray wavelength metadata.
            - ``"source_object"``: color by each ray's starting object number.

            Default: "none"

        ray_cmap : str | :class:`matplotlib.colors.Colormap` | None
            Colormap used when ``ray_color_by`` is not ``"none"``.

            Default: None

        ray_opacity : float
            Opacity of overlaid rays.

            Default: 0.85

        ray_line_width : float
            Width of overlaid rays.

            Default: 1.5

        ray_render_lines_as_tubes : bool
            Whether to render overlaid ray lines as tubes.

            Default: True

        ray_tube_radius : float | None
            Optional explicit tube radius for overlaid rays.

            Default: None

        ray_split_on_level_reset : bool
            Whether to split an overlaid segment block into separate rays when ``level``
            resets to zero.

            Default: True

        ray_max : int | None
            Optional maximum number of rays to overlay.

            Default: None

        off_screen : bool
            Whether to create the plotter in off-screen mode.

            Default: False

        show : bool
            Whether to display the plotter window. Set to ``False`` to continue
            customising the plotter before display.

            Default: True

        kwargs : Keyword Arguments
            Additional keyword arguments passed to :meth:`pyvista.Plotter.add_mesh`.

        Returns
        -------
        plotter : :class:`pyvista.Plotter`
            The PyVista plotter object.
        """
        import pyvista as pv

        if plotter is None:
            plotter = pv.Plotter(off_screen=off_screen)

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
            )

        if title == True:
            title = self.title
        if title:
            plotter.add_title(title, font_size=10)

        return plotter
