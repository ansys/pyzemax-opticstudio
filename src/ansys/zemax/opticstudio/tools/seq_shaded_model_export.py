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

"""Sequential shaded model export tool related classes."""

from contextlib import contextmanager
import logging
from pathlib import Path
from typing import Generator, Iterable, Literal

from .._setting_info import _SettingInfo
from ..enums.tools import ToolType
from ..results.outputs.tools.seq_layout_export import (
    SeqShadedModelExportExecMetadata,
    SeqShadedModelExportOutput,
)
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import SettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import filter_none_to_dict
from ..utilities.units import to_quantity
from .layout_export_common import _TY_LINE_THICK_TYPE
from .seq_layout_export_common import (
    _TY_RAY_PATTERN_TYPE,
    _TY_RAYS_COLOR_BY,
    Seq3DModelExportToolBase,
)

logger = logging.getLogger(__name__)

_TY_OPACITY_TYPE = Literal["ignore", "consider", "50%"]


def _validate_opacity_type(value, *_):
    if isinstance(value, str):
        match value.casefold().replace(" ", ""):
            case "ignore" | "consider":
                return value.title()
            case "50%" | "50percent" | "all50percent":
                return "All50Percent"

    raise ValueError(f"Expected opacity to be one of {_TY_OPACITY_TYPE.__args__}, but got '{value}'.")


def _convert_opacity_type(value, *_):
    match value:
        case "Ignore":
            return "ignore"
        case "Consider":
            return "consider"
        case "All50Percent":
            return "50%"


def _validate_brightness(value, *_):
    pv = to_quantity(value, "%").m
    if not (0 < pv <= 100) or pv % 10 != 0:
        raise ValueError("Brightness must be a percentage value in increments of 10%, between 0 and 100% (exclusive).")
    return f"P{int(pv)}"


def _convert_brightness(value, *_):
    return to_quantity(int(value[1:]), "%")


def _validate_num_segments(value, *_):
    v = int(value)
    if v not in (8, 16, 32, 64, 128):
        raise ValueError("Number of segments must be one of 8, 16, 32, 64, or 128.")

    return f"S_{v}"


def _convert_num_segments(value, *_):
    return int(value.replace("S_", ""))


def _validate_draw_section(value, *_):
    pv = to_quantity(value, "%").m
    if pv not in (25, 50, 75, 100):
        raise ValueError("Draw section must be a percentage value of 25%, 50%, 75%, or 100%.")
    return f"P{int(pv)}"


def _convert_draw_section(value, *_):
    return to_quantity(int(value[1:]), "%")


class SeqShadedModelExportTool(Seq3DModelExportToolBase):
    """A sequential shaded model export tool."""

    _setting_metadata = {
        **Seq3DModelExportToolBase._setting_metadata,
        "angular_segments": _SettingInfo(
            "AngularSegments", validator=_validate_num_segments, converter=_convert_num_segments
        ),
        "radial_segments": _SettingInfo(
            "RadialSegments", validator=_validate_num_segments, converter=_convert_num_segments
        ),
        "opacity": _SettingInfo("Opacity", validator=_validate_opacity_type, converter=_convert_opacity_type),
        "brightness": _SettingInfo("Brightness", validator=_validate_brightness, converter=_convert_brightness),
        "draw_section": _SettingInfo("DrawSection", validator=_validate_draw_section, converter=_convert_draw_section),
    }

    def __init__(self, opsys=None):
        """Initialize the tool."""
        super().__init__(ToolType.SeqShadedModelExport, opsys=opsys)

    @property
    def angular_segments(self) -> Literal[8, 16, 32, 64, 128]:
        """Get or set the number of angular segments for the shaded model export."""
        return self.settings_view.angular_segments

    @angular_segments.setter
    def angular_segments(self, value: Literal[8, 16, 32, 64, 128]):
        self.settings_view.angular_segments = value

    @property
    def radial_segments(self) -> Literal[8, 16, 32, 64, 128]:
        """Get or set the number of radial segments for the shaded model export."""
        return self.settings_view.radial_segments

    @radial_segments.setter
    def radial_segments(self, value: Literal[8, 16, 32, 64, 128]):
        self.settings_view.radial_segments = value

    @property
    def opacity(self) -> _TY_OPACITY_TYPE:
        """Get or set the opacity setting for the shaded model export."""
        return self.settings_view.opacity

    @opacity.setter
    def opacity(self, value: _TY_OPACITY_TYPE):
        self.settings_view.opacity = value

    @property
    def brightness(self) -> RealQuantityTy:
        """Get or set the brightness setting for the shaded model export."""
        return self.settings_view.brightness

    @brightness.setter
    def brightness(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.brightness = value

    @property
    def draw_section(self) -> RealQuantityTy:
        """Get or set the draw section setting for the shaded model export."""
        return self.settings_view.draw_section

    @draw_section.setter
    def draw_section(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.draw_section = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str | None = None,
        xpixels: int | None = None,
        ypixels: int | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        num_rays: int | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        field: Field | str | int | Literal["all"] | None = None,
        ray_pattern: _TY_RAY_PATTERN_TYPE | None = None,
        fletch_rays: bool | None = None,
        delete_vignetted: bool | None = None,
        surf_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        ray_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        color_rays_by: _TY_RAYS_COLOR_BY | None = None,
        split_nsc_rays: bool | None = None,
        scatter_nsc_rays: bool | None = None,
        angular_segments: Literal[8, 16, 32, 64, 128] | None = None,
        radial_segments: Literal[8, 16, 32, 64, 128] | None = None,
        camera_elev: ConvertableToRealScalarQuantityTy | None = None,
        camera_azim: ConvertableToRealScalarQuantityTy | None = None,
        camera_roll: ConvertableToRealScalarQuantityTy | None = None,
        opacity: _TY_OPACITY_TYPE | None = None,
        brightness: ConvertableToRealScalarQuantityTy | None = None,
        draw_section: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> SeqShadedModelExportOutput:
        """Execute the sequential shaded model export tool with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        output_file : pathlib.Path | str
            The output file path for the exported shaded model image. Can be an absolute or relative path. If a string
            is provided and is "default" (case-insensitive), the output file will be set to the same name and location
            as the currently loaded optical system file, but with a .png extension.

            Default: None, such that the current value of this setting is used.

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: None, such that the current value of this setting is used.

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: None, such that the current value of this setting is used.

        start_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be included in the shaded model export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the shaded model export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        num_rays : int
            The number of rays, per field and wavelength, to use for the shaded model export.

            Default: None, such that the current value of this setting is used.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength(s) to use for the export.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, such that the current value of this setting is used.

        field : :class:`.Field` | str | int | {"all"}
            The field(s) to use for the export.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: None, such that the current value of this setting is used.

        ray_pattern : {"xy-fan", "x-fan", "y-fan", "ring", "list", "random", "grid", "solid-ring"}
            The pattern to use for the rays in the shaded model export.

            Default: None, such that the current value of this setting is used.

        fletch_rays : bool
            Whether to fletch rays in the shaded model export.

            Default: None, such that the current value of this setting is used.

        delete_vignetted : bool
            Whether to delete vignetted rays in the shaded model export.

            Default: None, such that the current value of this setting is used.

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the shaded model export.

            Default: None, such that the current value of this setting is used.

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the shaded model export.

            Default: None, such that the current value of this setting is used.

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the shaded model export.

            Default: None, such that the current value of this setting is used.

        split_nsc_rays : bool
            Whether to split non-sequential component rays in the shaded model export.

            Default: None, such that the current value of this setting is used.

        scatter_nsc_rays : bool
            Whether to scatter non-sequential component rays in the shaded model export.

            Default: None, such that the current value of this setting is used.

        angular_segments : {8, 16, 32, 64, 128}
            The number of angular segments for the shaded model export.

            Default: None, such that the current value of this setting is used.

        radial_segments : {8, 16, 32, 64, 128}
            The number of radial segments for the shaded model export.

            Default: None, such that the current value of this setting is used.

        camera_elev : :class:`pint.Quantity` | float | int | str
            The camera elevation angle in degrees for the shaded model export.

            Default: None, such that the current value of this setting is used.

        camera_azim : :class:`pint.Quantity` | float | int | str
            The camera azimuth angle in degrees for the shaded model export.

            Default: None, such that the current value of this setting is used.

        camera_roll : :class:`pint.Quantity` | float | int | str
            The camera roll angle in degrees for the shaded model export.

            Default: None, such that the current value of this setting is used.

        opacity : {"ignore", "consider", "50%"}
            The opacity setting for the shaded model export.

            Default: None, such that the current value of this setting is used.

        brightness : :class:`pint.Quantity` | float | int | str
            The brightness setting for the shaded model export.

            Default: None, such that the current value of this setting is used.

        draw_section : :class:`pint.Quantity` | float | int | str
            The draw section setting for the shaded model export.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.SeqShadedModelExportOutput`
            The output of the shaded model export execution, including metadata and utility methods for handling the
            exported image file.
        """
        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                output_file=output_file,
                xpixels=xpixels,
                ypixels=ypixels,
                start_surf=start_surf,
                end_surf=end_surf,
                num_rays=num_rays,
                wave=wave,
                field=field,
                ray_pattern=ray_pattern,
                fletch_rays=fletch_rays,
                delete_vignetted=delete_vignetted,
                surf_line_thickness=surf_line_thickness,
                ray_line_thickness=ray_line_thickness,
                color_rays_by=color_rays_by,
                split_nsc_rays=split_nsc_rays,
                scatter_nsc_rays=scatter_nsc_rays,
                angular_segments=angular_segments,
                radial_segments=radial_segments,
                camera_elev=camera_elev,
                camera_azim=camera_azim,
                camera_roll=camera_roll,
                opacity=opacity,
                brightness=brightness,
                draw_section=draw_section,
            ),
        )

        requested_out_file = self._handle_output_file_post_run()
        settings_cache = self.get_last_settings()

        stg_field: Field | Literal["all"] = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys = self.opsys.infer_as("seq")
        meta = SeqShadedModelExportExecMetadata(
            **base_meta.asdict(),
            image_file=requested_out_file,
            resolution=(settings_cache["xpixels"], settings_cache["ypixels"]),
            fields=(
                {fld.name: fld.getdata() for fld in opsys.system_data.fields}
                if stg_field == "all"
                else {stg_field.name: stg_field.getdata()}
            ),
            waves=(
                {wav.name: wav.getdata() for wav in opsys.system_data.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
        )
        return SeqShadedModelExportOutput(meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        output_file: Path | str | None = None,
        xpixels: int | None = None,
        ypixels: int | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        num_rays: int | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        field: Field | str | int | Literal["all"] | None = None,
        ray_pattern: _TY_RAY_PATTERN_TYPE | None = None,
        fletch_rays: bool | None = None,
        delete_vignetted: bool | None = None,
        surf_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        ray_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        color_rays_by: _TY_RAYS_COLOR_BY | None = None,
        split_nsc_rays: bool | None = None,
        scatter_nsc_rays: bool | None = None,
        angular_segments: Literal[8, 16, 32, 64, 128] | None = None,
        radial_segments: Literal[8, 16, 32, 64, 128] | None = None,
        camera_elev: ConvertableToRealScalarQuantityTy | None = None,
        camera_azim: ConvertableToRealScalarQuantityTy | None = None,
        camera_roll: ConvertableToRealScalarQuantityTy | None = None,
        opacity: _TY_OPACITY_TYPE | None = None,
        brightness: ConvertableToRealScalarQuantityTy | None = None,
        draw_section: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve settings for the sequential shaded model export tool.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        output_file : pathlib.Path | str
            The output file path for the exported shaded model image. Can be an absolute or relative path. If a string
            is provided and is "default" (case-insensitive), the output file will be set to the same name and location
            as the currently loaded optical system file, but with a .png extension.

            Default: None, meaning this setting will not be updated.

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: None, meaning this setting will not be updated.

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: None, meaning this setting will not be updated.

        start_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be included in the shaded model export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the shaded model export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        num_rays : int
            The number of rays, per field and wavelength, to use for the shaded model export.

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength(s) to use for the export.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        field : :class:`.Field` | str | int | {"all"}
            The field(s) to use for the export.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: None, meaning this setting will not be updated.

        ray_pattern : {"xy-fan", "x-fan", "y-fan", "ring", "list", "random", "grid", "solid-ring"}
            The pattern to use for the rays in the shaded model export.

            Default: None, meaning this setting will not be updated.

        fletch_rays : bool
            Whether to fletch rays in the shaded model export.

            Default: None, meaning this setting will not be updated.

        delete_vignetted : bool
            Whether to delete vignetted rays in the shaded model export.

            Default: None, meaning this setting will not be updated.

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the shaded model export.

            Default: None, meaning this setting will not be updated.

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the shaded model export.

            Default: None, meaning this setting will not be updated.

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the shaded model export.

            Default: None, meaning this setting will not be updated.

        split_nsc_rays : bool
            Whether to split non-sequential component rays in the shaded model export.

            Default: None, meaning this setting will not be updated.

        scatter_nsc_rays : bool
            Whether to scatter non-sequential component rays in the shaded model export.

            Default: None, meaning this setting will not be updated.

        angular_segments : {8, 16, 32, 64, 128}
            The number of angular segments for the shaded model export.

            Default: None, meaning this setting will not be updated.

        radial_segments : {8, 16, 32, 64, 128}
            The number of radial segments for the shaded model export.

            Default: None, meaning this setting will not be updated.

        camera_elev : :class:`pint.Quantity` | float | int | str
            The camera elevation angle in degrees for the shaded model export.

            Default: None, meaning this setting will not be updated.

        camera_azim : :class:`pint.Quantity` | float | int | str
            The camera azimuth angle in degrees for the shaded model export.

            Default: None, meaning this setting will not be updated.

        camera_roll : :class:`pint.Quantity` | float | int | str
            The camera roll angle in degrees for the shaded model export.

            Default: None, meaning this setting will not be updated.

        opacity : {"ignore", "consider", "50%"}
            The opacity setting for the shaded model export.

            Default: None, meaning this setting will not be updated.

        brightness : :class:`pint.Quantity` | float | int | str
            The brightness setting for the shaded model export.

            Default: None, meaning this setting will not be updated.

        draw_section : :class:`pint.Quantity` | float | int | str
            The draw section setting for the shaded model export.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                output_file=output_file,
                xpixels=xpixels,
                ypixels=ypixels,
                start_surf=start_surf,
                end_surf=end_surf,
                num_rays=num_rays,
                wave=wave,
                field=field,
                ray_pattern=ray_pattern,
                fletch_rays=fletch_rays,
                delete_vignetted=delete_vignetted,
                surf_line_thickness=surf_line_thickness,
                ray_line_thickness=ray_line_thickness,
                color_rays_by=color_rays_by,
                split_nsc_rays=split_nsc_rays,
                scatter_nsc_rays=scatter_nsc_rays,
                angular_segments=angular_segments,
                radial_segments=radial_segments,
                camera_elev=camera_elev,
                camera_azim=camera_azim,
                camera_roll=camera_roll,
                opacity=opacity,
                brightness=brightness,
                draw_section=draw_section,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        output_file: Path | str | None = None,
        xpixels: int | None = None,
        ypixels: int | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        num_rays: int | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        field: Field | str | int | Literal["all"] | None = None,
        ray_pattern: _TY_RAY_PATTERN_TYPE | None = None,
        fletch_rays: bool | None = None,
        delete_vignetted: bool | None = None,
        surf_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        ray_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        color_rays_by: _TY_RAYS_COLOR_BY | None = None,
        split_nsc_rays: bool | None = None,
        scatter_nsc_rays: bool | None = None,
        angular_segments: Literal[8, 16, 32, 64, 128] | None = None,
        radial_segments: Literal[8, 16, 32, 64, 128] | None = None,
        camera_elev: ConvertableToRealScalarQuantityTy | None = None,
        camera_azim: ConvertableToRealScalarQuantityTy | None = None,
        camera_roll: ConvertableToRealScalarQuantityTy | None = None,
        opacity: _TY_OPACITY_TYPE | None = None,
        brightness: ConvertableToRealScalarQuantityTy | None = None,
        draw_section: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> Generator[SettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        output_file : pathlib.Path | str
            The output file path for the exported shaded model image. Can be an absolute or relative path. If a string
            is provided and is "default" (case-insensitive), the output file will be set to the same name and location
            as the currently loaded optical system file, but with a .png extension.

            Default: None, meaning this setting will not be updated.

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: None, meaning this setting will not be updated.

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: None, meaning this setting will not be updated.

        start_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be included in the shaded model export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the shaded model export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        num_rays : int
            The number of rays, per field and wavelength, to use for the shaded model export.

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength(s) to use for the export.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        field : :class:`.Field` | str | int | {"all"}
            The field(s) to use for the export.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: None, meaning this setting will not be updated.

        ray_pattern : {"xy-fan", "x-fan", "y-fan", "ring", "list", "random", "grid", "solid-ring"}
            The pattern to use for the rays in the shaded model export.

            Default: None, meaning this setting will not be updated.

        fletch_rays : bool
            Whether to fletch rays in the shaded model export.

            Default: None, meaning this setting will not be updated.

        delete_vignetted : bool
            Whether to delete vignetted rays in the shaded model export.

            Default: None, meaning this setting will not be updated.

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the shaded model export.

            Default: None, meaning this setting will not be updated.

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the shaded model export.

            Default: None, meaning this setting will not be updated.

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the shaded model export.

            Default: None, meaning this setting will not be updated.

        split_nsc_rays : bool
            Whether to split non-sequential component rays in the shaded model export.

            Default: None, meaning this setting will not be updated.

        scatter_nsc_rays : bool
            Whether to scatter non-sequential component rays in the shaded model export.

            Default: None, meaning this setting will not be updated.

        angular_segments : {8, 16, 32, 64, 128}
            The number of angular segments for the shaded model export.

            Default: None, meaning this setting will not be updated.

        radial_segments : {8, 16, 32, 64, 128}
            The number of radial segments for the shaded model export.

            Default: None, meaning this setting will not be updated.

        camera_elev : :class:`pint.Quantity` | float | int | str
            The camera elevation angle in degrees for the shaded model export.

            Default: None, meaning this setting will not be updated.

        camera_azim : :class:`pint.Quantity` | float | int | str
            The camera azimuth angle in degrees for the shaded model export.

            Default: None, meaning this setting will not be updated.

        camera_roll : :class:`pint.Quantity` | float | int | str
            The camera roll angle in degrees for the shaded model export.

            Default: None, meaning this setting will not be updated.

        opacity : {"ignore", "consider", "50%"}
            The opacity setting for the shaded model export.

            Default: None, meaning this setting will not be updated.

        brightness : :class:`pint.Quantity` | float | int | str
            The brightness setting for the shaded model export.

            Default: None, meaning this setting will not be updated.

        draw_section : :class:`pint.Quantity` | float | int | str
            The draw section setting for the shaded model export.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        :class:`.SettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                output_file=output_file,
                xpixels=xpixels,
                ypixels=ypixels,
                start_surf=start_surf,
                end_surf=end_surf,
                num_rays=num_rays,
                wave=wave,
                field=field,
                ray_pattern=ray_pattern,
                fletch_rays=fletch_rays,
                delete_vignetted=delete_vignetted,
                surf_line_thickness=surf_line_thickness,
                ray_line_thickness=ray_line_thickness,
                color_rays_by=color_rays_by,
                split_nsc_rays=split_nsc_rays,
                scatter_nsc_rays=scatter_nsc_rays,
                angular_segments=angular_segments,
                radial_segments=radial_segments,
                camera_elev=camera_elev,
                camera_azim=camera_azim,
                camera_roll=camera_roll,
                opacity=opacity,
                brightness=brightness,
                draw_section=draw_section,
            ),
        ) as settings_view:
            yield settings_view
