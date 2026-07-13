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

# pyright: reportReturnType=false

"""Non-sequential layout export tool base class."""

import logging
from pathlib import Path
from typing import Literal

from .._setting_info import _SettingInfo
from ..task import SettingsView
from ..utilities.misc import has_path
from .layout_export_common import Layout3DExportToolBase

logger = logging.getLogger(__name__)

_TY_NSC_RAYS_COLOR_BY = Literal["source", "wave number", "wavelength", "segment"]


def _validate_zrd_file(value, opsys, *_):
    if not value:
        return str()

    if isinstance(value, str) and value.casefold() == "default":
        value = opsys.filepath

    filepath = Path(value).with_suffix(".ZRD").resolve()
    if not filepath.is_file():
        raise FileNotFoundError(f"The file '{filepath}' could not be found.")

    return str(filepath.name)


def _convert_zrd_file(value, opsys, *_):
    if not value:
        return None
    if has_path(value):
        return Path(value)
    return opsys.filepath.parent / value


def _validate_ray_filter(value, _, sview: SettingsView):
    if not value:
        return str()
    if sview.zrd_file is None:
        logger.warning("Ray filter is set but no ZRD file is given. The ray filter will be ignored.")
        return str()
    return str(value)


def _convert_ray_filter(value, *_):
    if not value:
        return None
    return str(value)


def _validate_rays_color_by(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "source":
                return "SourceNumber"
            case "wave number":
                return "WaveNumber"
            case "wavelength":
                return "Wavelength"
            case "segment":
                return "SegmentNumber"

    raise ValueError(f"Expected rays color by to be one of: {_TY_NSC_RAYS_COLOR_BY.__args__}")


def _convert_rays_color_by(value, *_):
    match value:
        case "SourceNumber":
            return "source"
        case "WaveNumber":
            return "wave number"
        case "Wavelength":
            return "wavelength"
        case "SegmentNumber":
            return "segment"


class NscLayoutExportToolBase(Layout3DExportToolBase):
    """A non-sequential layout export tool base class."""

    _setting_metadata = {
        **Layout3DExportToolBase._setting_metadata,
        "zrd_file": _SettingInfo("RayDatabase", validator=_validate_zrd_file, converter=_convert_zrd_file),
        "ray_filter": _SettingInfo("Filter", validator=_validate_ray_filter, converter=_convert_ray_filter),
        "use_polarization": _SettingInfo("UsePolarization"),
        "color_rays_by": _SettingInfo(
            "ColorRaysBy", validator=_validate_rays_color_by, converter=_convert_rays_color_by
        ),
    }

    _only_enabled_for = "nsc"

    @property
    def zrd_file(self) -> Path | None:
        """The ZRD file to use for the 3D view export."""
        return self.settings_view.zrd_file

    @zrd_file.setter
    def zrd_file(self, value: str | Path | None):
        self.settings_view.zrd_file = value

    @property
    def ray_filter(self) -> str:
        """The setting for the ray filter in the 3D view export."""
        return self.settings_view.ray_filter

    @ray_filter.setter
    def ray_filter(self, value: str):
        self.settings_view.ray_filter = value

    @property
    def use_polarization(self) -> bool:
        """Whether to use polarization in the 3D view export."""
        return self.settings_view.use_polarization

    @use_polarization.setter
    def use_polarization(self, value: bool):
        self.settings_view.use_polarization = value

    @property
    def color_rays_by(self) -> _TY_NSC_RAYS_COLOR_BY:
        """The setting for coloring rays in the 3D view export."""
        return self.settings_view.color_rays_by

    @color_rays_by.setter
    def color_rays_by(self, value: _TY_NSC_RAYS_COLOR_BY):
        self.settings_view.color_rays_by = value
