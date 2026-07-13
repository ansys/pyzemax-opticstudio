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

"""Layout export tool base classes."""

import logging
from pathlib import Path
from typing import Literal

from .._setting_info import _SettingInfo
from ..enums.tools import ToolType
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.units import to_quantity
from .tool import Tool

logger = logging.getLogger(__name__)

_TY_LINE_THICK_TYPE = Literal["thinnest", "thin", "standard", "thick", "thickest"]


def _validate_line_thickness(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "thinnest" | "thin" | "standard" | "thick" | "thickest":
                return value.title()

    raise ValueError(f"Expected line thickness to be one of: {_TY_LINE_THICK_TYPE.__args__}")


def _convert_line_thickness(value, *_):
    return value.lower()


def _validate_output_file(value, opsys, sview):
    from ..launcher import get_zos

    if isinstance(value, str) and value.casefold() == "default":
        value = opsys.filepath.with_suffix(".png")

    filepath = Path(value).with_suffix(".png").resolve()
    sview._outfile_parent_dir = filepath.parent

    if get_zos().version.epoch < 26:
        return filepath.name  # ZOS-API versions prior to 26 only support file name, not full path
    return filepath


def _convert_output_file(value, opsys, sview):
    if not value:
        value = opsys.filepath.with_suffix(".png").name
    try:
        return sview._outfile_parent_dir / value
    except AttributeError:
        return opsys.filepath.parent / value


class LayoutExportToolBase(Tool):
    """Layout export tool base class."""

    _setting_metadata = {
        "output_file": _SettingInfo("OutputFileName", validator=_validate_output_file, converter=_convert_output_file),
        "xpixels": _SettingInfo("OutputPixelWidth"),
        "ypixels": _SettingInfo("OutputPixelHeight"),
        "fletch_rays": _SettingInfo("FletchRays"),
        "surf_line_thickness": _SettingInfo(
            "SurfaceLineThickness", validator=_validate_line_thickness, converter=_convert_line_thickness
        ),
        "ray_line_thickness": _SettingInfo(
            "RaysLineThickness", validator=_validate_line_thickness, converter=_convert_line_thickness
        ),
    }

    def __init__(
        self,
        tool_type: Literal[
            ToolType.CrossSectionExport,
            ToolType.Seq3DViewerExport,
            ToolType.SeqShadedModelExport,
            ToolType.Nsc3DViewerExport,
            ToolType.NscShadedModelExport,
        ],
        opsys=None,
    ):
        """Construct the tool."""
        super().__init__(tool_type, opsys=opsys)

        self.settings_view._outfile_parent_dir = self.opsys.filepath.parent
        self.TheTool.SaveImageAsFile = True  # always save as file
        self.TheTool.OutputFileName = self.opsys.filepath.with_suffix(".png").name  # set default output file name

    @property
    def output_file(self) -> Path:
        """The output file path."""
        return self.settings_view.output_file

    @output_file.setter
    def output_file(self, value: Path | str):
        self.settings_view.output_file = value

    @property
    def xpixels(self) -> int:
        """The number of pixels in the x-direction."""
        return self.settings_view.xpixels

    @xpixels.setter
    def xpixels(self, value: int):
        self.settings_view.xpixels = value

    @property
    def ypixels(self) -> int:
        """The number of pixels in the y-direction."""
        return self.settings_view.ypixels

    @ypixels.setter
    def ypixels(self, value: int):
        self.settings_view.ypixels = value

    @property
    def fletch_rays(self) -> bool:
        """Whether to fletch rays in the layout export."""
        return self.settings_view.fletch_rays

    @fletch_rays.setter
    def fletch_rays(self, value: bool):
        self.settings_view.fletch_rays = value

    @property
    def surf_line_thickness(self) -> _TY_LINE_THICK_TYPE:
        """The surface line thickness for the layout export."""
        return self.settings_view.surf_line_thickness

    @surf_line_thickness.setter
    def surf_line_thickness(self, value: _TY_LINE_THICK_TYPE):
        self.settings_view.surf_line_thickness = value

    @property
    def ray_line_thickness(self) -> _TY_LINE_THICK_TYPE:
        """The ray line thickness for the layout export."""
        return self.settings_view.ray_line_thickness

    @ray_line_thickness.setter
    def ray_line_thickness(self, value: _TY_LINE_THICK_TYPE):
        self.settings_view.ray_line_thickness = value

    def _handle_output_file_post_run(self):
        """Handle moving the output file from the ZOS program directory to the desired output path, if necessary."""
        from ..launcher import get_zos

        settings_cache = self.get_last_settings()
        zos = get_zos()

        requested_out_file: Path = settings_cache["output_file"]
        # Prior to 26R1, image file was always saved to the ZOS program directory regardless of the specified path
        if zos.version.epoch < 26:
            actual_out_file = zos.metadata.program_dir / requested_out_file.name
        else:
            actual_out_file = requested_out_file

        if not actual_out_file.exists():
            raise FileNotFoundError(
                f"Expected output file '{actual_out_file}' does not exist. The layout export may have failed."
            )
        if actual_out_file != requested_out_file:
            actual_out_file.rename(requested_out_file)
        logger.info("Layout export file saved to: '%s'", requested_out_file)

        return requested_out_file


def _validate_camera_angle(value, *_):
    return to_quantity(value, "deg").m


def _convert_camera_angle(value, *_):
    return to_quantity(value, "deg")


class Layout3DExportToolBase(LayoutExportToolBase):
    """3D view export tool base."""

    _setting_metadata = {
        **LayoutExportToolBase._setting_metadata,
        "camera_elev": _SettingInfo(
            "CameraViewpointAngleZ", validator=_validate_camera_angle, converter=_convert_camera_angle
        ),
        "camera_azim": _SettingInfo(
            "CameraViewpointAngleY", validator=_validate_camera_angle, converter=_convert_camera_angle
        ),
        "camera_roll": _SettingInfo(
            "CameraViewpointAngleX", validator=_validate_camera_angle, converter=_convert_camera_angle
        ),
        "split_nsc_rays": _SettingInfo("SplitNSCRays"),
        "scatter_nsc_rays": _SettingInfo("ScatterNSCRays"),
    }

    @property
    def camera_elev(self) -> RealQuantityTy:
        """The camera elevation angle for the 3D view export."""
        return self.settings_view.camera_elev

    @camera_elev.setter
    def camera_elev(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.camera_elev = value

    @property
    def camera_azim(self) -> RealQuantityTy:
        """The camera azimuth angle for the 3D view export."""
        return self.settings_view.camera_azim

    @camera_azim.setter
    def camera_azim(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.camera_azim = value

    @property
    def camera_roll(self) -> RealQuantityTy:
        """The camera roll angle for the 3D view export."""
        return self.settings_view.camera_roll

    @camera_roll.setter
    def camera_roll(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.camera_roll = value

    @property
    def split_nsc_rays(self) -> bool:
        """Whether to split NSC rays for the 3D view export."""
        return self.settings_view.split_nsc_rays

    @split_nsc_rays.setter
    def split_nsc_rays(self, value: bool):
        self.settings_view.split_nsc_rays = value

    @property
    def scatter_nsc_rays(self) -> bool:
        """Whether to scatter NSC rays for the 3D view export."""
        return self.settings_view.scatter_nsc_rays

    @scatter_nsc_rays.setter
    def scatter_nsc_rays(self, value: bool):
        self.settings_view.scatter_nsc_rays = value
