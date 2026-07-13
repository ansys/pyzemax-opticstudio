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

"""Non-sequential 3D layout export tool related classes."""

from contextlib import contextmanager
import logging
from pathlib import Path
from typing import Iterable

from ..enums.tools import ToolType
from ..results.outputs.tools.nsc_layout_export import (
    Nsc3DViewExportExecMetadata,
    Nsc3DViewExportOutput,
)
from ..task import SettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy
from ..utilities.misc import filter_none_to_dict
from .layout_export_common import _TY_LINE_THICK_TYPE
from .nsc_layout_export_common import _TY_NSC_RAYS_COLOR_BY, NscLayoutExportToolBase

logger = logging.getLogger(__name__)


class Nsc3DViewExportTool(NscLayoutExportToolBase):
    """A non-sequential 3D view export tool."""

    def __init__(self, opsys=None):
        """Construct the tool."""
        super().__init__(ToolType.Nsc3DViewerExport, opsys=opsys)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str | None = None,
        xpixels: int | None = None,
        ypixels: int | None = None,
        zrd_file: Path | str | None = None,
        ray_filter: str | None = None,
        use_polarization: bool | None = None,
        fletch_rays: bool | None = None,
        surf_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        ray_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        color_rays_by: _TY_NSC_RAYS_COLOR_BY | None = None,
        split_nsc_rays: bool | None = None,
        scatter_nsc_rays: bool | None = None,
        camera_elev: ConvertableToRealScalarQuantityTy | None = None,
        camera_azim: ConvertableToRealScalarQuantityTy | None = None,
        camera_roll: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> Nsc3DViewExportOutput:
        """Execute the non-sequential 3D view export tool with the specified settings.

        Parameters
        ----------
        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        output_file : Path | str
            The output file path for the exported 3D view image. Can be an absolute or relative path. If a string
            is provided and is "default" (case-insensitive), the output file will be set to the same name and location
            as the currently loaded optical system file, but with a .png extension.

            Default: None, such that the current value as given by :attr:`.Nsc3DViewExportTool.output_file`
            is used.

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: None, such that the current value as given by :attr:`.Nsc3DViewExportTool.xpixels` is used.

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: None, such that the current value as given by :attr:`.Nsc3DViewExportTool.ypixels` is used.

        zrd_file : Path | str
            The ZRD file to use for the 3D view export.

            Default: None, such that the current value as given by :attr:`.Nsc3DViewExportTool.zrd_file` is used.

        ray_filter : str
            The setting for the ray filter in the 3D view export.

            Default: None, such that the current value as given by :attr:`.Nsc3DViewExportTool.ray_filter` is used.

        use_polarization : bool
            Whether to use polarization in the 3D view export.

            Default: None, such that the current value as given by :attr:`.Nsc3DViewExportTool.use_polarization`
            is used.

        fletch_rays : bool
            Whether to fletch rays in the 3D view export.

            Default: None, such that the current value as given by :attr:`.Nsc3DViewExportTool.fletch_rays`
            is used.

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the 3D view export.

            Default: None, such that the current value as given by
            :attr:`.Nsc3DViewExportTool.surf_line_thickness` is used.

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the 3D view export.

            Default: None, such that the current value as given by
            :attr:`.Nsc3DViewExportTool.ray_line_thickness` is used.

        color_rays_by : {"source", "wave number", "wavelength", "segment"}
            The setting for coloring rays by source, wave number, wavelength, or segment in the 3D view export.

            Default: None, such that the current value as given by
            :attr:`.Nsc3DViewExportTool.color_rays_by` is used.

        split_nsc_rays : bool
            Whether to split non-sequential component rays in the 3D view export.

            Default: None, such that the current value as given by :attr:`.Nsc3DViewExportTool.split_nsc_rays`
            is used.

        scatter_nsc_rays : bool
            Whether to scatter non-sequential component rays in the 3D view export.

            Default: None, such that the current value as given by :attr:`.Nsc3DViewExportTool.scatter_nsc_rays`
            is used.

        camera_elev : float | int | :class:`pint.Quantity`
            The camera elevation angle in degrees for the 3D view export.

            Default: None, such that the current value as given by :attr:`.Nsc3DViewExportTool.camera_elev`
            is used.

        camera_azim : float | int | :class:`pint.Quantity`
            The camera azimuth angle in degrees for the 3D view export.

            Default: None, such that the current value as given by :attr:`.Nsc3DViewExportTool.camera_azim`
            is used.

        camera_roll : float | int | :class:`pint.Quantity`
            The camera roll angle in degrees for the 3D view export.

            Default: None, such that the current value as given by :attr:`.Nsc3DViewExportTool.camera_roll`
            is used.

        Returns
        -------
        out : :class:`.Nsc3DViewExportOutput`
            The output of the 3D layout export execution, including metadata and utility methods for handling the
            exported image file.
        """
        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                output_file=output_file,
                xpixels=xpixels,
                ypixels=ypixels,
                zrd_file=zrd_file,
                ray_filter=ray_filter,
                use_polarization=use_polarization,
                fletch_rays=fletch_rays,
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

        meta = Nsc3DViewExportExecMetadata(
            **base_meta.asdict(),
            image_file=requested_out_file,
            resolution=(settings_cache["xpixels"], settings_cache["ypixels"]),
            zrd_file=settings_cache["zrd_file"],
            ray_filter=settings_cache["ray_filter"],
        )
        return Nsc3DViewExportOutput(meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        output_file: Path | str | None = None,
        xpixels: int | None = None,
        ypixels: int | None = None,
        zrd_file: Path | str | None = None,
        ray_filter: str | None = None,
        use_polarization: bool | None = None,
        fletch_rays: bool | None = None,
        surf_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        ray_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        color_rays_by: _TY_NSC_RAYS_COLOR_BY | None = None,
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
            The output file path for the exported cross section image. Can be an absolute or relative path. If a string
            is provided and is "default" (case-insensitive), the output file will be set to the same name and location
            as the currently loaded optical system file, but with a .png extension.

            Default: None, meaning this setting will not be updated.

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: None, meaning this setting will not be updated.

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: None, meaning this setting will not be updated.

        zrd_file : Path | str
            The ZRD file to use for the 3D view export.

            Default: None, meaning this setting will not be updated.

        ray_filter : str
            The setting for the ray filter in the 3D view export.

            Default: None, meaning this setting will not be updated.

        use_polarization : bool
            Whether to use polarization in the 3D view export.

            Default: None, meaning this setting will not be updated.

        fletch_rays : bool
            Whether to fletch rays in the cross section export.

            Default: None, meaning this setting will not be updated.

        delete_vignetted : bool
            Whether to delete vignetted rays in the cross section export.

            Default: None, meaning this setting will not be updated.

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the cross section export.

            Default: None, meaning this setting will not be updated.

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the cross section export.

            Default: None, meaning this setting will not be updated.

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the cross section export.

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
                zrd_file=zrd_file,
                ray_filter=ray_filter,
                use_polarization=use_polarization,
                fletch_rays=fletch_rays,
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
        zrd_file: Path | str | None = None,
        ray_filter: str | None = None,
        use_polarization: bool | None = None,
        fletch_rays: bool | None = None,
        surf_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        ray_line_thickness: _TY_LINE_THICK_TYPE | None = None,
        color_rays_by: _TY_NSC_RAYS_COLOR_BY | None = None,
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
            The output file path for the exported cross section image. Can be an absolute or relative path. If a string
            is provided and is "default" (case-insensitive), the output file will be set to the same name and location
            as the currently loaded optical system file, but with a .png extension.

            Default: None, meaning this setting will not be updated.

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: None, meaning this setting will not be updated.

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: None, meaning this setting will not be updated.

        zrd_file : Path | str
            The ZRD file to use for the 3D view export.

            Default: None, meaning this setting will not be updated.

        ray_filter : str
            The setting for the ray filter in the 3D view export.

            Default: None, meaning this setting will not be updated.

        use_polarization : bool
            Whether to use polarization in the 3D view export.

            Default: None, meaning this setting will not be updated.

        fletch_rays : bool
            Whether to fletch rays in the cross section export.

            Default: None, meaning this setting will not be updated.

        delete_vignetted : bool
            Whether to delete vignetted rays in the cross section export.

            Default: None, meaning this setting will not be updated.

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the cross section export.

            Default: None, meaning this setting will not be updated.

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the cross section export.

            Default: None, meaning this setting will not be updated.

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the cross section export.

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
                zrd_file=zrd_file,
                ray_filter=ray_filter,
                use_polarization=use_polarization,
                fletch_rays=fletch_rays,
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
