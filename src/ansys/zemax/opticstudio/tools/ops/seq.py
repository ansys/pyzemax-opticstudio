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

"""Sequential tool launchers and executors."""

from functools import reduce
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Literal, overload

from ...env import temp_log_level
from ...opsys import SeqSystem
from ...parameter.radius import SeqRadiusOfCurvParameter
from ...parameter.thickness import ThicknessParameter
from ...results.outputs.tools.seq_ray_trace import FullSequentialRayPathResults
from ...surfaces import Surface
from ...sysdata.field import Field
from ...sysdata.wavelength import Wavelength
from ...utilities._type_aliases import (
    ComplexMaybeArrayTy,
    ConvertableToRealScalarQuantityTy,
    RealFlexTy,
    RealMaybeArrayTy,
)
from ...utilities.misc import timed_op
from ...utilities.refs import resolve_opsys
from ..convert_to_nsc import _TY_HIGH_FIDELITY_RESOLUTION, ConvertToNSCTool
from ..export_to_speos_lens_system import (
    _TY_SAMPLE_SIZE,
    _TY_SENSOR_SIZE,
    ExportToSpeosLensSystemTool,
)
from ..layout_export_common import _TY_LINE_THICK_TYPE
from ..seq_3dview_export import Seq3DViewExportTool
from ..seq_layout_export_common import _TY_RAY_PATTERN_TYPE
from ..seq_quick_adjust import (
    SeqQuickAdjustTool,
)
from ..seq_quick_adjust import _TY_CRITERION_TYPE as _TY_QA_CRITERION_TYPE
from ..seq_quick_focus import (
    SeqQuickFocusTool,
)
from ..seq_quick_focus import _TY_CRITERION_TYPE as _TY_QF_CRITERION_TYPE
from ..seq_ray_trace import (
    BatchRayInterceptDataBasic,
    BatchRayInterceptDataPolarized,
    BatchRayTraceDirectPolarized,
    BatchRayTraceDirectUnpolarized,
    BatchRayTracePupilPolarized,
    BatchRayTracePupilUnpolarized,
    BatchRayTraceResults,
)
from ..seq_shaded_model_export import _TY_OPACITY_TYPE, SeqShadedModelExportTool
from ..seq_xsection_export import SeqCrossSectionExportTool
from .base import SystemTools, Tools

if TYPE_CHECKING:
    from ..convert_to_nsc import ConvertToNscOutput
    from ..export_to_speos_lens_system import ExportToSpeosLensSystemOutput
    from ..seq_3dview_export import Seq3DViewExportOutput
    from ..seq_quick_adjust import SeqQuickAdjustOutput
    from ..seq_quick_focus import SeqQuickFocusOutput
    from ..seq_shaded_model_export import SeqShadedModelExportOutput
    from ..seq_xsection_export import SeqCrossSectionExportOutput

logger = logging.getLogger(__name__)


class SeqTools(Tools):
    """An interface through which to open and run sequential mode tools on any open system."""

    @staticmethod
    def open_cross_section_export(opsys: SeqSystem | str | None = None) -> SeqCrossSectionExportTool:
        """Open a new sequential cross-section export tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.SeqCrossSectionExportTool`
            The newly instantiated sequential cross-section export tool object.
        """
        return SeqCrossSectionExportTool(opsys)

    @classmethod
    def run_cross_section_export(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str = "default",
        xpixels: int = 1920,
        ypixels: int = 1080,
        start_surf: Surface | str | int = "object",
        end_surf: Surface | str | int = "image",
        num_rays: int = 7,
        wave: Wavelength | str | int | Literal["all"] = "primary",
        field: Field | str | int | Literal["all"] = "all",
        fletch_rays: bool = False,
        delete_vignetted: bool = False,
        only_marginal_chief: bool = False,
        surf_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        ray_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        color_rays_by: Literal["fields", "wavelength"] = "fields",
    ) -> "SeqCrossSectionExportOutput":
        """Execute a new sequential cross-section export tool with the specified settings.

        .. hint::

            It is recommended to use the :meth:`.SeqSystem.static_draw` method, with ``mode="cross-section"``,
            instead of calling this tool method directly.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str | None
            The optical system to run the tool on. If not given then this will default to the primary system as given
            by :attr:`.ZOS.primary_system`. If a string is given, then the system will be looked-up via the method
            :meth:`.ZOS.get_system`.

            Default: None

        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        output_file : pathlib.Path | str
            The output file path for the exported cross section image. Can be an absolute or relative path. If a string
            is provided and is "default" (case-insensitive), the output file will be set to the same name and location
            as the currently loaded optical system file, but with a .png extension.

            Default: "default"

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: 1920

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: 1080

        start_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be included in the cross section export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: "object"

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the cross section export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: "image"

        num_rays : int
            The number of rays, per field and wavelength, to use for the cross section export.

            Default: 7

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength(s) to use for the export.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "primary"

        field : :class:`.Field` | str | int | {"all"}
            The field(s) to use for the export.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all"

        fletch_rays : bool
            Whether to fletch rays in the cross section export.

            Default: False

        delete_vignetted : bool
            Whether to delete vignetted rays in the cross section export.

            Default: False

        only_marginal_chief : bool
            Whether to include only marginal and chief rays in the cross section export.

            Default: False

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the cross section export.

            Default: "standard"

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the cross section export.

            Default: "standard"

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the cross section export.

            Default: "fields"

        Returns
        -------
        out : :class:`.SeqCrossSectionExportOutput`
            The output of the cross section export execution, including metadata and utility methods for handling the
            exported image file.
        """
        with cls.open_cross_section_export(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                output_file=output_file,
                xpixels=xpixels,
                ypixels=ypixels,
                start_surf=start_surf,
                end_surf=end_surf,
                num_rays=num_rays,
                wave=wave,
                field=field,
                fletch_rays=fletch_rays,
                delete_vignetted=delete_vignetted,
                only_marginal_chief=only_marginal_chief,
                surf_line_thickness=surf_line_thickness,
                ray_line_thickness=ray_line_thickness,
                color_rays_by=color_rays_by,
            )

    @staticmethod
    def open_3d_layout_export(opsys: SeqSystem | str | None = None) -> Seq3DViewExportTool:
        """Open a new sequential 3D layout export tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.Seq3DViewExportTool`
            The newly instantiated sequential 3D view export tool object.
        """
        return Seq3DViewExportTool(opsys)

    @classmethod
    def run_3d_layout_export(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str = "default",
        xpixels: int = 1920,
        ypixels: int = 1080,
        start_surf: Surface | str | int = "object",
        end_surf: Surface | str | int = "image",
        num_rays: int = 7,
        wave: Wavelength | str | int | Literal["all"] = "primary",
        field: Field | str | int | Literal["all"] = "all",
        ray_pattern: _TY_RAY_PATTERN_TYPE = "xy-fan",
        hide_faces: bool = False,
        hide_edges: bool = False,
        hide_xbars: bool = False,
        draw_paraxial_pupils: bool = False,
        draw_real_entrance_pupils: bool | Literal[4, 8, 16, 32] = False,
        draw_real_exit_pupils: bool | Literal[4, 8, 16, 32] = False,
        fletch_rays: bool = False,
        delete_vignetted: bool = False,
        surf_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        ray_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        color_rays_by: Literal["fields", "wavelength"] = "fields",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        camera_elev: ConvertableToRealScalarQuantityTy = 45,
        camera_azim: ConvertableToRealScalarQuantityTy = 35,
        camera_roll: ConvertableToRealScalarQuantityTy = -30,
    ) -> "Seq3DViewExportOutput":
        """Execute a new sequential 3D view export tool with the specified settings.

        .. hint::

            It is recommended to use the :meth:`.SeqSystem.static_draw` method, with ``mode="3d layout"``,
            instead of calling this tool method directly.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str | None
            The optical system to run the tool on. If not given then this will default to the primary system as given
            by :attr:`.ZOS.primary_system`. If a string is given, then the system will be looked-up via the method
            :meth:`.ZOS.get_system`.

            Default: None

        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        output_file : pathlib.Path | str
            The output file path for the exported 3D view image. Can be an absolute or relative path. If a string
            is provided and is "default" (case-insensitive), the output file will be set to the same name and location
            as the currently loaded optical system file, but with a .png extension.

            Default: "default"

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: 1920

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: 1080

        start_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be included in the 3D view export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: "object"

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the 3D view export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: "image"

        num_rays : int
            The number of rays, per field and wavelength, to use for the 3D view export.

            Default: 7

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength(s) to use for the export.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "primary"

        field : :class:`.Field` | str | int | {"all"}
            The field(s) to use for the export.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all"

        ray_pattern : {"xy-fan", "x-fan", "y-fan", "ring", "list", "random", "grid", "solid-ring"}
            The pattern to use for the rays in the 3D view export.

            Default: "xy-fan"

        hide_faces : bool
            Whether lens faces are hidden in the 3D view export.

            Default: False

        hide_edges : bool
            Whether lens edges are hidden in the 3D view export.

            Default: False

        hide_xbars : bool
            Whether x-bars are hidden in the 3D view export.

            Default: False

        draw_paraxial_pupils : bool
            Whether paraxial pupils are drawn in the 3D view export.

            Default: False

        draw_real_entrance_pupils : bool | {4, 8, 16, 32}
            Whether real entrance pupils are drawn in the 3D view export, and if so, how they are sampled.

            Default: False

        draw_real_exit_pupils : bool | {4, 8, 16, 32}
            Whether real exit pupils are drawn in the 3D view export, and if so, how they are sampled.

            Default: False

        fletch_rays : bool
            Whether to fletch rays in the 3D view export.

            Default: False

        delete_vignetted : bool
            Whether to delete vignetted rays in the 3D view export.

            Default: False

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the 3D view export.

            Default: "standard"

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the 3D view export.

            Default: "standard"

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the 3D view export.

            Default: "fields"

        split_nsc_rays : bool
            Whether to split non-sequential component rays in the 3D view export.

            Default: False

        scatter_nsc_rays : bool
            Whether to scatter non-sequential component rays in the 3D view export.

            Default: False

        camera_elev : :class:`pint.Quantity` | float | int | str
            The camera elevation angle in degrees for the 3D view export.

            Default: 45

        camera_azim : :class:`pint.Quantity` | float | int | str
            The camera azimuth angle in degrees for the 3D view export.

            Default: 35

        camera_roll : :class:`pint.Quantity` | float | int | str
            The camera roll angle in degrees for the 3D view export.

            Default: -30

        Returns
        -------
        out : :class:`.Seq3DViewExportOutput`
            The output of the 3D view export execution, including metadata and utility methods for handling the
            exported image file.
        """
        with cls.open_3d_layout_export(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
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
            )

    @staticmethod
    def open_shaded_model_export(opsys: SeqSystem | str | None = None) -> SeqShadedModelExportTool:
        """Open a new sequential shaded model export tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.SeqShadedModelExportTool`
            The newly instantiated sequential shaded model export tool object.
        """
        return SeqShadedModelExportTool(opsys)

    @classmethod
    def run_shaded_model_export(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str = "default",
        xpixels: int = 1920,
        ypixels: int = 1080,
        start_surf: Surface | str | int = "object",
        end_surf: Surface | str | int = "image",
        num_rays: int = 7,
        wave: Wavelength | str | int | Literal["all"] = "primary",
        field: Field | str | int | Literal["all"] = "all",
        ray_pattern: _TY_RAY_PATTERN_TYPE = "xy-fan",
        fletch_rays: bool = False,
        delete_vignetted: bool = False,
        surf_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        ray_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        color_rays_by: Literal["fields", "wavelength"] = "fields",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        angular_segments: Literal[8, 16, 32, 64, 128] = 32,
        radial_segments: Literal[8, 16, 32, 64, 128] = 16,
        camera_elev: ConvertableToRealScalarQuantityTy = 45,
        camera_azim: ConvertableToRealScalarQuantityTy = 35,
        camera_roll: ConvertableToRealScalarQuantityTy = -30,
        opacity: _TY_OPACITY_TYPE = "50%",
        brightness: ConvertableToRealScalarQuantityTy = "50%",
        draw_section: ConvertableToRealScalarQuantityTy = "100%",
    ) -> "SeqShadedModelExportOutput":
        """Execute a new sequential shaded model export tool with the specified settings.

        .. hint::

            It is recommended to use the :meth:`.SeqSystem.static_draw` method, with ``mode="shaded model"``,
            instead of calling this tool method directly.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str | None
            The optical system to run the tool on. If not given then this will default to the primary system as given
            by :attr:`.ZOS.primary_system`. If a string is given, then the system will be looked-up via the method
            :meth:`.ZOS.get_system`.

            Default: None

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

            Default: "default"

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: 1920

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: 1080

        start_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be included in the shaded model export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: "object"

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the shaded model export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: "image"

        num_rays : int
            The number of rays, per field and wavelength, to use for the shaded model export.

            Default: 7

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength(s) to use for the export.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "primary"

        field : :class:`.Field` | str | int | {"all"}
            The field(s) to use for the export.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all"

        ray_pattern : {"xy-fan", "x-fan", "y-fan", "ring", "list", "random", "grid", "solid-ring"}
            The pattern to use for the rays in the shaded model export.

            Default: "xy-fan"

        fletch_rays : bool
            Whether to fletch rays in the shaded model export.

            Default: False

        delete_vignetted : bool
            Whether to delete vignetted rays in the shaded model export.

            Default: False

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the shaded model export.

            Default: "standard"

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the shaded model export.

            Default: "standard"

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the shaded model export.

            Default: "fields"

        split_nsc_rays : bool
            Whether to split non-sequential component rays in the shaded model export.

            Default: False

        scatter_nsc_rays : bool
            Whether to scatter non-sequential component rays in the shaded model export.

            Default: False

        angular_segments : {8, 16, 32, 64, 128}
            The number of angular segments for the shaded model export.

            Default: 32

        radial_segments : {8, 16, 32, 64, 128}
            The number of radial segments for the shaded model export.

            Default: 16

        camera_elev : :class:`pint.Quantity` | float | int | str
            The camera elevation angle in degrees for the shaded model export.

            Default: 45

        camera_azim : :class:`pint.Quantity` | float | int | str
            The camera azimuth angle in degrees for the shaded model export.

            Default: 35

        camera_roll : :class:`pint.Quantity` | float | int | str
            The camera roll angle in degrees for the shaded model export.

            Default: -30

        opacity : {"ignore", "consider", "50%"}
            The opacity setting for the shaded model export.

            Default: "50%"

        brightness : :class:`pint.Quantity` | float | int | str
            The brightness setting for the shaded model export.

            Default: "50%"

        draw_section : :class:`pint.Quantity` | float | int | str
            The draw section setting for the shaded model export.

            Default: "100%"

        Returns
        -------
        out : :class:`.SeqShadedModelExportOutput`
            The output of the shaded model export execution, including metadata and utility methods for handling the
            exported image file.
        """
        with cls.open_shaded_model_export(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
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
            )

    @staticmethod
    def open_convert_to_nsc(opsys: SeqSystem | str | None = None) -> ConvertToNSCTool:
        """Open a new sequential convert to NSC tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.ConvertToNSCTool`
            The newly instantiated sequential convert to NSC tool object.
        """
        return ConvertToNSCTool(opsys)

    @classmethod
    def run_convert_to_nsc(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        first_surf: Surface | str | int = "object",
        last_surf: Surface | str | int = "image",
        ignore_err: bool = True,
        convert_system: bool = True,
        create_sources_detectors: bool = True,
        to_global_coords: bool = False,
        stop_mech_hwidth: ConvertableToRealScalarQuantityTy | Literal["auto", "none"] = "auto",
        overfill_factor: float = 1.0,
        high_fidelity_resolution: _TY_HIGH_FIDELITY_RESOLUTION = "65x65",
    ) -> "ConvertToNscOutput":
        """Execute a new NSC conversion with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str | None
            The optical system to run the tool on. If not given then this will default to the primary system as given
            by :attr:`.ZOS.primary_system`. If a string is given, then the system will be looked-up via the method
            :meth:`.ZOS.get_system`.

            Default: None

        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        first_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be converted.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: "object"

        last_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be converted.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

        ignore_err : bool
            Whether errors generated by the conversion are ignored.

            Default: True

        convert_system : bool
            Whether to perform a conversion of the underlying system to a :class:`.NscSystem`.

            Default: True

        create_sources_detectors : bool
            Whether to create sources and detectors in the NSC system.

            Default: True

        to_global_coords : bool
            Whether to convert surface positions to global coordinates.

            Default: False

        stop_mech_hwidth : :class:`pint.Quantity` | float | int | str | {"auto", "none"}
            The mechanical half-width of the stop in the NSC system.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            If set to "auto", the mechanical half-width will be determined automatically by the tool.

            If set to "none", the STOP will not be converted to a NSC stop aperture.

            Default: "auto", which sets the stop mechanical half-width to 1.1x the
            current stop diameter of the sequential system.

        overfill_factor : float
            The overfill factor for sources in the NSC system.

            Default: 1.0

        high_fidelity_resolution : {'33x33', '65x65', '129x129', '257x257', '513x513', '1025x1025', '2049x2049'}
            The high fidelity resolution for surface to Grid Sag Surface object conversion.

            Default: "65x65"

        Returns
        -------
        out : :class:`.ConvertToNscOutput`
            The output object containing information about the conversion.
        """
        with cls.open_convert_to_nsc(opsys) as tool:
            if stop_mech_hwidth is None:  # convert so that setting is updated rather than ignored
                stop_mech_hwidth = "none"
            return tool.run(
                name=name,
                show_progress=show_progress,
                first_surf=first_surf,
                last_surf=last_surf,
                ignore_err=ignore_err,
                convert_system=convert_system,
                create_sources_detectors=create_sources_detectors,
                to_global_coords=to_global_coords,
                stop_mech_hwidth=stop_mech_hwidth,
                overfill_factor=overfill_factor,
                high_fidelity_resolution=high_fidelity_resolution,
            )

    @staticmethod
    def open_export_to_speos_lens_system(
        opsys: SeqSystem | str | None = None,
    ) -> ExportToSpeosLensSystemTool:
        """Open a new Export to Speos Lens System tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.ExportToSpeosLensSystemTool`
            The newly instantiated Export to Speos Lens System tool object.
        """
        return ExportToSpeosLensSystemTool(opsys)

    @classmethod
    def run_export_to_speos_lens_system(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str = "default",
        sensor_width: _TY_SENSOR_SIZE = "auto",
        sensor_height: _TY_SENSOR_SIZE = "auto",
        skip_system_reversal: bool = False,
        assume_radial_symmetry: bool = True,
        sample_points: int = 10,
        x_sampling: int = 64,
        y_sampling: int = 64,
        sample_size: _TY_SAMPLE_SIZE = "64x64",
        configuration: int = 0,
    ) -> "ExportToSpeosLensSystemOutput":
        r"""Execute a new Export to Speos Lens System tool with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str | None
            The optical system to run the tool on. If not given then this will default to the primary system as given
            by :attr:`.ZOS.primary_system`. If a string is given, then the system will be looked-up via the method
            :meth:`.ZOS.get_system`.

            Default: None

        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        output_file : pathlib.Path | str
            Output .OPTDistortion file path. If "default", uses the current lens file path/name
            with .OPTDistortion extension.

            Default: "default"

        sensor_width : :class:`pint.Quantity` | float | int | str | "auto"
            Sensor width. If "auto", this uses :math:`\sqrt{2} \times \text{semi\_diam\_image}`.

            Default: "auto"

        sensor_height : :class:`pint.Quantity` | float | int | str | "auto"
            Sensor height. If "auto", this uses :math:`\sqrt{2} \times \text{semi\_diam\_image}`.

            Default: "auto"

        skip_system_reversal : bool
            If True, do not attempt automatic system reversal.

            Default: False

        assume_radial_symmetry : bool
            If True, use radial sensor sampling for axially symmetric systems.

            Default: True

        sample_points : int
            Number of radial sample points in image space.

            Default: 10

        x_sampling : int
            Number of sample points along X at the sensor.

            Default: 64

        y_sampling : int
            Number of sample points along Y at the sensor.

            Default: 64

        sample_size : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048",
        "4096x4096", "8192x8192", "16384x16384"}
            Ray sampling grid used to compute transferred parameters.

            Default: "64x64"

        configuration : int
            Configuration index to export. Use 0 for current configuration.

            Default: 0

        Returns
        -------
        out : :class:`.ExportToSpeosLensSystemOutput`
            The output of the Export to Speos Lens System execution.
        """
        with cls.open_export_to_speos_lens_system(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                output_file=output_file,
                sensor_width=sensor_width,
                sensor_height=sensor_height,
                skip_system_reversal=skip_system_reversal,
                assume_radial_symmetry=assume_radial_symmetry,
                sample_points=sample_points,
                x_sampling=x_sampling,
                y_sampling=y_sampling,
                sample_size=sample_size,
                configuration=configuration,
            )

    @staticmethod
    def open_quick_adjust(opsys: SeqSystem | str | None = None) -> SeqQuickAdjustTool:
        """Open a new sequential quick adjust tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.SeqQuickAdjustTool`
            The newly instantiated sequential quick adjust tool object.
        """
        return SeqQuickAdjustTool(opsys)

    @classmethod
    def run_quick_adjust(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        parameter: (
            SeqRadiusOfCurvParameter | ThicknessParameter
        ) = "opsys.front_surface.radius",  # pyright: ignore[reportArgumentType]
        criterion: _TY_QA_CRITERION_TYPE = "spot",
        evaluation_surface: Surface | str | int = "image",
    ) -> "SeqQuickAdjustOutput":
        """Execute a new sequential quick adjust tool with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str | None
            The optical system to run the tool on. If not given then this will default to the primary system as given
            by :attr:`.ZOS.primary_system`. If a string is given, then the system will be looked-up via the method
            :meth:`.ZOS.get_system`.

            Default: None

        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        parameter : :class:`.SeqRadiusOfCurvParameter` | :class:`.ThicknessParameter`
            The parameter to be adjusted.

            Default: "opsys.front_surface.radius", which evaluates to the radius of curvature
            of the first surface after the object surface.

        criterion : {'spot', 'xspot', 'yspot', 'angular', 'xangular', 'yangular'}
            The optimization criterion.

            Options are:
              - "spot": Spot size radial
              - "xspot": Spot size X only
              - "yspot": Spot size Y only
              - "angular": Angular size radial
              - "xangular": Angular size X only
              - "yangular": Angular size Y only

            Default: "spot"

        evaluation_surface : :class:`.Surface` | str | int
            The evaluation surface for the quick adjust calculation.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image"

        Returns
        -------
        out : :class:`.SeqQuickAdjustOutput`
            The results from the execution of the quick adjust tool.
        """
        with cls.open_quick_adjust(opsys) as tool:
            if isinstance(parameter, str) and parameter.startswith("opsys."):
                parameter = reduce(getattr, parameter.split(".")[1:], tool.opsys)

            return tool.run(
                name=name,
                show_progress=show_progress,
                parameter=parameter,
                criterion=criterion,
                evaluation_surface=evaluation_surface,
            )

    @staticmethod
    def open_quick_focus(opsys: SeqSystem | str | None = None) -> SeqQuickFocusTool:
        """Open a new sequential quick focus tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.SeqQuickFocus`
            The newly instantiated sequential quick focus tool object.
        """
        return SeqQuickFocusTool(opsys)

    @classmethod
    def run_quick_focus(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        criterion: _TY_QF_CRITERION_TYPE = "spot",
        use_centroid: bool = False,
    ) -> "SeqQuickFocusOutput":
        """Execute a new sequential quick focus tool with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str | None
            The optical system to run the tool on. If not given then this will default to the primary system as given
            by :attr:`.ZOS.primary_system`. If a string is given, then the system will be looked-up via the method
            :meth:`.ZOS.get_system`.

            Default: None

        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        criterion : {'spot', 'xspot', 'yspot', 'wavefront'}
            The optimization criterion.

            Options are:

            - "spot": Spot size radial (default)
            - "xspot": Spot size X only
            - "yspot": Spot size Y only
            - "wavefront": RMS wavefront

            Default: "spot"

        use_centroid : bool
            Whether to use centroid in spot size calculation.

            Default: False

        Returns
        -------
        out : :class:`.SeqQuickFocusOutput`
            The results from the execution of the quick focus tool.
        """
        with cls.open_quick_focus(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                criterion=criterion,
                use_centroid=use_centroid,
            )

    # fmt: off
    @overload
    @staticmethod
    def open_batch_ray_trace(
        opsys: SeqSystem | str | None = None,
        *,
        pupil: Literal[True],
        polarization: Literal[False],
    ) -> BatchRayTracePupilUnpolarized: ...
    @overload # noqa: E301
    @staticmethod
    def open_batch_ray_trace(
        opsys: SeqSystem | str | None = None,
        *,
        pupil: Literal[True],
        polarization: Literal[True],
    ) -> BatchRayTracePupilPolarized: ...
    @overload # noqa: E301
    @staticmethod
    def open_batch_ray_trace(
        opsys: SeqSystem | str | None = None,
        *,
        pupil: Literal[False],
        polarization: Literal[False],
    ) -> BatchRayTraceDirectUnpolarized: ...
    @overload # noqa: E301
    @staticmethod
    def open_batch_ray_trace(
        opsys: SeqSystem | str | None = None,
        *,
        pupil: Literal[False],
        polarization: Literal[True],
    ) -> BatchRayTraceDirectPolarized: ...
    @overload # noqa: E301
    @staticmethod
    def open_batch_ray_trace(
        opsys: SeqSystem | str | None = None,
        *,
        pupil: bool,
        polarization: bool,
    ) -> BatchRayTracePupilUnpolarized | BatchRayTraceDirectUnpolarized | BatchRayTracePupilPolarized | BatchRayTraceDirectPolarized: ... # noqa: E501
    # fmt: on

    @staticmethod
    def open_batch_ray_trace(opsys: SeqSystem | str | None = None, *, pupil: bool = True, polarization: bool = False):
        """Open a new sequential batch ray trace tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        pupil : bool
            Whether to perform the batch ray trace using normalized pupil coordinates (True)
            or direct coordinates (False).

            Default: True.

        polarization : bool
            Whether to include polarization effects in the batch ray trace.

            Default: False.

        Returns
        -------
        tool : :class:`.BatchRayTrace`
            The newly instantiated sequential batch ray trace tool object.
        """
        if pupil:
            if polarization:
                return BatchRayTracePupilPolarized(opsys)
            else:
                return BatchRayTracePupilUnpolarized(opsys)
        else:
            if polarization:
                return BatchRayTraceDirectPolarized(opsys)
            else:
                return BatchRayTraceDirectUnpolarized(opsys)

    # fmt: off
    @overload
    @classmethod
    def run_batch_ray_trace(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        pupil: Literal[True],
        polarization: Literal[False],
        ray_trace_type: Literal["real", "paraxial"] = "real",
        wave: Wavelength | str | int = "all",
        end_surf: Surface | str | int = "image",
        field: Field | str | int = 1,
        hx: RealMaybeArrayTy | None = None,
        hy: RealMaybeArrayTy | None = None,
        px: RealMaybeArrayTy = 0.0,
        py: RealMaybeArrayTy = 0.0,
    ) -> BatchRayTraceResults[BatchRayInterceptDataBasic]: ...
    @overload # noqa: E301
    @classmethod
    def run_batch_ray_trace(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        pupil: Literal[True],
        polarization: Literal[True],
        ray_trace_type: Literal["real", "paraxial"] = "real",
        wave: Wavelength | str | int = "all",
        end_surf: Surface | str | int = "image",
        field: Field | str | int = 1,
        hx: RealMaybeArrayTy | None = None,
        hy: RealMaybeArrayTy | None = None,
        px: RealMaybeArrayTy = 0.0,
        py: RealMaybeArrayTy = 0.0,
        jx: complex | float | None = None,
        jy: complex | float | None = None,
        ex: ComplexMaybeArrayTy | None = None,
        ey: ComplexMaybeArrayTy | None = None,
        ez: ComplexMaybeArrayTy | None = None,
    ) -> BatchRayTraceResults[BatchRayInterceptDataPolarized]: ...
    @overload # noqa: E301
    @classmethod
    def run_batch_ray_trace(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        pupil: Literal[False],
        polarization: Literal[False],
        ray_trace_type: Literal["real", "paraxial"] = "real",
        wave: Wavelength | str | int = "all",
        start_surf: Surface | str | int = "object",
        end_surf: Surface | str | int = "image",
        x: RealFlexTy = 0.0,
        y: RealFlexTy = 0.0,
        z: RealFlexTy = 0.0,
        l: RealMaybeArrayTy = 0.0,
        m: RealMaybeArrayTy = 0.0,
        n: RealMaybeArrayTy = 1.0,
    ) -> BatchRayTraceResults[BatchRayInterceptDataBasic]: ...
    @overload # noqa: E301
    @classmethod
    def run_batch_ray_trace(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        pupil: Literal[False],
        polarization: Literal[True],
        ray_trace_type: Literal["real", "paraxial"] = "real",
        wave: Wavelength | str | int = "all",
        start_surf: Surface | str | int = "object",
        end_surf: Surface | str | int = "image",
        x: RealFlexTy = 0.0,
        y: RealFlexTy = 0.0,
        z: RealFlexTy = 0.0,
        l: RealMaybeArrayTy = 0.0,
        m: RealMaybeArrayTy = 0.0,
        n: RealMaybeArrayTy = 1.0,
        jx: complex | float | None = None,
        jy: complex | float | None = None,
    ) -> BatchRayTraceResults[BatchRayInterceptDataPolarized]: ...
    @overload # noqa: E301
    @classmethod
    def run_batch_ray_trace(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        pupil: bool,
        polarization: bool,
        **kwargs,
    ) -> BatchRayTraceResults: ...
    # fmt: on

    @classmethod
    def run_batch_ray_trace(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        pupil: bool = True,
        polarization: bool = False,
        **kwargs,
    ) -> BatchRayTraceResults:
        """Execute a new sequential batch ray trace with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str | None
            The optical system to run the tool on. If not given then this will default to the primary system as given
            by :attr:`.ZOS.primary_system`. If a string is given, then the system will be looked-up via the method
            :meth:`.ZOS.get_system`.

            Default: None

        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        pupil : bool
            Whether to perform a pupil ray trace (True) or a direct ray trace (False).

            Default: True

        polarization : bool
            Whether to perform a polarized ray trace.

            Default: False

        ray_trace_type : {"real", "paraxial"}
            The type of rays to trace for the batch ray trace.

            Default: "real"

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength(s) to use for the batch ray trace.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all"

        start_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be included in the batch ray trace for a direct ray trace.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[0]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: "object"

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the batch ray trace.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: "image"

        field : :class:`.Field` | str | int
            The field(s) to use for the batch ray trace.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: 1

        hx, hy : float | int | numpy.ndarray | None
            The normalized object height in X and Y for a pupil ray trace. Both must be specified together. If both
            are specified, ``field`` defaults to -1 and is not used.

            Default: None

        px, py : float | int | numpy.ndarray
            The normalized pupil coordinates in X and Y for a pupil ray trace.

            Default: 0.0

        x, y, z : :class:`pint.Quantity` | float | int | numpy.ndarray
            The ray intersection coordinates on ``start_surf`` for a direct ray trace.

            Default: (0.0, 0.0, 0.0)

        l, m, n : float | int | numpy.ndarray
            The direction cosines in X, Y, Z for a direct ray trace.

            Default: (0.0, 0.0, 1.0)

        jx, jy : complex | float | None
            The X and Y components of the Jones vector for a polarized ray trace.

            Default: None

        ex, ey, ez : complex | float | numpy.ndarray | None
            The X, Y, and Z components of the electric field for a polarized pupil ray trace.

            Default: None

        Returns
        -------
        out : :class:`.BatchRayTraceResults`
            The results from the execution of the batch ray trace tool.
        """
        kwargs.setdefault("ray_trace_type", "real")
        kwargs.setdefault("wave", "all")
        kwargs.setdefault("end_surf", "image")

        if pupil:
            if kwargs.get("hx") is not None and kwargs.get("hy") is not None:
                kwargs.setdefault("field", -1)
            else:
                kwargs.setdefault("field", 1)
            kwargs.setdefault("hx", None)
            kwargs.setdefault("hy", None)
            kwargs.setdefault("px", 0.0)
            kwargs.setdefault("py", 0.0)
        else:
            kwargs.setdefault("start_surf", "object")
            kwargs.setdefault("x", 0.0)
            kwargs.setdefault("y", 0.0)
            kwargs.setdefault("z", 0.0)
            kwargs.setdefault("l", 0.0)
            kwargs.setdefault("m", 0.0)
            kwargs.setdefault("n", 1.0)

        if polarization:
            kwargs.setdefault("jx", None)
            kwargs.setdefault("jy", None)
            kwargs.setdefault("ex", None)
            kwargs.setdefault("ey", None)
            kwargs.setdefault("ez", None)

        with cls.open_batch_ray_trace(opsys, pupil=pupil, polarization=polarization) as tool:
            return tool.run(name=name, show_progress=show_progress, **kwargs)

    @classmethod
    def run_full_sequential_ray_path(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        end_surf: Surface | str | int = "image",
        pupil: bool = True,
        polarization: bool = False,
        **kwargs,
    ) -> FullSequentialRayPathResults:
        """Build stitched full ray paths by tracing from the start surface through ``end_surf``.

        This convenience method runs the batch ray trace tool repeatedly, once per
        requested destination surface, then stitches the resulting intercept points
        into a single ZRD-like ray container that is compatible with PyVista ray
        overlay helpers.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str | None
            The optical system to run the tool on. If not given then this will default to the primary system as given
            by :attr:`.ZOS.primary_system`. If a string is given, then the system will be looked-up via the method
            :meth:`.ZOS.get_system`.

            Default: None

        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to show progress for each underlying batch run.

            Default: False

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the batch ray traces.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: "image"

        pupil : bool
            Whether to use normalized pupil batch tracing settings.

            Default: True

        polarization : bool
            Whether to use polarized batch tracing.

            Default: False

        **kwargs
            Additional keyword arguments forwarded to :meth:`.run_batch_ray_trace`.

        Returns
        -------
        out : :class:`.FullSequentialRayPathResults`
            Stitched full-ray-path results.
        """
        seq_opsys = resolve_opsys(opsys).infer_as("seq")

        resolved_end_surf = seq_opsys[end_surf] if isinstance(end_surf, (int, str)) else end_surf
        end_num = int(resolved_end_surf.number)

        run_kwargs = dict(kwargs)
        if not pupil:
            start_surf = run_kwargs.get("start_surf", "object")
            start_surf = seq_opsys[start_surf] if isinstance(start_surf, (int, str)) else start_surf
            start_num = int(start_surf.number)
            if start_num >= end_num:
                raise ValueError(
                    f"For direct ray stitching, start_surf ({start_surf.number}) must be before "
                    f"end_surf ({resolved_end_surf.number})."
                )
            run_kwargs["start_surf"] = start_surf
        else:
            start_num = int(seq_opsys.object_surface.number)
            if start_num >= end_num:
                raise ValueError(
                    f"For pupil ray stitching, end_surf ({resolved_end_surf.number}) must be after "
                    f"the object surface ({start_num})."
                )

        resolved_surfaces = tuple(seq_opsys[i] for i in range(start_num, end_num + 1))
        surface_nums = tuple(int(s.number) for s in resolved_surfaces)

        logger.info(
            "Running %d batch ray traces up to surface %s...",
            len(resolved_surfaces) - 1,
            resolved_end_surf.description,
        )

        def _delegate_batch_ray_traces():
            per_surface_results: dict[int, BatchRayTraceResults] = {}
            with temp_log_level("WARNING"):
                for trace_end_surf in resolved_surfaces[1:]:
                    out = cls.run_batch_ray_trace(
                        opsys=seq_opsys,
                        name=None,
                        show_progress=show_progress,
                        pupil=pupil,
                        polarization=polarization,
                        end_surf=trace_end_surf,
                        **run_kwargs,
                    )
                    per_surface_results[int(trace_end_surf.number)] = out
            return per_surface_results

        dur, results = timed_op(_delegate_batch_ray_traces)
        logger.info(f"Finished executing batch ray traces in {dur:.3f~#P}.")

        logger.info("Stitching batch ray trace results into full ray paths...")
        dur, full_results = timed_op(
            FullSequentialRayPathResults.from_batch_results,
            surfaces=surface_nums,
            per_surface_results=results,
            opsys=seq_opsys,
            name=name,
        )
        logger.info(f"Finished processing full ray path results in {dur:.3f~#P}.")
        return full_results


class SeqSystemTools(SystemTools[SeqSystem]):
    """An interface through which to open and run sequential mode tools on a specific system."""

    def __init__(self, opsys: SeqSystem):
        """Initialize an interface instance for a specific optical system."""
        super().__init__(opsys)

    def open_cross_section_export(self) -> SeqCrossSectionExportTool:
        """Open a new sequential cross-section export tool.

        Returns
        -------
        tool : :class:`.SeqCrossSectionExportTool`
            The newly instantiated sequential cross-section export tool object.
        """
        return SeqCrossSectionExportTool(self.opsys)

    def run_cross_section_export(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str = "default",
        xpixels: int = 1920,
        ypixels: int = 1080,
        start_surf: Surface | str | int = "object",
        end_surf: Surface | str | int = "image",
        num_rays: int = 7,
        wave: Wavelength | str | int | Literal["all"] = "primary",
        field: Field | str | int | Literal["all"] = "all",
        fletch_rays: bool = False,
        delete_vignetted: bool = False,
        only_marginal_chief: bool = False,
        surf_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        ray_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        color_rays_by: Literal["fields", "wavelength"] = "fields",
    ) -> "SeqCrossSectionExportOutput":
        """Execute a new sequential cross-section export tool with the specified settings.

        .. hint::

            It is recommended to use the :meth:`.SeqSystem.static_draw` method, with ``mode="cross-section"``,
            instead of calling this tool method directly.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        output_file : pathlib.Path | str
            The output file path for the exported cross section image. Can be an absolute or relative path. If a string
            is provided and is "default" (case-insensitive), the output file will be set to the same name and location
            as the currently loaded optical system file, but with a .png extension.

            Default: "default"

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: 1920

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: 1080

        start_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be included in the cross section export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: "object"

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the cross section export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: "image"

        num_rays : int
            The number of rays, per field and wavelength, to use for the cross section export.

            Default: 7

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength(s) to use for the export.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "primary"

        field : :class:`.Field` | str | int | {"all"}
            The field(s) to use for the export.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all"

        fletch_rays : bool
            Whether to fletch rays in the cross section export.

            Default: False

        delete_vignetted : bool
            Whether to delete vignetted rays in the cross section export.

            Default: False

        only_marginal_chief : bool
            Whether to include only marginal and chief rays in the cross section export.

            Default: False

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the cross section export.

            Default: "standard"

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the cross section export.

            Default: "standard"

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the cross section export.

            Default: "fields"

        Returns
        -------
        out : :class:`.SeqCrossSectionExportOutput`
            The output of the cross section export execution, including metadata and utility methods for handling the
            exported image file.
        """
        return SeqTools.run_cross_section_export(
            self.opsys,
            name=name,
            show_progress=show_progress,
            output_file=output_file,
            xpixels=xpixels,
            ypixels=ypixels,
            start_surf=start_surf,
            end_surf=end_surf,
            num_rays=num_rays,
            wave=wave,
            field=field,
            fletch_rays=fletch_rays,
            delete_vignetted=delete_vignetted,
            only_marginal_chief=only_marginal_chief,
            surf_line_thickness=surf_line_thickness,
            ray_line_thickness=ray_line_thickness,
            color_rays_by=color_rays_by,
        )

    def open_3d_layout_export(self) -> Seq3DViewExportTool:
        """Open a new sequential 3D layout export tool.

        Returns
        -------
        tool : :class:`.Seq3DViewExportTool`
            The newly instantiated sequential 3D view export tool object.
        """
        return Seq3DViewExportTool(self.opsys)

    def run_3d_layout_export(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str = "default",
        xpixels: int = 1920,
        ypixels: int = 1080,
        start_surf: Surface | str | int = "object",
        end_surf: Surface | str | int = "image",
        num_rays: int = 7,
        wave: Wavelength | str | int | Literal["all"] = "primary",
        field: Field | str | int | Literal["all"] = "all",
        ray_pattern: _TY_RAY_PATTERN_TYPE = "xy-fan",
        hide_faces: bool = False,
        hide_edges: bool = False,
        hide_xbars: bool = False,
        draw_paraxial_pupils: bool = False,
        draw_real_entrance_pupils: bool | Literal[4, 8, 16, 32] = False,
        draw_real_exit_pupils: bool | Literal[4, 8, 16, 32] = False,
        fletch_rays: bool = False,
        delete_vignetted: bool = False,
        surf_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        ray_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        color_rays_by: Literal["fields", "wavelength"] = "fields",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        camera_elev: ConvertableToRealScalarQuantityTy = 45,
        camera_azim: ConvertableToRealScalarQuantityTy = 35,
        camera_roll: ConvertableToRealScalarQuantityTy = -30,
    ) -> "Seq3DViewExportOutput":
        """Execute a new sequential 3D view export tool with the specified settings.

        .. hint::

            It is recommended to use the :meth:`.SeqSystem.static_draw` method, with ``mode="3d layout"``,
            instead of calling this tool method directly.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        output_file : pathlib.Path | str
            The output file path for the exported 3D view image. Can be an absolute or relative path. If a string
            is provided and is "default" (case-insensitive), the output file will be set to the same name and location
            as the currently loaded optical system file, but with a .png extension.

            Default: "default"

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: 1920

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: 1080

        start_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be included in the 3D view export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: "object"

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the 3D view export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: "image"

        num_rays : int
            The number of rays, per field and wavelength, to use for the 3D view export.

            Default: 7

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength(s) to use for the export.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "primary"

        field : :class:`.Field` | str | int | {"all"}
            The field(s) to use for the export.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all"

        ray_pattern : {"xy-fan", "x-fan", "y-fan", "ring", "list", "random", "grid", "solid-ring"}
            The pattern to use for the rays in the 3D view export.

            Default: "xy-fan"

        hide_faces : bool
            Whether lens faces are hidden in the 3D view export.

            Default: False

        hide_edges : bool
            Whether lens edges are hidden in the 3D view export.

            Default: False

        hide_xbars : bool
            Whether x-bars are hidden in the 3D view export.

            Default: False

        draw_paraxial_pupils : bool
            Whether paraxial pupils are drawn in the 3D view export.

            Default: False

        draw_real_entrance_pupils : bool | {4, 8, 16, 32}
            Whether real entrance pupils are drawn in the 3D view export, and if so, how they are sampled.

            Default: False

        draw_real_exit_pupils : bool | {4, 8, 16, 32}
            Whether real exit pupils are drawn in the 3D view export, and if so, how they are sampled.

            Default: False

        fletch_rays : bool
            Whether to fletch rays in the 3D view export.

            Default: False

        delete_vignetted : bool
            Whether to delete vignetted rays in the 3D view export.

            Default: False

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the 3D view export.

            Default: "standard"

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the 3D view export.

            Default: "standard"

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the 3D view export.

            Default: "fields"

        split_nsc_rays : bool
            Whether to split non-sequential component rays in the 3D view export.

            Default: False

        scatter_nsc_rays : bool
            Whether to scatter non-sequential component rays in the 3D view export.

            Default: False

        camera_elev : :class:`pint.Quantity` | float | int | str
            The camera elevation angle in degrees for the 3D view export.

            Default: 45

        camera_azim : :class:`pint.Quantity` | float | int | str
            The camera azimuth angle in degrees for the 3D view export.

            Default: 35

        camera_roll : :class:`pint.Quantity` | float | int | str
            The camera roll angle in degrees for the 3D view export.

            Default: -30

        Returns
        -------
        out : :class:`.Seq3DViewExportOutput`
            The output of the 3D view export execution, including metadata and utility methods for handling the
            exported image file.
        """
        return SeqTools.run_3d_layout_export(
            self.opsys,
            name=name,
            show_progress=show_progress,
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
        )

    def open_shaded_model_export(self) -> SeqShadedModelExportTool:
        """Open a new sequential shaded model export tool.

        Returns
        -------
        tool : :class:`.SeqShadedModelExportTool`
            The newly instantiated sequential shaded model export tool object.
        """
        return SeqShadedModelExportTool(self.opsys)

    def run_shaded_model_export(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str = "default",
        xpixels: int = 1920,
        ypixels: int = 1080,
        start_surf: Surface | str | int = "object",
        end_surf: Surface | str | int = "image",
        num_rays: int = 7,
        wave: Wavelength | str | int | Literal["all"] = "primary",
        field: Field | str | int | Literal["all"] = "all",
        ray_pattern: _TY_RAY_PATTERN_TYPE = "xy-fan",
        fletch_rays: bool = False,
        delete_vignetted: bool = False,
        surf_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        ray_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        color_rays_by: Literal["fields", "wavelength"] = "fields",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        angular_segments: Literal[8, 16, 32, 64, 128] = 32,
        radial_segments: Literal[8, 16, 32, 64, 128] = 16,
        camera_elev: ConvertableToRealScalarQuantityTy = 45,
        camera_azim: ConvertableToRealScalarQuantityTy = 35,
        camera_roll: ConvertableToRealScalarQuantityTy = -30,
        opacity: _TY_OPACITY_TYPE = "50%",
        brightness: ConvertableToRealScalarQuantityTy = "50%",
        draw_section: ConvertableToRealScalarQuantityTy = "100%",
    ) -> "SeqShadedModelExportOutput":
        """Execute a new sequential shaded model export tool with the specified settings.

        .. hint::

            It is recommended to use the :meth:`.SeqSystem.static_draw` method, with ``mode="shaded model"``,
            instead of calling this tool method directly.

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

            Default: "default"

        xpixels : int
            The number of pixels in the x-direction for the exported image.

            Default: 1920

        ypixels : int
            The number of pixels in the y-direction for the exported image.

            Default: 1080

        start_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be included in the shaded model export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: "object"

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the shaded model export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: "image"

        num_rays : int
            The number of rays, per field and wavelength, to use for the shaded model export.

            Default: 7

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength(s) to use for the export.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "primary"

        field : :class:`.Field` | str | int | {"all"}
            The field(s) to use for the export.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all"

        ray_pattern : {"xy-fan", "x-fan", "y-fan", "ring", "list", "random", "grid", "solid-ring"}
            The pattern to use for the rays in the shaded model export.

            Default: "xy-fan"

        fletch_rays : bool
            Whether to fletch rays in the shaded model export.

            Default: False

        delete_vignetted : bool
            Whether to delete vignetted rays in the shaded model export.

            Default: False

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the shaded model export.

            Default: "standard"

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the shaded model export.

            Default: "standard"

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the shaded model export.

            Default: "fields"

        split_nsc_rays : bool
            Whether to split non-sequential component rays in the shaded model export.

            Default: False

        scatter_nsc_rays : bool
            Whether to scatter non-sequential component rays in the shaded model export.

            Default: False

        angular_segments : {8, 16, 32, 64, 128}
            The number of angular segments for the shaded model export.

            Default: 32

        radial_segments : {8, 16, 32, 64, 128}
            The number of radial segments for the shaded model export.

            Default: 16

        camera_elev : :class:`pint.Quantity` | float | int | str
            The camera elevation angle in degrees for the shaded model export.

            Default: 45

        camera_azim : :class:`pint.Quantity` | float | int | str
            The camera azimuth angle in degrees for the shaded model export.

            Default: 35

        camera_roll : :class:`pint.Quantity` | float | int | str
            The camera roll angle in degrees for the shaded model export.

            Default: -30

        opacity : {"ignore", "consider", "50%"}
            The opacity setting for the shaded model export.

            Default: "50%"

        brightness : :class:`pint.Quantity` | float | int | str
            The brightness setting for the shaded model export.

            Default: "50%"

        draw_section : :class:`pint.Quantity` | float | int | str
            The draw section setting for the shaded model export.

            Default: "100%"

        Returns
        -------
        out : :class:`.SeqShadedModelExportOutput`
            The output of the shaded model export execution, including metadata and utility methods for handling the
            exported image file.
        """
        return SeqTools.run_shaded_model_export(
            self.opsys,
            name=name,
            show_progress=show_progress,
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
        )

    def open_convert_to_nsc(self) -> ConvertToNSCTool:
        """Open a new sequential convert to NSC tool.

        Returns
        -------
        tool : :class:`.ConvertToNSCTool`
            The newly instantiated sequential convert to NSC tool object.
        """
        return ConvertToNSCTool(self.opsys)

    def run_convert_to_nsc(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        first_surf: Surface | str | int = "object",
        last_surf: Surface | str | int = "image",
        ignore_err: bool = True,
        convert_system: bool = True,
        create_sources_detectors: bool = True,
        to_global_coords: bool = False,
        stop_mech_hwidth: ConvertableToRealScalarQuantityTy | Literal["auto", "none"] = "auto",
        overfill_factor: float = 1.0,
        high_fidelity_resolution: _TY_HIGH_FIDELITY_RESOLUTION = "65x65",
    ) -> "ConvertToNscOutput":
        """Execute a new NSC conversion with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        first_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be converted.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: "object"

        last_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be converted.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

        ignore_err : bool
            Whether errors generated by the conversion are ignored.

            Default: True

        convert_system : bool
            Whether to perform a conversion of the underlying system to a :class:`.NscSystem`.

            Default: True

        create_sources_detectors : bool
            Whether to create sources and detectors in the NSC system.

            Default: True

        to_global_coords : bool
            Whether to convert surface positions to global coordinates.

            Default: False

        stop_mech_hwidth : :class:`pint.Quantity` | float | int | str | {"auto", "none"}
            The mechanical half-width of the stop in the NSC system.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            If set to "auto", the mechanical half-width will be determined automatically by the tool.

            If set to "none", the STOP will not be converted to a NSC stop aperture.

            Default: "auto", which sets the stop mechanical half-width to 1.1x the
            current stop diameter of the sequential system.

        overfill_factor : float
            The overfill factor for sources in the NSC system.

            Default: 1.0

        high_fidelity_resolution : {'33x33', '65x65', '129x129', '257x257', '513x513', '1025x1025', '2049x2049'}
            The high fidelity resolution for surface to Grid Sag Surface object conversion.

            Default: "65x65"

        Returns
        -------
        out : :class:`.ConvertToNscOutput`
            The output object containing information about the conversion.
        """
        return SeqTools.run_convert_to_nsc(
            self.opsys,
            name=name,
            show_progress=show_progress,
            first_surf=first_surf,
            last_surf=last_surf,
            ignore_err=ignore_err,
            convert_system=convert_system,
            create_sources_detectors=create_sources_detectors,
            to_global_coords=to_global_coords,
            stop_mech_hwidth=stop_mech_hwidth,
            overfill_factor=overfill_factor,
            high_fidelity_resolution=high_fidelity_resolution,
        )

    def open_export_to_speos_lens_system(self) -> ExportToSpeosLensSystemTool:
        """Open a new Export to Speos Lens System tool.

        Returns
        -------
        tool : :class:`.ExportToSpeosLensSystemTool`
            The newly instantiated Export to Speos Lens System tool object.
        """
        return ExportToSpeosLensSystemTool(self.opsys)

    def run_export_to_speos_lens_system(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str = "default",
        sensor_width: _TY_SENSOR_SIZE = "auto",
        sensor_height: _TY_SENSOR_SIZE = "auto",
        skip_system_reversal: bool = False,
        assume_radial_symmetry: bool = True,
        sample_points: int = 10,
        x_sampling: int = 64,
        y_sampling: int = 64,
        sample_size: _TY_SAMPLE_SIZE = "64x64",
        configuration: int = 0,
    ) -> "ExportToSpeosLensSystemOutput":
        r"""Execute a new Export to Speos Lens System tool with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        output_file : pathlib.Path | str
            Output .OPTDistortion file path. If "default", uses the current lens file path/name
            with .OPTDistortion extension.

            Default: "default"

        sensor_width : :class:`pint.Quantity` | float | int | str | "auto"
            Sensor width. If "auto", this uses :math:`\sqrt{2} \times \text{semi\_diam\_image}`.

            Default: "auto"

        sensor_height : :class:`pint.Quantity` | float | int | str | "auto"
            Sensor height. If "auto", this uses :math:`\sqrt{2} \times \text{semi\_diam\_image}`.

            Default: "auto"

        skip_system_reversal : bool
            If True, do not attempt automatic system reversal.

            Default: False

        assume_radial_symmetry : bool
            If True, use radial sensor sampling for axially symmetric systems.

            Default: True

        sample_points : int
            Number of radial sample points in image space.

            Default: 10

        x_sampling : int
            Number of sample points along X at the sensor.

            Default: 64

        y_sampling : int
            Number of sample points along Y at the sensor.

            Default: 64

        sample_size : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048",
        "4096x4096", "8192x8192", "16384x16384"}
            Ray sampling grid used to compute transferred parameters.

            Default: "64x64"

        configuration : int
            Configuration index to export. Use 0 for current configuration.

            Default: 0

        Returns
        -------
        out : :class:`.ExportToSpeosLensSystemOutput`
            The output of the Export to Speos Lens System execution.
        """
        return SeqTools.run_export_to_speos_lens_system(
            self.opsys,
            name=name,
            show_progress=show_progress,
            output_file=output_file,
            sensor_width=sensor_width,
            sensor_height=sensor_height,
            skip_system_reversal=skip_system_reversal,
            assume_radial_symmetry=assume_radial_symmetry,
            sample_points=sample_points,
            x_sampling=x_sampling,
            y_sampling=y_sampling,
            sample_size=sample_size,
            configuration=configuration,
        )

    def open_quick_adjust(self) -> SeqQuickAdjustTool:
        """Open a new sequential quick adjust tool.

        Returns
        -------
        tool : :class:`.SeqQuickAdjustTool`
            The newly instantiated sequential quick adjust tool object.
        """
        return SeqQuickAdjustTool(self.opsys)

    def run_quick_adjust(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        parameter: (
            SeqRadiusOfCurvParameter | ThicknessParameter
        ) = "opsys.front_surface.radius",  # pyright: ignore[reportArgumentType]
        criterion: _TY_QA_CRITERION_TYPE = "spot",
        evaluation_surface: Surface | str | int = "image",
    ) -> "SeqQuickAdjustOutput":
        """Execute a new sequential quick adjust tool with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        parameter : :class:`.SeqRadiusOfCurvParameter` | :class:`.ThicknessParameter`
            The parameter to be adjusted.

            Default: "opsys.front_surface.radius", which evaluates to the radius of curvature
            of the first surface after the object surface.

        criterion : {'spot', 'xspot', 'yspot', 'angular', 'xangular', 'yangular'}
            The optimization criterion.

            Options are:
              - "spot": Spot size radial
              - "xspot": Spot size X only
              - "yspot": Spot size Y only
              - "angular": Angular size radial
              - "xangular": Angular size X only
              - "yangular": Angular size Y only

            Default: "spot"

        evaluation_surface : :class:`.Surface` | str | int
            The evaluation surface for the quick adjust calculation.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image"

        Returns
        -------
        out : :class:`.SeqQuickAdjustOutput`
            The results from the execution of the quick adjust tool.
        """
        return SeqTools.run_quick_adjust(
            self.opsys,
            name=name,
            show_progress=show_progress,
            parameter=parameter,
            criterion=criterion,
            evaluation_surface=evaluation_surface,
        )

    def open_quick_focus(self) -> SeqQuickFocusTool:
        """Open a new sequential quick focus tool.

        Returns
        -------
        tool : :class:`.SeqQuickFocus`
            The newly instantiated sequential quick focus tool object.
        """
        return SeqQuickFocusTool(self.opsys)

    def run_quick_focus(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        criterion: _TY_QF_CRITERION_TYPE = "spot",
        use_centroid: bool = False,
    ) -> "SeqQuickFocusOutput":
        """Execute a new sequential quick focus tool with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        criterion : {'spot', 'xspot', 'yspot', 'wavefront'}
            The optimization criterion.

            Options are:

            - "spot": Spot size radial (default)
            - "xspot": Spot size X only
            - "yspot": Spot size Y only
            - "wavefront": RMS wavefront

            Default: "spot"

        use_centroid : bool
            Whether to use centroid in spot size calculation.

            Default: False

        Returns
        -------
        out : :class:`.SeqQuickFocusOutput`
            The results from the execution of the quick focus tool.
        """
        return SeqTools.run_quick_focus(
            self.opsys,
            name=name,
            show_progress=show_progress,
            criterion=criterion,
            use_centroid=use_centroid,
        )

    # fmt: off
    @overload # noqa: E301
    def open_batch_ray_trace(
        self,
        *,
        pupil: Literal[True],
        polarization: Literal[False],
    ) -> BatchRayTracePupilUnpolarized: ...
    @overload # noqa: E301
    def open_batch_ray_trace(
        self,
        *,
        pupil: Literal[True],
        polarization: Literal[True],
    ) -> BatchRayTracePupilPolarized: ...
    @overload # noqa: E301
    def open_batch_ray_trace(
        self,
        *,
        pupil: Literal[False],
        polarization: Literal[False],
    ) -> BatchRayTraceDirectUnpolarized: ...
    @overload # noqa: E301
    def open_batch_ray_trace(
        self,
        *,
        pupil: Literal[False],
        polarization: Literal[True],
    ) -> BatchRayTraceDirectPolarized: ...
    @overload # noqa: E301
    def open_batch_ray_trace(
        self,
        *,
        pupil: bool,
        polarization: bool,
    ) -> BatchRayTracePupilUnpolarized | BatchRayTraceDirectUnpolarized | BatchRayTracePupilPolarized | BatchRayTraceDirectPolarized: ... # noqa: E501
    # fmt: on

    def open_batch_ray_trace(self, *, pupil: bool = True, polarization: bool = False):
        """Open a new sequential batch ray trace tool.

        Parameters
        ----------
        pupil : bool
            Whether to perform the batch ray trace using normalized pupil coordinates (True)
            or direct coordinates (False).

            Default: True.

        polarization : bool
            Whether to include polarization effects in the batch ray trace.

            Default: False.

        Returns
        -------
        tool : :class:`.BatchRayTrace`
            The newly instantiated sequential batch ray trace tool object.
        """
        return SeqTools.open_batch_ray_trace(self.opsys, pupil=pupil, polarization=polarization)

    # fmt: off
    @overload
    def run_batch_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        pupil: Literal[True],
        polarization: Literal[False],
        ray_trace_type: Literal["real", "paraxial"] = "real",
        wave: Wavelength | str | int = "all",
        end_surf: Surface | str | int = "image",
        field: Field | str | int = 1,
        hx: RealMaybeArrayTy | None = None,
        hy: RealMaybeArrayTy | None = None,
        px: RealMaybeArrayTy = 0.0,
        py: RealMaybeArrayTy = 0.0,
    ) -> BatchRayTraceResults[BatchRayInterceptDataBasic]: ...
    @overload # noqa: E301
    def run_batch_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        pupil: Literal[True],
        polarization: Literal[True],
        ray_trace_type: Literal["real", "paraxial"] = "real",
        wave: Wavelength | str | int = "all",
        end_surf: Surface | str | int = "image",
        field: Field | str | int = 1,
        hx: RealMaybeArrayTy | None = None,
        hy: RealMaybeArrayTy | None = None,
        px: RealMaybeArrayTy = 0.0,
        py: RealMaybeArrayTy = 0.0,
        jx: complex | float | None = None,
        jy: complex | float | None = None,
        ex: ComplexMaybeArrayTy | None = None,
        ey: ComplexMaybeArrayTy | None = None,
        ez: ComplexMaybeArrayTy | None = None,
    ) -> BatchRayTraceResults[BatchRayInterceptDataPolarized]: ...
    @overload # noqa: E301
    def run_batch_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        pupil: Literal[False],
        polarization: Literal[False],
        ray_trace_type: Literal["real", "paraxial"] = "real",
        wave: Wavelength | str | int = "all",
        start_surf: Surface | str | int = "object",
        end_surf: Surface | str | int = "image",
        x: RealFlexTy = 0.0,
        y: RealFlexTy = 0.0,
        z: RealFlexTy = 0.0,
        l: RealMaybeArrayTy = 0.0,
        m: RealMaybeArrayTy = 0.0,
        n: RealMaybeArrayTy = 1.0,
    ) -> BatchRayTraceResults[BatchRayInterceptDataBasic]: ...
    @overload # noqa: E301
    def run_batch_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        pupil: Literal[False],
        polarization: Literal[True],
        ray_trace_type: Literal["real", "paraxial"] = "real",
        wave: Wavelength | str | int = "all",
        start_surf: Surface | str | int = "object",
        end_surf: Surface | str | int = "image",
        x: RealFlexTy = 0.0,
        y: RealFlexTy = 0.0,
        z: RealFlexTy = 0.0,
        l: RealMaybeArrayTy = 0.0,
        m: RealMaybeArrayTy = 0.0,
        n: RealMaybeArrayTy = 1.0,
        jx: complex | float | None = None,
        jy: complex | float | None = None,
    ) -> BatchRayTraceResults[BatchRayInterceptDataPolarized]: ...
    @overload # noqa: E301
    def run_batch_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        pupil: bool,
        polarization: bool,
        **kwargs,
    ) -> BatchRayTraceResults: ...
    # fmt: on

    def run_batch_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        pupil: bool = True,
        polarization: bool = False,
        **kwargs,
    ) -> BatchRayTraceResults:
        """Execute a new sequential batch ray trace with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        pupil : bool
            Whether to perform a pupil ray trace (True) or a direct ray trace (False).

            Default: True

        polarization : bool
            Whether to perform a polarized ray trace.

            Default: False

        ray_trace_type : {"real", "paraxial"}
            The type of rays to trace for the batch ray trace.

            Default: "real"

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength(s) to use for the batch ray trace.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all"

        start_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be included in the batch ray trace for a direct ray trace.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[0]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: "object"

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the batch ray trace.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: "image"

        field : :class:`.Field` | str | int
            The field(s) to use for the batch ray trace.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: 1

        hx, hy : float | int | numpy.ndarray | None
            The normalized object height in X and Y for a pupil ray trace. Both must be specified together. If both
            are specified, ``field`` defaults to -1 and is not used.

            Default: None

        px, py : float | int | numpy.ndarray
            The normalized pupil coordinates in X and Y for a pupil ray trace.

            Default: 0.0

        x, y, z : :class:`pint.Quantity` | float | int | numpy.ndarray
            The ray intersection coordinates on ``start_surf`` for a direct ray trace.

            Default: (0.0, 0.0, 0.0)

        l, m, n : float | int | numpy.ndarray
            The direction cosines in X, Y, Z for a direct ray trace.

            Default: (0.0, 0.0, 1.0)

        jx, jy : complex | float | None
            The X and Y components of the Jones vector for a polarized ray trace.

            Default: None

        ex, ey, ez : complex | float | numpy.ndarray | None
            The X, Y, and Z components of the electric field for a polarized pupil ray trace.

            Default: None

        Returns
        -------
        out : :class:`.BatchRayTraceResults`
            The results from the execution of the batch ray trace tool.
        """
        return SeqTools.run_batch_ray_trace(
            self.opsys,
            name=name,
            show_progress=show_progress,
            pupil=pupil,
            polarization=polarization,
            **kwargs,
        )

    def run_full_sequential_ray_path(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        end_surf: Surface | str | int = "image",
        pupil: bool = True,
        polarization: bool = False,
        **kwargs,
    ) -> FullSequentialRayPathResults:
        """Build stitched full ray paths by tracing from the start surface through ``end_surf``.

        This convenience method runs the batch ray trace tool repeatedly, once per requested destination surface, then
        stitches the resulting intercept points into a single ZRD-like ray container that is compatible with PyVista ray
        overlay helpers.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to show progress for each underlying batch run.

            Default: False

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the batch ray traces.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: "image"

        pupil : bool
            Whether to use normalized pupil batch tracing settings.

            Default: True

        polarization : bool
            Whether to use polarized batch tracing.

            Default: False

        **kwargs
            Additional keyword arguments forwarded to :meth:`.run_batch_ray_trace`.

        Returns
        -------
        out : :class:`.FullSequentialRayPathResults`
            Stitched full-ray-path results.
        """
        return SeqTools.run_full_sequential_ray_path(
            self.opsys,
            name=name,
            show_progress=show_progress,
            end_surf=end_surf,
            pupil=pupil,
            polarization=polarization,
            **kwargs,
        )
