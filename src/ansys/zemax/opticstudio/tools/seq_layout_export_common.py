# pyright: reportReturnType=false

"""Sequential layout export tool base class."""

import logging
from pathlib import Path
from typing import Literal

from .._setting_info import _FIELD_SETTING_INFO, _WAVE_SETTING_INFO, _SettingInfo, _SurfaceSettingInfo
from ..enums.tools import ToolType
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.units import to_quantity
from .tool import Tool

logger = logging.getLogger(__name__)

_TY_LINE_THICK_TYPE = Literal["thinnest", "thin", "standard", "thick", "thickest"]
_TY_RAYS_COLOR_BY = Literal["fields", "wavelength"]


def _validate_line_thickness(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "thinnest" | "thin" | "standard" | "thick" | "thickest":
                return value.title()

    raise ValueError(f"Expected line thickness to be one of: {_TY_LINE_THICK_TYPE.__args__}")


def _convert_line_thickness(value, *_):
    return value.lower()


def _validate_rays_color_by(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "fields" | "wavelength" | "config":
                return value.title()

    raise ValueError(f"Expected rays color by to be one of: {_TY_RAYS_COLOR_BY.__args__}")


def _convert_rays_color_by(value, *_):
    return value.lower()


def _validate_output_file(value, opsys, sview):
    if isinstance(value, str) and value.casefold() == "default":
        value = opsys.filepath.with_suffix(".png")

    filepath = Path(value).with_suffix(".png").resolve()
    sview._outfile_parent_dir = filepath.parent

    return filepath.name


def _convert_output_file(value, opsys, sview):
    if not value:
        value = opsys.filepath.with_suffix(".png").name
    try:
        return sview._outfile_parent_dir / value
    except AttributeError:
        return opsys.filepath.parent / value


class SeqLayoutExportToolBase(Tool):
    """A sequential layout export tool base class."""

    _setting_metadata = {
        "output_file": _SettingInfo("OutputFileName", validator=_validate_output_file, converter=_convert_output_file),
        "xpixels": _SettingInfo("OutputPixelWidth"),
        "ypixels": _SettingInfo("OutputPixelHeight"),
        "start_surf": _SurfaceSettingInfo("StartSurface"),
        "end_surf": _SurfaceSettingInfo("EndSurface"),
        "num_rays": _SettingInfo("NumberOfRays"),
        "wave": _WAVE_SETTING_INFO,
        "field": _FIELD_SETTING_INFO,
        "fletch_rays": _SettingInfo("FletchRays"),
        "delete_vignetted": _SettingInfo("DeleteVignetted"),
        "surf_line_thickness": _SettingInfo(
            "SurfaceLineThickness", validator=_validate_line_thickness, converter=_convert_line_thickness
        ),
        "ray_line_thickness": _SettingInfo(
            "RaysLineThickness", validator=_validate_line_thickness, converter=_convert_line_thickness
        ),
        "color_rays_by": _SettingInfo(
            "ColorRaysBy", validator=_validate_rays_color_by, converter=_convert_rays_color_by
        ),
    }

    _only_enabled_for = "seq"

    def __init__(
        self,
        tool_type: Literal[ToolType.CrossSectionExport, ToolType.Seq3DViewerExport, ToolType.SeqShadedModelExport],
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
    def start_surf(self) -> Surface:
        """The starting surface for the cross section export."""
        return self.settings_view.start_surf

    @start_surf.setter
    def start_surf(self, value: Surface | int | str):
        self.settings_view.start_surf = value

    @property
    def end_surf(self) -> Surface:
        """The ending surface for the cross section export."""
        return self.settings_view.end_surf

    @end_surf.setter
    def end_surf(self, value: Surface | int | str):
        self.settings_view.end_surf = value

    @property
    def num_rays(self) -> int:
        """The number of rays to use for the cross section export."""
        return self.settings_view.num_rays

    @num_rays.setter
    def num_rays(self, value: int):
        self.settings_view.num_rays = value

    @property
    def wave(self) -> Wavelength | Literal["all"]:
        """The wavelength for the cross section export."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | int | str):
        self.settings_view.wave = value

    @property
    def field(self) -> Field | Literal["all"]:
        """The field for the cross section export."""
        return self.settings_view.field

    @field.setter
    def field(self, value: Field | int | str):
        self.settings_view.field = value

    @property
    def fletch_rays(self) -> bool:
        """Whether to fletch rays in the cross section export."""
        return self.settings_view.fletch_rays

    @fletch_rays.setter
    def fletch_rays(self, value: bool):
        self.settings_view.fletch_rays = value

    @property
    def delete_vignetted(self) -> bool:
        """Whether to delete vignetted rays in the cross section export."""
        return self.settings_view.delete_vignetted

    @delete_vignetted.setter
    def delete_vignetted(self, value: bool):
        self.settings_view.delete_vignetted = value

    @property
    def surf_line_thickness(self) -> _TY_LINE_THICK_TYPE:
        """The surface line thickness for the cross section export."""
        return self.settings_view.surf_line_thickness

    @surf_line_thickness.setter
    def surf_line_thickness(self, value: _TY_LINE_THICK_TYPE):
        self.settings_view.surf_line_thickness = value

    @property
    def ray_line_thickness(self) -> _TY_LINE_THICK_TYPE:
        """The ray line thickness for the cross section export."""
        return self.settings_view.ray_line_thickness

    @ray_line_thickness.setter
    def ray_line_thickness(self, value: _TY_LINE_THICK_TYPE):
        self.settings_view.ray_line_thickness = value

    @property
    def color_rays_by(self) -> _TY_RAYS_COLOR_BY:
        """The setting for coloring rays by fields or wavelength in the cross section export."""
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


def _validate_camera_angle(value, *_):
    return to_quantity(value, "deg").m


def _convert_camera_angle(value, *_):
    return to_quantity(value, "deg")


class Seq3DModelExportToolBase(SeqLayoutExportToolBase):
    """A sequential 3D view export tool."""

    _setting_metadata = {
        **SeqLayoutExportToolBase._setting_metadata,
        "ray_pattern": _SettingInfo(
            "RayPattern", validator=_validate_ray_pattern_type, converter=_convert_ray_pattern_type
        ),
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
    def ray_pattern(self) -> _TY_RAY_PATTERN_TYPE:
        """The ray pattern type for the 3D view export."""
        return self.settings_view.ray_pattern

    @ray_pattern.setter
    def ray_pattern(self, value: _TY_RAY_PATTERN_TYPE):
        self.settings_view.ray_pattern = value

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
