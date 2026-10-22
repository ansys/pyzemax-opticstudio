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

"""Sequential layout export tool base class."""

import logging
from typing import Literal

from .._setting_info import _FIELD_SETTING_INFO, _WAVE_SETTING_INFO, _SettingInfo, _SurfaceSettingInfo
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from .layout_export_common import Layout3DExportToolBase, LayoutExportToolBase

logger = logging.getLogger(__name__)

_TY_RAYS_COLOR_BY = Literal["fields", "wavelength"]


def _validate_rays_color_by(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "fields" | "wavelength" | "config":
                return value.title()

    raise ValueError(f"Expected rays color by to be one of: {_TY_RAYS_COLOR_BY.__args__}")


def _convert_rays_color_by(value, *_):
    return value.lower()


class SeqLayoutExportToolBase(LayoutExportToolBase):
    """A sequential layout export tool base class."""

    _setting_metadata = {
        **LayoutExportToolBase._setting_metadata,
        "start_surf": _SurfaceSettingInfo("StartSurface"),
        "end_surf": _SurfaceSettingInfo("EndSurface"),
        "num_rays": _SettingInfo("NumberOfRays"),
        "wave": _WAVE_SETTING_INFO,
        "field": _FIELD_SETTING_INFO,
        "delete_vignetted": _SettingInfo("DeleteVignetted"),
        "color_rays_by": _SettingInfo(
            "ColorRaysBy", validator=_validate_rays_color_by, converter=_convert_rays_color_by
        ),
    }

    _only_enabled_for = "seq"

    @property
    def start_surf(self) -> Surface:
        """The starting surface for the layout export."""
        return self.settings_view.start_surf

    @start_surf.setter
    def start_surf(self, value: Surface | str | int):
        self.settings_view.start_surf = value

    @property
    def end_surf(self) -> Surface:
        """The ending surface for the layout export."""
        return self.settings_view.end_surf

    @end_surf.setter
    def end_surf(self, value: Surface | str | int):
        self.settings_view.end_surf = value

    @property
    def num_rays(self) -> int:
        """The number of rays to use for the layout export."""
        return self.settings_view.num_rays

    @num_rays.setter
    def num_rays(self, value: int):
        self.settings_view.num_rays = value

    @property
    def wave(self) -> Wavelength | Literal["all"]:
        """The wavelength for the layout export."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | str | int):
        self.settings_view.wave = value

    @property
    def field(self) -> Field | Literal["all"]:
        """The field for the layout export."""
        return self.settings_view.field

    @field.setter
    def field(self, value: Field | str | int):
        self.settings_view.field = value

    @property
    def delete_vignetted(self) -> bool:
        """Whether to delete vignetted rays in the layout export."""
        return self.settings_view.delete_vignetted

    @delete_vignetted.setter
    def delete_vignetted(self, value: bool):
        self.settings_view.delete_vignetted = value

    @property
    def color_rays_by(self) -> _TY_RAYS_COLOR_BY:
        """The setting for coloring rays by fields or wavelength in the layout export."""
        return self.settings_view.color_rays_by

    @color_rays_by.setter
    def color_rays_by(self, value: _TY_RAYS_COLOR_BY):
        self.settings_view.color_rays_by = value


_TY_RAY_PATTERN_TYPE = Literal["xy-fan", "x-fan", "y-fan", "ring", "list", "random", "grid", "solid-ring"]


def _validate_ray_pattern_type(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "xy-fan":
                return "XYFan"
            case "x-fan":
                return "XFan"
            case "y-fan":
                return "YFan"
            case "ring":
                return "Ring"
            case "list":
                from ..launcher import get_zos

                raylist_path = get_zos().metadata.data_dir / "Miscellaneous" / "RAYLIST.txt"
                if raylist_path.is_file():
                    logger.info("Layout rays will be loaded from: '%s'", raylist_path)
                else:
                    logger.warning(
                        "Expected ray pattern type 'list' to load rays from a ray list file, but the "
                        "default ray list file was not found at: '%s'. Please ensure the file exists "
                        "or specify a different ray pattern type.",
                        raylist_path,
                    )
                return "List"
            case "random":
                return "Random"
            case "grid":
                return "Grid"
            case "solid-ring":
                return "SolidRing"

    raise ValueError(f"Expected ray pattern type to be one of: {_TY_RAY_PATTERN_TYPE.__args__}")


def _convert_ray_pattern_type(value, *_):
    match value:
        case "XYFan":
            return "xy-fan"
        case "XFan":
            return "x-fan"
        case "YFan":
            return "y-fan"
        case "Ring":
            return "ring"
        case "List":
            return "list"
        case "Random":
            return "random"
        case "Grid":
            return "grid"
        case "SolidRing":
            return "solid-ring"


class Seq3DModelExportToolBase(SeqLayoutExportToolBase, Layout3DExportToolBase):
    """A sequential 3D view export tool."""

    _setting_metadata = {
        **SeqLayoutExportToolBase._setting_metadata,
        **Layout3DExportToolBase._setting_metadata,
        "ray_pattern": _SettingInfo(
            "RayPattern", validator=_validate_ray_pattern_type, converter=_convert_ray_pattern_type
        ),
    }

    @property
    def ray_pattern(self) -> _TY_RAY_PATTERN_TYPE:
        """The ray pattern type for the 3D view export."""
        return self.settings_view.ray_pattern

    @ray_pattern.setter
    def ray_pattern(self, value: _TY_RAY_PATTERN_TYPE):
        self.settings_view.ray_pattern = value
