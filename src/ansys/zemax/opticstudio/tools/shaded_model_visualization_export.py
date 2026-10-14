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

"""Shaded model visualization export tool related classes."""

from contextlib import contextmanager
import logging
from typing import Generator, Iterable, Literal, cast

import numpy as np
from numpy.typing import NDArray

from .._setting_info import _SettingInfo
from .._typing import TypeVar
from ..enums.tools import ToolType
from ..results.outputs.tools.shaded_model_visualization_export import (
    ShadedModelVisualizationExportExecMetadata,
    ShadedModelVisualizationExportOutput,
)
from ..surfaces import Surface
from ..task import SettingsView, Task
from ..utilities._type_aliases import DoubleArrayTy, Int32ArrayTy
from ..utilities.misc import filter_none_to_dict
from ..utilities.refs import get_owning_opsys
from ..utilities.units import lens_quantity
from .tool import Tool

logger = logging.getLogger(__name__)


_TY_SURFACE_FILTER = Surface | str | int | Literal["all"]
_TY_OBJECT_FILTER = int | str | Literal["all"]


def _validate_surface_filter(value, opsys, *_):
    if isinstance(value, str):
        sval = value.strip()
        if sval.casefold() == "all":
            return -1

        if sval.lstrip("+-").isdigit():
            value = int(sval)
        else:
            value = opsys[sval]

    if isinstance(value, Surface):
        if get_owning_opsys(value) is not opsys:
            raise ValueError(
                f"Surface {value} is associated with a different optical system than this tool's optical system."
            )
        return value.number

    try:
        ivalue = int(value)
    except Exception as ex:
        raise TypeError(f"Expected a surface index, surface name, Surface object, or 'all', got '{value}'.") from ex

    if ivalue < -1:
        raise ValueError("Surface filter must be -1 (all) or a non-negative integer surface index.")

    return ivalue


def _convert_surface_filter(value, *_):
    if isinstance(value, Surface):
        return value.number
    return int(value)


def _validate_object_filter(value, *_):
    if isinstance(value, str):
        sval = value.strip()
        if sval.casefold() == "all":
            return -1
        if not sval.lstrip("+-").isdigit():
            raise ValueError(f"Expected object_number to be an integer or 'all', got '{value}'.")
        value = int(sval)

    try:
        ivalue = int(value)
    except Exception as ex:
        raise TypeError(f"Expected object_number to be an integer or 'all', got '{value}'.") from ex

    if ivalue < -1:
        raise ValueError("Object filter must be -1 (all) or a non-negative integer object index.")

    return ivalue


def _convert_object_filter(value, *_):
    return int(value)


T_TriArrData = TypeVar("T_TriArrData", np.float64, np.int32, np.int64)


class ShadedModelVisualizationExportTool(Tool):
    """A shaded model visualization export tool."""

    _setting_metadata = {
        "start_surface": _SettingInfo(
            "StartSurface", validator=_validate_surface_filter, converter=_convert_surface_filter
        ),
        "end_surface": _SettingInfo(
            "EndSurface", validator=_validate_surface_filter, converter=_convert_surface_filter
        ),
        "object": _SettingInfo("Object", validator=_validate_object_filter, converter=_convert_object_filter),
    }

    def __init__(self, opsys=None):
        """Initialize the tool."""
        super().__init__(ToolType.ShadedModelVisualizationExport, opsys=opsys)

    @property
    def start_surface(self) -> int:
        """First surface included in the output triangles, or ``-1`` for all."""
        return self.settings_view.start_surface

    @start_surface.setter
    def start_surface(self, value: _TY_SURFACE_FILTER):
        self.settings_view.start_surface = value

    @property
    def end_surface(self) -> int:
        """Last surface included in the output triangles, or ``-1`` for all."""
        return self.settings_view.end_surface

    @end_surface.setter
    def end_surface(self, value: _TY_SURFACE_FILTER):
        self.settings_view.end_surface = value

    @property
    def object_number(self) -> int:
        """Object index included in the output triangles, or ``-1`` for all objects."""
        return self.settings_view.object

    @object_number.setter
    def object_number(self, value: _TY_OBJECT_FILTER):
        self.settings_view.object = value

    @property
    def object(self) -> int:
        """Alias for :attr:`.ShadedModelVisualizationExportTool.object_number`."""
        return self.object_number

    @object.setter
    def object(self, value: _TY_OBJECT_FILTER):
        self.object_number = value

    @staticmethod
    def _vector_to_triangle_array(TheVector, name: str, dtype: type[T_TriArrData]) -> NDArray[T_TriArrData]:
        if TheVector is None:
            raise RuntimeError(f"Expected vector data for '{name}', got None.")

        arr = np.asarray(getattr(TheVector, "Data", TheVector), dtype=dtype).reshape(-1)
        if arr.size % 3 != 0:
            raise ValueError(f"Expected '{name}' to contain 3 values per triangle vertex, got {arr.size} total values.")

        return arr.reshape(-1, 3)

    def _extract_triangle_data_from_vectors(self, triangle_list):
        x = self._vector_to_triangle_array(triangle_list.XCoords, "XCoords", np.float64)
        y = self._vector_to_triangle_array(triangle_list.YCoords, "YCoords", np.float64)
        z = self._vector_to_triangle_array(triangle_list.ZCoords, "ZCoords", np.float64)

        x_norm = self._vector_to_triangle_array(triangle_list.XNormals, "XNormals", np.float64)
        y_norm = self._vector_to_triangle_array(triangle_list.YNormals, "YNormals", np.float64)
        z_norm = self._vector_to_triangle_array(triangle_list.ZNormals, "ZNormals", np.float64)

        surface_index = self._vector_to_triangle_array(triangle_list.SurfaceIndex, "SurfaceIndex", np.int32)
        object_index = self._vector_to_triangle_array(triangle_list.ObjectIndex, "ObjectIndex", np.int32)

        num_triangles = int(triangle_list.NumberOfTriangles)
        if x.shape[0] != num_triangles:
            raise ValueError(
                "The vector data does not match NumberOfTriangles. "
                f"Expected {num_triangles}, but found {x.shape[0]}."
            )

        coords = lens_quantity(cast(DoubleArrayTy, np.stack((x, y, z), axis=-1)), opsys=self.opsys)
        normals = cast(DoubleArrayTy, np.stack((x_norm, y_norm, z_norm), axis=-1))
        return coords, normals, surface_index, object_index

    def _extract_triangle_data_from_get_vertex(self, triangle_list):
        num_triangles = int(triangle_list.NumberOfTriangles)

        coords: DoubleArrayTy = np.zeros((num_triangles, 3, 3), dtype=np.float64)
        normals: DoubleArrayTy = np.zeros((num_triangles, 3, 3), dtype=np.float64)
        surface_index: Int32ArrayTy = np.zeros((num_triangles, 3), dtype=np.int32)
        object_index: Int32ArrayTy = np.zeros((num_triangles, 3), dtype=np.int32)

        for tri_idx in range(num_triangles):
            for vert_idx in range(3):
                result = triangle_list.GetVertex(tri_idx, vert_idx)
                if not isinstance(result, tuple) or len(result) != 9:
                    raise RuntimeError(
                        "Unexpected return from IShadedModelTriangleList.GetVertex. "
                        f"Expected tuple of length 9, got: {result!r}"
                    )

                success, x, y, z, x_norm, y_norm, z_norm, surf_idx, obj_idx = result
                if not success:
                    raise RuntimeError(f"GetVertex failed for triangle index {tri_idx} and vertex index {vert_idx}.")

                coords[tri_idx, vert_idx, :] = (x, y, z)
                normals[tri_idx, vert_idx, :] = (x_norm, y_norm, z_norm)
                surface_index[tri_idx, vert_idx] = surf_idx
                object_index[tri_idx, vert_idx] = obj_idx

        return lens_quantity(coords, opsys=self.opsys), normals, surface_index, object_index

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        start_surface: _TY_SURFACE_FILTER | None = None,
        end_surface: _TY_SURFACE_FILTER | None = None,
        object_number: _TY_OBJECT_FILTER | None = None,
        **_,
    ) -> ShadedModelVisualizationExportOutput:
        """Execute the shaded model visualization export tool with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        start_surface : :class:`.Surface` | str | int | {"all"}
            The first surface of the lens group to be included in the shaded model visualization export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)
                - the string "all" to indicate all surfaces should be used

            Default: None, such that the current value of this setting is used.

        end_surface : :class:`.Surface` | str | int | {"all"}
            The last surface of the lens group to be included in the shaded model visualization export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)
                - the string "all" to indicate all surfaces should be used

            Default: None, such that the current value of this setting is used.

        object_number : int | str | {"all"}
            The object index to include in the output triangles. Use the string "all" to indicate all
            objects should be used.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.ShadedModelVisualizationExportOutput`
            The output of the shaded model visualization export execution.
        """
        logger.info(
            "Note: It is recommended to use the optical system draw methods as a more direct visualization approach. "
            "Those methods utilize this tool under the hood, but provide a cleaner interface with only a single call "
            "required to generate a visualization of the optical system."
        )

        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                start_surface=start_surface,
                end_surface=end_surface,
                object=object_number,
            ),
        )

        triangle_list = self.TheTool.GetResults()
        if triangle_list is None:
            raise RuntimeError("Shaded model visualization export did not return triangle data.")

        try:
            coords, normals, surface_index, object_index = self._extract_triangle_data_from_vectors(triangle_list)
        except Exception:
            logger.debug(
                "Falling back to triangle extraction via GetVertex due to vector-data extraction failure.",
                exc_info=True,
            )
            coords, normals, surface_index, object_index = self._extract_triangle_data_from_get_vertex(triangle_list)

        settings_cache = self.get_last_settings()
        meta = ShadedModelVisualizationExportExecMetadata(
            **base_meta.asdict(),
            start_surface=int(settings_cache["start_surface"]),
            end_surface=int(settings_cache["end_surface"]),
            object_number=int(settings_cache["object"]),
            number_of_triangles=int(triangle_list.NumberOfTriangles),
            number_of_surfaces=int(triangle_list.NumberOfSurfaces),
            total_number_of_objects=int(triangle_list.TotalNumberOfObjects),
        )

        return ShadedModelVisualizationExportOutput(
            meta,
            coords=coords,
            normals=normals,
            surface_index=surface_index,
            object_index=object_index,
            name=name,
        )

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        start_surface: _TY_SURFACE_FILTER | None = None,
        end_surface: _TY_SURFACE_FILTER | None = None,
        object_number: _TY_OBJECT_FILTER | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve settings for the shaded model visualization export tool.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        start_surface : :class:`.Surface` | str | int | {"all"}
            The first surface of the lens group to be included in the shaded model visualization export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)
                - the string "all" to indicate all surfaces should be used

            Default: None, meaning this setting will not be updated.

        end_surface : :class:`.Surface` | str | int | {"all"}
            The last surface of the lens group to be included in the shaded model visualization export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)
                - the string "all" to indicate all surfaces should be used

            Default: None, meaning this setting will not be updated.

        object_number : int | str | {"all"}
            The object index to include in the output triangles. Use the string "all" to indicate all
            objects should be used.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                start_surface=start_surface,
                end_surface=end_surface,
                object=object_number,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        start_surface: _TY_SURFACE_FILTER | None = None,
        end_surface: _TY_SURFACE_FILTER | None = None,
        object_number: _TY_OBJECT_FILTER | None = None,
        **_,
    ) -> Generator[SettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        start_surface : :class:`.Surface` | str | int | {"all"}
            The first surface of the lens group to be included in the shaded model visualization export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)
                - the string "all" to indicate all surfaces should be used

            Default: None, meaning this setting will not be updated.

        end_surface : :class:`.Surface` | str | int | {"all"}
            The last surface of the lens group to be included in the shaded model visualization export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)
                - the string "all" to indicate all surfaces should be used

            Default: None, meaning this setting will not be updated.

        object_number : int | str | {"all"}
            The object index to include in the output triangles. Use the string "all" to indicate all
            objects should be used.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        :class:`.SettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                start_surface=start_surface,
                end_surface=end_surface,
                object=object_number,
            ),
        ) as settings_view:
            yield settings_view
