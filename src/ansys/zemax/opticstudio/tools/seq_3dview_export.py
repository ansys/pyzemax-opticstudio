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

"""Sequential 3D layout export tool related classes."""

from contextlib import contextmanager
import logging
from pathlib import Path
from typing import Iterable, Literal

from .._setting_info import _SettingInfo
from ..enums.tools import ToolType
from ..results.outputs.tools.seq_layout_export import (
    Seq3DViewExportExecMetadata,
    Seq3DViewExportOutput,
)
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import SettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy
from ..utilities.misc import filter_none_to_dict
from .layout_export_common import _TY_LINE_THICK_TYPE
from .seq_layout_export_common import (
    _TY_RAY_PATTERN_TYPE,
    _TY_RAYS_COLOR_BY,
    Seq3DModelExportToolBase,
)

logger = logging.getLogger(__name__)


def _validate_draw_real_pupil(value, opsys, *_):
    if not value:
        return "Pupils_Off"

    if not opsys.system_data.ray_aiming.is_enabled:
        raise ValueError("Cannot draw real pupils when ray aiming is disabled in the system.")

    if value is True:
        value = 4  # default sampling
    v = int(value)
    if v not in (4, 8, 16, 32):
        raise ValueError("Invalid value for real pupil sampling. Valid values are: False, 4, 8, 16, 32.")

    return f"Pupils_{v}"


def _convert_draw_real_pupil(value, *_):
    if value == "Pupils_Off":
        return False
    return int(value.split("_")[1])


class Seq3DViewExportTool(Seq3DModelExportToolBase):
    """A sequential 3D view export tool."""

    _setting_metadata = {
        **Seq3DModelExportToolBase._setting_metadata,
        "hide_faces": _SettingInfo("HideLensFaces"),
        "hide_edges": _SettingInfo("HideLensEdges"),
        "hide_xbars": _SettingInfo("HideXBars"),
        "draw_paraxial_pupils": _SettingInfo("DrawParaxialPupils"),
        "draw_real_entrance_pupils": _SettingInfo(
            "DrawRealEntrancePupils", validator=_validate_draw_real_pupil, converter=_convert_draw_real_pupil
        ),
        "draw_real_exit_pupils": _SettingInfo(
            "DrawRealExitPupils", validator=_validate_draw_real_pupil, converter=_convert_draw_real_pupil
        ),
    }

    def __init__(self, opsys=None):
        """Construct the tool."""
        super().__init__(ToolType.Seq3DViewerExport, opsys=opsys)

    @property
    def hide_faces(self) -> bool:
        """Whether lens faces are hidden in the 3D view export."""
        return self.settings_view.hide_faces

    @hide_faces.setter
    def hide_faces(self, value: bool):
        self.settings_view.hide_faces = value

    @property
    def hide_edges(self) -> bool:
        """Whether lens edges are hidden in the 3D view export."""
        return self.settings_view.hide_edges

    @hide_edges.setter
    def hide_edges(self, value: bool):
        self.settings_view.hide_edges = value

    @property
    def hide_xbars(self) -> bool:
        """Whether x-bars are hidden in the 3D view export."""
        return self.settings_view.hide_xbars

    @hide_xbars.setter
    def hide_xbars(self, value: bool):
        self.settings_view.hide_xbars = value

    @property
    def draw_paraxial_pupils(self) -> bool:
        """Whether paraxial pupils are drawn in the 3D view export."""
        return self.settings_view.draw_paraxial_pupils

    @draw_paraxial_pupils.setter
    def draw_paraxial_pupils(self, value: bool):
        self.settings_view.draw_paraxial_pupils = value

    @property
    def draw_real_entrance_pupils(self) -> Literal[False] | Literal[4, 8, 16, 32]:
        """Whether real entrance pupils are drawn in the 3D view export, and if so, how they are sampled."""
        return self.settings_view.draw_real_entrance_pupils

    @draw_real_entrance_pupils.setter
    def draw_real_entrance_pupils(self, value: bool | Literal[4, 8, 16, 32]):
        self.settings_view.draw_real_entrance_pupils = value

    @property
    def draw_real_exit_pupils(self) -> Literal[False] | Literal[4, 8, 16, 32]:
        """Whether real exit pupils are drawn in the 3D view export, and if so, how they are sampled."""
        return self.settings_view.draw_real_exit_pupils

    @draw_real_exit_pupils.setter
    def draw_real_exit_pupils(self, value: bool | Literal[4, 8, 16, 32]):
        self.settings_view.draw_real_exit_pupils = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str | None = None,
        xpixels: int | None = None,
        ypixels: int | None = None,
        start_surf: Surface | int | str | None = None,
        end_surf: Surface | int | str | None = None,
        num_rays: int | None = None,
        wave: Wavelength | int | str | Literal["all"] | None = None,
        field: Field | int | str | Literal["all"] | None = None,
        ray_pattern: _TY_RAY_PATTERN_TYPE | None = None,
        hide_faces: bool | None = None,
        hide_edges: bool | None = None,
        hide_xbars: bool | None = None,
        draw_paraxial_pupils: bool | None = None,
        draw_real_entrance_pupils: bool | Literal[4, 8, 16, 32] | None = None,
        draw_real_exit_pupils: bool | Literal[4, 8, 16, 32] | None = None,
        fletch_rays: bool | None = None,
        delete_vignetted: bool | None = None,
        surf_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        ray_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        color_rays_by: _TY_RAYS_COLOR_BY | None = None,
        split_nsc_rays: bool | None = None,
        scatter_nsc_rays: bool | None = None,
        camera_elev: ConvertableToRealScalarQuantityTy | None = None,
        camera_azim: ConvertableToRealScalarQuantityTy | None = None,
        camera_roll: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> Seq3DViewExportOutput:
        """Execute the sequential 3D view export tool with the specified settings.

        Parameters
        ----------
        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        output_file : Path | str
            The output file path for the exported 3D layout image. Can be an absolute or relative path. If a string
            is provided and is "default" (case-insensitive), the output file will be set to the same name and location
            as the currently loaded optical system file, but with a .png extension.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.output_file`
            is used.

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.xpixels` is used.

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.ypixels` is used.

        start_surf : :class:`.Surface` | int | str
            The starting surface for the 3D view export. Can be given as a surface object, surface number,
            or surface name.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.start_surf`
            is used.

        end_surf : :class:`.Surface` | int | str
            The ending surface for the 3D view export. Can be given as a surface object, surface number,
            or surface name.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.end_surf`
            is used.

        num_rays : int
            The number of rays, per field and wavelength, to use for the 3D view export.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.num_rays`
            is used.

        wave : :class:`.Wavelength` | int | str | Literal["all"]
            The wavelength to use for the 3D view export. Can be given as a wavelength object, wavelength number,
            or wavelength name. If "all" (case-insensitive) is given, rays for all wavelengths will be included.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.wave`
            is used.

        field : :class:`.Field` | int | str | Literal["all"]
            The field to use for the 3D view export. Can be given as a field object, field number, or field name.
            If "all" (case-insensitive) is given, rays for all fields will be included.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.field`
            is used.

        ray_pattern : {"xy-fan", "x-fan", "y-fan", "ring", "list", "random", "grid", "solid-ring"}
            The pattern to use for the rays in the 3D view export.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.ray_pattern`
            is used.

        hide_faces : bool
            Whether lens faces are hidden in the 3D view export.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.hide_faces`
            is used.

        hide_edges : bool
            Whether lens edges are hidden in the 3D view export.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.hide_edges`
            is used.

        hide_xbars : bool
            Whether x-bars are hidden in the 3D view export.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.hide_xbars`
            is used.

        draw_paraxial_pupils : bool
            Whether paraxial pupils are drawn in the 3D view export.

            Default: None, such that the current value as given by
            :attr:`.Seq3DViewExportTool.draw_paraxial_pupils` is used.

        draw_real_entrance_pupils : bool | Literal[4, 8, 16, 32]
            Whether real entrance pupils are drawn in the 3D view export, and if so, how they are sampled.

            Default: None, such that the current value as given by
            :attr:`.Seq3DViewExportTool.draw_real_entrance_pupils` is used.

        draw_real_exit_pupils : bool | Literal[4, 8, 16, 32]
            Whether real exit pupils are drawn in the 3D view export, and if so, how they are sampled.

            Default: None, such that the current value as given by
            :attr:`.Seq3DViewExportTool.draw_real_exit_pupils` is used.

        fletch_rays : bool
            Whether to fletch rays in the 3D view export.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.fletch_rays`
            is used.

        delete_vignetted : bool
            Whether to delete vignetted rays in the 3D view export.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.delete_vignetted`
            is used.

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the 3D view export.

            Default: None, such that the current value as given by
            :attr:`.Seq3DViewExportTool.surf_line_thickness` is used.

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the 3D view export.

            Default: None, such that the current value as given by
            :attr:`.Seq3DViewExportTool.ray_line_thickness` is used.

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the 3D view export.

            Default: None, such that the current value as given by
            :attr:`.Seq3DViewExportTool.color_rays_by` is used.

        split_nsc_rays : bool
            Whether to split non-sequential component rays in the 3D view export.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.split_nsc_rays`
            is used.

        scatter_nsc_rays : bool
            Whether to scatter non-sequential component rays in the 3D view export.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.scatter_nsc_rays`
            is used.

        camera_elev : float | int | :class:`pint.Quantity`
            The camera elevation angle in degrees for the 3D view export.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.camera_elev`
            is used.

        camera_azim : float | int | :class:`pint.Quantity`
            The camera azimuth angle in degrees for the 3D view export.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.camera_azim`
            is used.

        camera_roll : float | int | :class:`pint.Quantity`
            The camera roll angle in degrees for the 3D view export.

            Default: None, such that the current value as given by :attr:`.Seq3DViewExportTool.camera_roll`
            is used.

        Returns
        -------
        out : :class:`.Seq3DViewExportOutput`
            The output of the 3D layout export execution, including metadata and utility methods for handling the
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
                hide_faces=hide_faces,
                hide_edges=hide_edges,
                hide_xbars=hide_xbars,
                draw_paraxial_pupils=draw_paraxial_pupils,
                draw_real_entrance_pupils=draw_real_entrance_pupils,
                draw_real_exit_pupils=draw_real_exit_pupils,
                fletch_rays=fletch_rays,
                delete_vignetted=delete_vignetted,
                surf_line_thickness=surf_line_thickness,
                ray_line_thickness=ray_line_thickness,
                color_rays_by=color_rays_by,
                split_nsc_rays=split_nsc_rays,
                scatter_nsc_rays=scatter_nsc_rays,
                camera_elev=camera_elev,
                camera_azim=camera_azim,
                camera_roll=camera_roll,
            ),
        )

        requested_out_file = self._handle_output_file_post_run()
        settings_cache = self.get_last_settings()

        stg_field: Field | Literal["all"] = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys = self.opsys.infer_as("seq")
        meta = Seq3DViewExportExecMetadata(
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
        return Seq3DViewExportOutput(meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        output_file: Path | str | None = None,
        xpixels: int | None = None,
        ypixels: int | None = None,
        start_surf: Surface | int | str | None = None,
        end_surf: Surface | int | str | None = None,
        num_rays: int | None = None,
        wave: Wavelength | int | str | Literal["all"] | None = None,
        field: Field | int | str | Literal["all"] | None = None,
        ray_pattern: _TY_RAY_PATTERN_TYPE | None = None,
        hide_faces: bool | None = None,
        hide_edges: bool | None = None,
        hide_xbars: bool | None = None,
        draw_paraxial_pupils: bool | None = None,
        draw_real_entrance_pupils: bool | Literal[4, 8, 16, 32] | None = None,
        draw_real_exit_pupils: bool | Literal[4, 8, 16, 32] | None = None,
        fletch_rays: bool | None = None,
        delete_vignetted: bool | None = None,
        surf_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        ray_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        color_rays_by: _TY_RAYS_COLOR_BY | None = None,
        split_nsc_rays: bool | None = None,
        scatter_nsc_rays: bool | None = None,
        camera_elev: ConvertableToRealScalarQuantityTy | None = None,
        camera_azim: ConvertableToRealScalarQuantityTy | None = None,
        camera_roll: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve settings for the sequential 3D view export tool.

        Parameters
        ----------
        lock : bool | str | Iterable[str], optional
            See :meth:`.Task.temp_settings`.

        output_file : Path | str
            The output file path for the exported 3D view image. Can be an absolute or relative path. If a string
            is provided and is "default" (case-insensitive), the output file will be set to the same name and location
            as the currently loaded optical system file, but with a .png extension.

            Default: None, meaning this setting will not be updated.

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: None, meaning this setting will not be updated.

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: None, meaning this setting will not be updated.

        start_surf : :class:`.Surface` | int | str
            The starting surface for the 3D view export. Can be given as a surface object, surface number,
            or surface name.

            Default: None, meaning this setting will not be updated.

        end_surf : :class:`.Surface` | int | str
            The ending surface for the 3D view export. Can be given as a surface object, surface number,
            or surface name.

            Default: None, meaning this setting will not be updated.

        num_rays : int
            The number of rays, per field and wavelength, to use for the 3D view export.

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | int | str | Literal["all"]
            The wavelength to use for the 3D view export. Can be given as a wavelength object, wavelength number,
            or wavelength name. If "all" (case-insensitive) is given, rays for all wavelengths will be included.

            Default: None, meaning this setting will not be updated.

        field : :class:`.Field` | int | str | Literal["all"]
            The field to use for the 3D view export. Can be given as a field object, field number, or field name.
            If "all" (case-insensitive) is given, rays for all fields will be included.

            Default: None, meaning this setting will not be updated.

        ray_pattern : {"xy-fan", "x-fan", "y-fan", "ring", "list", "random", "grid", "solid-ring"}
            The pattern to use for the rays in the 3D view export.

            Default: None, meaning this setting will not be updated.

        hide_faces : bool
            Whether lens faces are hidden in the 3D view export.

            Default: None, meaning this setting will not be updated.

        hide_edges : bool
            Whether lens edges are hidden in the 3D view export.

            Default: None, meaning this setting will not be updated.

        hide_xbars : bool
            Whether x-bars are hidden in the 3D view export.

            Default: None, meaning this setting will not be updated.

        draw_paraxial_pupils : bool
            Whether paraxial pupils are drawn in the 3D view export.

            Default: None, meaning this setting will not be updated.

        draw_real_entrance_pupils : bool | Literal[4, 8, 16, 32]
            Whether real entrance pupils are drawn in the 3D view export, and if so, how they are sampled.

            Default: None, meaning this setting will not be updated.

        draw_real_exit_pupils : bool | Literal[4, 8, 16, 32]
            Whether real exit pupils are drawn in the 3D view export, and if so, how they are sampled.

            Default: None, meaning this setting will not be updated.

        fletch_rays : bool
            Whether to fletch rays in the 3D view export.

            Default: None, meaning this setting will not be updated.

        delete_vignetted : bool
            Whether to delete vignetted rays in the 3D view export.

            Default: None, meaning this setting will not be updated.

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the 3D view export.

            Default: None, meaning this setting will not be updated.

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the 3D view export.

            Default: None, meaning this setting will not be updated.

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the 3D view export.

            Default: None, meaning this setting will not be updated.

        split_nsc_rays : bool
            Whether to split non-sequential component rays in the 3D view export.

            Default: None, meaning this setting will not be updated.

        scatter_nsc_rays : bool
            Whether to scatter non-sequential component rays in the 3D view export.

            Default: None, meaning this setting will not be updated.

        camera_elev : float | int | :class:`pint.Quantity`
            The camera elevation angle in degrees for the 3D view export.

            Default: None, meaning this setting will not be updated.

        camera_azim : float | int | :class:`pint.Quantity`
            The camera azimuth angle in degrees for the 3D view export.

            Default: None, meaning this setting will not be updated.

        camera_roll : float | int | :class:`pint.Quantity`
            The camera roll angle in degrees for the 3D view export.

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
                hide_faces=hide_faces,
                hide_edges=hide_edges,
                hide_xbars=hide_xbars,
                draw_paraxial_pupils=draw_paraxial_pupils,
                draw_real_entrance_pupils=draw_real_entrance_pupils,
                draw_real_exit_pupils=draw_real_exit_pupils,
                fletch_rays=fletch_rays,
                delete_vignetted=delete_vignetted,
                surf_line_thickness=surf_line_thickness,
                ray_line_thickness=ray_line_thickness,
                color_rays_by=color_rays_by,
                split_nsc_rays=split_nsc_rays,
                scatter_nsc_rays=scatter_nsc_rays,
                camera_elev=camera_elev,
                camera_azim=camera_azim,
                camera_roll=camera_roll,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        output_file: Path | str | None = None,
        xpixels: int | None = None,
        ypixels: int | None = None,
        start_surf: Surface | int | str | None = None,
        end_surf: Surface | int | str | None = None,
        num_rays: int | None = None,
        wave: Wavelength | int | str | Literal["all"] | None = None,
        field: Field | int | str | Literal["all"] | None = None,
        ray_pattern: _TY_RAY_PATTERN_TYPE | None = None,
        hide_faces: bool | None = None,
        hide_edges: bool | None = None,
        hide_xbars: bool | None = None,
        draw_paraxial_pupils: bool | None = None,
        draw_real_entrance_pupils: bool | Literal[4, 8, 16, 32] | None = None,
        draw_real_exit_pupils: bool | Literal[4, 8, 16, 32] | None = None,
        fletch_rays: bool | None = None,
        delete_vignetted: bool | None = None,
        surf_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        ray_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        color_rays_by: _TY_RAYS_COLOR_BY | None = None,
        split_nsc_rays: bool | None = None,
        scatter_nsc_rays: bool | None = None,
        camera_elev: ConvertableToRealScalarQuantityTy | None = None,
        camera_azim: ConvertableToRealScalarQuantityTy | None = None,
        camera_roll: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str], optional
            See :meth:`.Task.temp_settings`.

        output_file : Path | str
            The output file path for the exported 3D view image. Can be an absolute or relative path. If a string
            is provided and is "default" (case-insensitive), the output file will be set to the same name and location
            as the currently loaded optical system file, but with a .png extension.

            Default: None, meaning this setting will not be updated.

        xpixels : int
            The number of pixels in the x-direction for the exported 3D view image.

            Default: None, meaning this setting will not be updated.

        ypixels : int
            The number of pixels in the y-direction for the exported 3D view image.

            Default: None, meaning this setting will not be updated.

        start_surf : :class:`.Surface` | int | str
            The starting surface for the 3D view export. Can be given as a surface object, surface number,
            or surface name.

            Default: None, meaning this setting will not be updated.

        end_surf : :class:`.Surface` | int | str
            The ending surface for the 3D view export. Can be given as a surface object, surface number,
            or surface name.

            Default: None, meaning this setting will not be updated.

        num_rays : int
            The number of rays, per field and wavelength, to use for the 3D view export.

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | int | str | Literal["all"]
            The wavelength to use for the 3D view export. Can be given as a wavelength object, wavelength number,
            or wavelength name. If "all" (case-insensitive) is given, rays for all wavelengths will be included.

            Default: None, meaning this setting will not be updated.

        field : :class:`.Field` | int | str | Literal["all"]
            The field to use for the 3D view export. Can be given as a field object, field number, or field name.
            If "all" (case-insensitive) is given, rays for all fields will be included.

            Default: None, meaning this setting will not be updated.

        ray_pattern : {"xy-fan", "x-fan", "y-fan", "ring", "list", "random", "grid", "solid-ring"}
            The pattern to use for the rays in the 3D view export.

            Default: None, meaning this setting will not be updated.

        hide_faces : bool
            Whether lens faces are hidden in the 3D view export.

            Default: None, meaning this setting will not be updated.

        hide_edges : bool
            Whether lens edges are hidden in the 3D view export.

            Default: None, meaning this setting will not be updated.

        hide_xbars : bool
            Whether x-bars are hidden in the 3D view export.

            Default: None, meaning this setting will not be updated.

        draw_paraxial_pupils : bool
            Whether paraxial pupils are drawn in the 3D view export.

            Default: None, meaning this setting will not be updated.

        draw_real_entrance_pupils : bool | Literal[4, 8, 16, 32]
            Whether real entrance pupils are drawn in the 3D view export, and if so, how they are sampled.

            Default: None, meaning this setting will not be updated.

        draw_real_exit_pupils : bool | Literal[4, 8, 16, 32]
            Whether real exit pupils are drawn in the 3D view export, and if so, how they are sampled.

            Default: None, meaning this setting will not be updated.

        fletch_rays : bool
            Whether to fletch rays in the 3D view export.

            Default: None, meaning this setting will not be updated.

        delete_vignetted : bool
            Whether to delete vignetted rays in the 3D view export.

            Default: None, meaning this setting will not be updated.

        only_marginal_chief : bool
            Whether to include only marginal and chief rays in the 3D view export.

            Default: None, meaning this setting will not be updated.

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the 3D view export.

            Default: None, meaning this setting will not be updated.

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the 3D view export.

            Default: None, meaning this setting will not be updated.

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the 3D view export.

            Default: None, meaning this setting will not be updated.

        split_nsc_rays : bool
            Whether to split non-sequential component rays in the 3D view export.

            Default: None, meaning this setting will not be updated.

        scatter_nsc_rays : bool
            Whether to scatter non-sequential component rays in the 3D view export.

            Default: None, meaning this setting will not be updated.

        camera_elev : float | int | :class:`pint.Quantity`
            The camera elevation angle in degrees for the 3D view export.

            Default: None, meaning this setting will not be updated.

        camera_azim : float | int | :class:`pint.Quantity`
            The camera azimuth angle in degrees for the 3D view export.

            Default: None, meaning this setting will not be updated.

        camera_roll : float | int | :class:`pint.Quantity`
            The camera roll angle in degrees for the 3D view export.

            Default: None, meaning this setting will not be updated.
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
                hide_faces=hide_faces,
                hide_edges=hide_edges,
                hide_xbars=hide_xbars,
                draw_paraxial_pupils=draw_paraxial_pupils,
                draw_real_entrance_pupils=draw_real_entrance_pupils,
                draw_real_exit_pupils=draw_real_exit_pupils,
                fletch_rays=fletch_rays,
                delete_vignetted=delete_vignetted,
                surf_line_thickness=surf_line_thickness,
                ray_line_thickness=ray_line_thickness,
                color_rays_by=color_rays_by,
                split_nsc_rays=split_nsc_rays,
                scatter_nsc_rays=scatter_nsc_rays,
                camera_elev=camera_elev,
                camera_azim=camera_azim,
                camera_roll=camera_roll,
            ),
        ) as settings_view:
            yield settings_view
