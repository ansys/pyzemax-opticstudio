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

"""Non-sequential tool launchers and executors."""

import logging
from pathlib import Path
import tempfile
from typing import TYPE_CHECKING, Literal, Mapping, cast, overload

from ...enums.tools import ToolType
from ...nsc_objects import NscObject
from ...opsys import NscSystem
from ...sysdata.wavelength import Wavelength
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy
from ...versioning import AZOSVersion
from ..arghelpers import ExplicitNscRays, SourceFileOption, ZRDFileOption
from ..layout_export_common import _TY_LINE_THICK_TYPE
from ..nsc_3dview_export import Nsc3DViewExportTool
from ..nsc_layout_export_common import _TY_NSC_RAYS_COLOR_BY
from ..nsc_quick_focus import (
    NscQuickFocusTool,
)
from ..nsc_quick_focus import _TY_CRITERION_TYPE as _TY_QF_CRITERION_TYPE
from ..nsc_quick_focus import _TY_SAMPLING_TYPE as _TY_QF_SAMPLING_TYPE
from ..nsc_quick_focus import _TY_SEQUENCE_TYPE as _TY_QF_SEQUENCE_TYPE
from ..nsc_quick_focus import _TY_SNAP_TO_SEQUENCE_TYPE as _TY_QF_SNAP_TO_SEQUENCE_TYPE
from ..nsc_ray_trace import (
    NscRayTraceTool,
)
from ..nsc_sequence_selector import (
    NscSequenceGeneratorStraightThroughPathsTool,
    NscSequenceGeneratorViaRayDatabaseTool,
    _Ty_SortByType,
)
from ..nsc_shaded_model_export import _TY_OPACITY_TYPE, NscShadedModelExportTool
from ..zrd_reader import RayDatabaseReaderTool
from .base import SystemTools, Tools

if TYPE_CHECKING:
    from ..nsc_3dview_export import Nsc3DViewExportOutput
    from ..nsc_quick_focus import NscQuickFocusOutput
    from ..nsc_ray_trace import (
        NscRayTraceExplicitRaysOutput,
        NscRayTraceOutput,
        NscRayTraceSourceOutput,
        NscRayTraceZRDOutput,
    )
    from ..nsc_sequence_selector import NscSequenceGenerationOutput
    from ..nsc_shaded_model_export import NscShadedModelExportOutput

logger = logging.getLogger(__name__)


class NscTools(Tools):
    """An interface through which to open and run non-sequential mode tools on any open system."""

    @staticmethod
    def open_3d_layout_export(opsys: NscSystem | str | None = None) -> Nsc3DViewExportTool:
        """Open a new NSC 3D Layout Export tool.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.Nsc3DViewExportTool`
            The newly instantiated tool object.
        """
        return Nsc3DViewExportTool(opsys)

    @classmethod
    def run_3d_layout_export(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str = "default",
        xpixels: int = 1920,
        ypixels: int = 1080,
        zrd_file: Path | str | None = None,
        ray_filter: str | None = None,
        use_polarization: bool = False,
        fletch_rays: bool = False,
        surf_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        ray_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        color_rays_by: _TY_NSC_RAYS_COLOR_BY = "segment",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        camera_elev: ConvertableToRealScalarQuantityTy = 45,
        camera_azim: ConvertableToRealScalarQuantityTy = 35,
        camera_roll: ConvertableToRealScalarQuantityTy = -30,
    ) -> "Nsc3DViewExportOutput":
        """Execute a new non-sequential 3D view export tool with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str | None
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

        zrd_file : Path | str | None
            The ZRD file to use for the 3D view export.

            Default: None

        ray_filter : str | None
            The setting for the ray filter in the 3D view export.

            Default: None

        use_polarization : bool
            Whether to use polarization in the 3D view export.

            Default: False

        fletch_rays : bool
            Whether to fletch rays in the 3D view export.

            Default: False

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the 3D view export.

            Default: "standard"

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the 3D view export.

            Default: "standard"

        color_rays_by : {"source", "wave number", "wavelength", "segment"}
            The setting for coloring rays by source, wave number, wavelength, or segment in the 3D view export.

            Default: "segment"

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
        out : :class:`.Nsc3DViewExportOutput`
            The output of the 3D layout export execution, including metadata and utility methods for handling the
            exported image file.
        """
        with cls.open_3d_layout_export(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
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
            )

    @staticmethod
    def open_shaded_model_export(opsys: NscSystem | str | None = None) -> NscShadedModelExportTool:
        """Open a new NSC Shaded Model Export tool.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.NscShadedModelExportTool`
            The newly instantiated tool object.
        """
        return NscShadedModelExportTool(opsys)

    @classmethod
    def run_shaded_model_export(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str = "default",
        xpixels: int = 1920,
        ypixels: int = 1080,
        zrd_file: Path | str | None = None,
        ray_filter: str | None = None,
        use_polarization: bool = False,
        fletch_rays: bool = False,
        surf_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        ray_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        color_rays_by: _TY_NSC_RAYS_COLOR_BY = "segment",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        camera_elev: ConvertableToRealScalarQuantityTy = 45,
        camera_azim: ConvertableToRealScalarQuantityTy = 35,
        camera_roll: ConvertableToRealScalarQuantityTy = -30,
        opacity: _TY_OPACITY_TYPE = "50%",
        brightness: ConvertableToRealScalarQuantityTy = "50%",
    ) -> "NscShadedModelExportOutput":
        """Execute a new non-sequential shaded model export tool with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str | None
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

        zrd_file : pathlib.Path | str
            The ZRD file to use for the shaded model export.

            Default: None

        ray_filter : str
            The setting for the ray filter in the shaded model export.

            Default: None

        use_polarization : bool
            Whether to use polarization in the shaded model export.

            Default: False

        fletch_rays : bool
            Whether to fletch rays in the shaded model export.

            Default: False

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the shaded model export.

            Default: "standard"

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the shaded model export.

            Default: "standard"

        color_rays_by : {"source", "wave number", "wavelength", "segment"}
            The setting for coloring rays by source, wave number, wavelength, or segment in the shaded model export.

            Default: "segment"

        split_nsc_rays : bool
            Whether to split non-sequential component rays in the shaded model export.

            Default: False

        scatter_nsc_rays : bool
            Whether to scatter non-sequential component rays in the shaded model export.

            Default: False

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

        Returns
        -------
        out : :class:`.NscShadedModelExportOutput`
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
                opacity=opacity,
                brightness=brightness,
            )

    @staticmethod
    def open_nsc_ray_trace(opsys: NscSystem | str | None = None) -> NscRayTraceTool:
        """Open a new NSC Ray Trace tool.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.NscRayTraceTool`
            The newly instantiated tool object.
        """
        return NscRayTraceTool(opsys)

    # fmt: off
    @overload
    @classmethod
    def run_nsc_ray_trace(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_rays_per_source: int | Mapping[str, int] | None = None,
        explicit_rays: None = None,
        generate_sequences: bool | Literal["auto-grouped"] = False,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: Literal[False] = False,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> "NscRayTraceOutput": ...
    @overload # noqa: E301
    @classmethod
    def run_nsc_ray_trace(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_rays_per_source: int | Mapping[str, int] | None = None,
        explicit_rays: ExplicitNscRays | None = ...,
        generate_sequences: bool | Literal["auto-grouped"] = False,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: ZRDFileOption | Literal[True],
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> "NscRayTraceZRDOutput": ...
    @overload # noqa: E301
    @classmethod
    def run_nsc_ray_trace(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_rays_per_source: int | Mapping[str, int] | None = None,
        explicit_rays: ExplicitNscRays | None = None,
        generate_sequences: bool | Literal["auto-grouped"] = False,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: SourceFileOption,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> "NscRayTraceSourceOutput": ...
    @overload # noqa: E301
    @classmethod
    def run_nsc_ray_trace(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_rays_per_source: int | Mapping[str, int] | None = None,
        explicit_rays: ExplicitNscRays | None = ...,
        generate_sequences: bool | Literal["auto-grouped"] = False,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: str,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> "NscRayTraceZRDOutput | NscRayTraceSourceOutput": ...
    @overload # noqa: E301
    @classmethod
    def run_nsc_ray_trace(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_rays_per_source: int | Mapping[str, int] | None = None,
        explicit_rays: ExplicitNscRays,
        generate_sequences: bool | Literal["auto-grouped"] = False,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: Literal[False] = False,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> "NscRayTraceExplicitRaysOutput": ...
    @overload # noqa: E301
    @classmethod
    def run_nsc_ray_trace(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_rays_per_source: int | Mapping[str, int] | None = None,
        explicit_rays: ExplicitNscRays | None = ...,
        generate_sequences: bool | Literal["auto-grouped"] = False,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: str | bool | ZRDFileOption | SourceFileOption | Literal["default"] = False,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> "NscRayTraceOutput | NscRayTraceZRDOutput | NscRayTraceSourceOutput | NscRayTraceExplicitRaysOutput": ...
    # fmt: on

    @classmethod
    def run_nsc_ray_trace(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_rays_per_source: int | Mapping[str, int] | None = None,
        explicit_rays: ExplicitNscRays | None = None,
        generate_sequences: bool | Literal["auto-grouped"] = False,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: str | bool | ZRDFileOption | SourceFileOption | Literal["default"] = False,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> "NscRayTraceOutput | NscRayTraceZRDOutput | NscRayTraceSourceOutput | NscRayTraceExplicitRaysOutput":
        """Execute a new NSC Ray Trace with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str | None
            The optical system to run the tool on. If not given then this will default to the primary system as given
            by :attr:`.ZOS.primary_system`. If a string is given, then the system will be looked-up via the method
            :meth:`.ZOS.get_system`.

            Default: None

        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool | "auto"
            Whether to display a progress bar of the NSC Ray Trace progress. If set to "auto",
            then a progress bar will be displayed if the total number of rays to trace is
            equal to or above the threshold of 1E6 rays, or if ray splitting and / or scattering is enabled.

            Default: "auto"

        clear_detectors : bool
            Whether to clear detectors before executing the ray trace.

            Default: True

        num_rays_per_source : int | Mapping[str, int] | None
            Optional override for the number of rays to use per source object defined in the system. If given
            as an integer, all sources with launch this many rays. If specified as a mapping (for example as a
            dict) then this is interpreted as the source name to number of rays for each source - any sources
            left out from the mapping will default to using their currently defined
            :attr:`.SourceObject.num_analysis_rays`. Including the wildcard, ``"*"``, key in the mapping will
            result in any sources (excluded from the mapping) taking on the corresponding number of rays instead.

            Note that if `explicit_rays` is provided, then this argument will default to 0, such that all other
            sources are switched off by default and only the explicitly provided rays will be traced.

            Default: None, such that each source uses its currently defined :attr:`.SourceObject.num_analysis_rays`.

        explicit_rays : :class:`.ExplicitNscRays` | None
            Optional ray starting coordinates and direction cosines to include in the ray trace.

            .. warning::

                Use of this argument is recommended only for investigating a few specific rays, rather than for
                tracing a large number of rays. This is because each explicit ray is traced from its own temporary
                source ray object which is created for the purpose of the ray trace, and so performance will be
                significantly worse than using the standard source objects defined in the system.

                If you need to trace a regular pattern of rays, you can add a :class:`.SourceRayObject` to the system
                and configure it to emit the desired pattern of rays via :meth:`.SourceObject.change_array_settings`.

            Default: None

        generate_sequences : bool | "auto-grouped"
            Whether to automatically run the sequence generator tool after ray tracing to generate sequences based on
            the ray trace results. If set to "auto-grouped", then generated sequences will be automatically grouped.

            Default: False

        num_cores : int | "auto"
            Number of CPU cores to use for the ray trace.

            Default: "auto", such that it is set using ``os.cpu_count()``.

        use_pol : bool
            Whether to enable polarization calculations. This will automatically be set
            to True if `split_rays` is switched on.

            Default: False

        ignore_err : bool
            Whether errors generated by ray tracing are to be ignored.

            Default: True

        split_rays : bool
            Whether rays will split according to the interface properties.

            Default: False

        scatter_rays : bool
            Whether rays will scatter according to the scatter properties of the interface.

            Default: False

        rayfile : str | bool | :class:`.ZRDFileOption` | :class:`.SourceFileOption`
            Optional filename to which to save rays. This can be of a few different types as shown in the signature
            above. If set to ``False``, then saving rays will be switched off. If set to ``True`` then rays will be
            saved to a ZRD file with name equivalent to the lens file, by default; note that this is equivalent to
            setting this arg to a default-constructed :class:`.ZRDFileOption` instance.

            If you need to change the ZRD format type of the generated ZRD file (if saving to a ZRD), use the
            :class:`.ZRDFileOption` as that class has a ``format_type`` field for this purpose.

            Default: False

        pathfile : str | bool
            Optional filename to which to save ray paths. Similarly to `rayfile`, set this to ``False`` to switch
            path file saving off.

            Default: False

        ray_filter : str
            Optional filter to apply to ray trees when saving rays. This gets applied to each ray tree traced, and
            then only if the tree passes the given filter will it get saved to the :attr:`NscRayTraceTool.rayfile`.

            Default: None

        Returns
        -------
        out : (
            :class:`.NscRayTraceOutput` | :class:`.NscRayTraceExplicitRaysOutput` |
            :class:`.NscRayTraceZRDOutput` | :class:`.NscRayTraceSourceOutput`
        )
            Output object containing information about the ray trace.
        """
        delete_rayfile_after = False
        if generate_sequences:
            try:
                ToolType.SequenceSelector.verify_version()
            except RuntimeError as ex:
                logger.error(str(ex) + " -  generate_sequences argument will be ignored.")
                generate_sequences = False

            if generate_sequences:
                if isinstance(rayfile, SourceFileOption) or (
                    isinstance(rayfile, str) and Path(rayfile).suffix.lower() != ".zrd"
                ):
                    raise ValueError(
                        "Saving rayfile to a non-ZRD file is not supported when 'generate_sequences' is enabled; "
                        "please provide a .zrd file or set 'generate_sequences' to False"
                    )

                if not rayfile:
                    delete_rayfile_after = True
                    with tempfile.NamedTemporaryFile(suffix=".zrd") as temp_rayfile:
                        rayfile = ZRDFileOption(Path(temp_rayfile.name).name)
                    logger.info(
                        "No rayfile provided for ray trace with 'generate_sequences' enabled; using temporary "
                        "rayfile '%s' to store rays for sequence generation",
                        rayfile.filename,
                    )

        if num_rays_per_source is None and explicit_rays is not None:
            num_rays_per_source = 0  # switch off all other sources by default if explicit rays are provided

        with cls.open_nsc_ray_trace(opsys) as tool:
            out = tool.run(
                name=name,
                show_progress=show_progress,
                clear_detectors=clear_detectors,
                num_rays_per_source=num_rays_per_source,
                explicit_rays=explicit_rays,
                num_cores=num_cores,
                use_pol=use_pol,
                ignore_err=ignore_err,
                split_rays=split_rays,
                scatter_rays=scatter_rays,
                rayfile=rayfile,
                pathfile=pathfile,
                ray_filter=ray_filter,
            )

        if generate_sequences:
            zrd_out = cast("NscRayTraceZRDOutput", out)
            if not hasattr(out, "zrd_file") or not zrd_out.zrd_file.is_file():
                logger.error("Ray trace output did not generate expected ZRD file for sequence generation!")
                return out

            cls.run_sequence_generator(
                opsys,
                mode="via-ray-database",
                enable_auto_grouping=generate_sequences == "auto-grouped",
                zrd_file=zrd_out.zrd_file.name,
            )
            if delete_rayfile_after:
                zrd_out.delete_zrd()

        if hasattr(out, "_read_rays"):
            explicit_rays_out = cast("NscRayTraceExplicitRaysOutput", out)
            explicit_rays_out._read_rays()
            if explicit_rays_out._tmp_zrd.is_file():
                explicit_rays_out._tmp_zrd.unlink()

        return out

    @staticmethod
    def open_zrd_reader(opsys: NscSystem | str | None = None) -> RayDatabaseReaderTool:
        """Open a new ray database reader tool.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.RayDatabaseReaderTool`
            The newly instantiated tool object.
        """
        return RayDatabaseReaderTool(opsys)

    # fmt: off
    @overload
    @staticmethod
    def open_sequence_generator(opsys: NscSystem | str | None = None, *, mode: Literal["straight-through-paths"]) -> NscSequenceGeneratorStraightThroughPathsTool: ... # noqa: E501
    @overload
    @staticmethod
    def open_sequence_generator(opsys: NscSystem | str | None = None, *, mode: Literal["via-ray-database"]) -> NscSequenceGeneratorViaRayDatabaseTool: ... # noqa: E501
    @overload
    @staticmethod
    def open_sequence_generator(opsys: NscSystem | str | None = None, *, mode: Literal["straight-through-paths", "via-ray-database"]) -> NscSequenceGeneratorStraightThroughPathsTool | NscSequenceGeneratorViaRayDatabaseTool: ... # noqa: E501
    # fmt: on

    @staticmethod
    def open_sequence_generator(
        opsys: NscSystem | str | None = None,
        *,
        mode: Literal["straight-through-paths", "via-ray-database"] = "straight-through-paths",
    ):
        """Open a new NSC Sequence Generator tool.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        mode : {"straight-through-paths", "via-ray-database"}
            The mode for the sequence generator tool to open, which determines the method by which sequences are
            generated.

            Default: "straight-through-paths"

        Returns
        -------
        tool : :class:`.NscSequenceGeneratorStraightThroughPathsTool` |
            :class:`.NscSequenceGeneratorViaRayDatabaseTool`
            The newly instantiated tool object.
        """
        if mode == "straight-through-paths":
            return NscSequenceGeneratorStraightThroughPathsTool(opsys)
        elif mode == "via-ray-database":
            return NscSequenceGeneratorViaRayDatabaseTool(opsys)
        else:
            raise ValueError(
                f"Invalid mode '{mode}' for sequence generator tool; must be "
                "'straight-through-paths' or 'via-ray-database'"
            )

    # fmt: off
    @overload
    @classmethod
    def run_sequence_generator(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        mode: Literal["straight-through-paths"],
        clear_existing: bool = True,
        enable_auto_grouping: bool = True,
        add_to_group: str | None = None,
        end_with_detector: bool = False,
    ) -> "NscSequenceGenerationOutput": ...
    @overload # noqa: E301
    @classmethod
    def run_sequence_generator(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        mode: Literal["via-ray-database"],
        enable_auto_grouping: bool = True,
        add_to_group: str | None = None,
        zrd_file: str | Path = "default",
        ray_filter: str | None = None,
        relative_min_flux: float = 0.0,
        sort_by: _Ty_SortByType = "TotalEndingFlux",
    ) -> "NscSequenceGenerationOutput": ...
    @overload # noqa: E301
    @classmethod
    def run_sequence_generator(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        mode: Literal["straight-through-paths", "via-ray-database"],
        clear_existing: bool = True,
        enable_auto_grouping: bool = True,
        add_to_group: str | None = None,
        **kwargs,
    ) -> "NscSequenceGenerationOutput": ...
    # fmt: on

    @classmethod
    def run_sequence_generator(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        mode: Literal["straight-through-paths", "via-ray-database"] = "straight-through-paths",
        clear_existing: bool = True,
        enable_auto_grouping: bool = True,
        add_to_group: str | None = None,
        **kwargs,
    ) -> "NscSequenceGenerationOutput":
        """Execute a new sequence generation tool with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str | None
            The optical system to run the tool on. If not given then this will default to the primary system as given
            by :attr:`.ZOS.primary_system`. If a string is given, then the system will be looked-up via the method
            :meth:`.ZOS.get_system`.

            Default: None

        name : str
            Name to assign to the resulting output object.

            Default: None

        mode : {"straight-through-paths", "via-ray-database"}
            The mode for the sequence generator tool to open, which determines the method by which sequences are
            generated.

            Default: "straight-through-paths"

        show_progress : bool
            Whether to display a progress bar of the sequence generation tool progress.

            Default: False

        clear_existing : bool
            Whether to clear existing sequences and groups before generation.

            Default: True

        enable_auto_grouping : bool | None
            Whether to automatically group the generated sequences.

            Default: True

        add_to_group : str | None
            The name of an existing group to add generated sequences to. If the specified group does not
            exist, a new group with the specified name will be created and the generated sequences will be
            added to it.

            If ``enable_auto_grouping`` is set to ``True``, the ``add_to_group`` setting will be ignored.

            Default: None

        kwargs : Keyword Arguments
            Additional keyword arguments for the selected generation mode. For ``mode="straight-through-paths"``,
            ``end_with_detector`` defaults to False. For ``mode="via-ray-database"``, ``zrd_file`` defaults to
            "default", ``ray_filter`` defaults to None, ``relative_min_flux`` defaults to 0.0, and ``sort_by``
            defaults to "TotalEndingFlux".

        Returns
        -------
        out : :class:`.NscSequenceGenerationOutput`
            The output of the sequence generation execution.
        """
        if enable_auto_grouping or add_to_group is not None:
            from ...launcher import get_zos

            if get_zos().version < AZOSVersion("25R2.04"):
                logger.error(
                    "Auto-grouping and manual grouping options for sequence selector tool require "
                    "AZOS version 25R2.04 or higher; disabling grouping options"
                )
                enable_auto_grouping = None  # pyright: ignore[reportAssignmentType]
                add_to_group = None

        match mode:
            case "straight-through-paths":
                kwargs.setdefault("end_with_detector", False)
            case "via-ray-database":
                kwargs.setdefault("zrd_file", "default")
                kwargs.setdefault("ray_filter", None)
                kwargs.setdefault("relative_min_flux", 0.0)
                kwargs.setdefault("sort_by", "TotalEndingFlux")
            case _:
                raise ValueError(
                    f"Invalid mode '{mode}' for sequence generator tool; must be "
                    "'straight-through-paths' or 'via-ray-database'"
                )

        with cls.open_sequence_generator(opsys, mode=mode) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                clear_existing=clear_existing,
                enable_auto_grouping=enable_auto_grouping,
                add_to_group=add_to_group,
                **kwargs,
            )

    @staticmethod
    def open_quick_focus(opsys: NscSystem | str | None = None) -> NscQuickFocusTool:
        """Open a new NSC quick focus tool.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str
            The optical system to open the tool on. If not given then this will default to the primary system as
            given by :attr:`.ZOS.primary_system`.

        Returns
        -------
        tool : :class:`.NscQuickFocusTool`
            The newly instantiated NSC quick focus tool object.
        """
        return NscQuickFocusTool(opsys)

    @classmethod
    def run_quick_focus(
        cls,
        opsys: NscSystem | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        detector: NscObject | str | int | None = None,
        sequence: _TY_QF_SEQUENCE_TYPE | None = None,
        snap_to_sequence: _TY_QF_SNAP_TO_SEQUENCE_TYPE | None = None,
        enable_first_ray_snapping: bool = False,
        criterion: _TY_QF_CRITERION_TYPE = "spot",
        wavelength: Wavelength | str | int | Literal["all"] = "all",
        sampling: _TY_QF_SAMPLING_TYPE | str = 257,
    ) -> "NscQuickFocusOutput":
        """Execute a new NSC quick focus tool with the specified settings.

        Parameters
        ----------
        opsys : :class:`.NscSystem` | str | None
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

        detector : :class:`.NscObject` | str | int | None
            Detector to use in the calculation.

            This can be given as:
                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Default: None, such that the tool automatically selects the first suitable detector in the system.

        sequence : :class:`.NscSequence` | :class:`.NscSequenceGroup` | str | int | None
            The sequence, or sequence group, to use for the quick focus.

            Default: None, such that the tool automatically selects the first suitable sequence group or sequence
            for the selected detector.

        snap_to_sequence : :class:`.NscSequence` | str | int | None
            Which sequence within the selected group (if a group is selected) to snap the detector rotation to. If a
            single sequence is selected, then this will automatically snap to that sequence.

            Default: None, such that the tool automatically selects the appropriate sequence within the group.

        enable_first_ray_snapping : bool
            Whether to enable first ray snapping during the quick focus.

            Default: False

        criterion : {"spot", "xspot", "yspot"}
            The optimization criterion.

            Options are:

            - "spot": Spot size radial (default)
            - "xspot": Spot size X only
            - "yspot": Spot size Y only

            Default: "spot" (the radial spot size).

        wavelength : :class:`Wavelength` | str | int | {"all"}
            The wavelength to use for the quick focus. Use "all" to indicate all wavelengths.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", indicating all wavelengths will be used.

        sampling : int | str
            The sampling to use for the quick focus.

            Can be any of: 257, 513, 1025, 2049, 4097, 8193, 16385, 32769, 65537, 131073.

            Default: 257

        Returns
        -------
        out : :class:`NscQuickFocusOutput`
            The result of the quick focus operation.
        """
        with cls.open_quick_focus(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                detector=detector,
                sequence=sequence,
                snap_to_sequence=snap_to_sequence,
                enable_first_ray_snapping=enable_first_ray_snapping,
                criterion=criterion,
                wavelength=wavelength,
                sampling=sampling,
            )


class NscSystemTools(SystemTools[NscSystem]):
    """An interface through which to open and run non-sequential mode tools on a specific system."""

    def __init__(self, opsys: NscSystem):
        """Initialize an interface instance for a specific optical system."""
        super().__init__(opsys)

    def open_3d_layout_export(self) -> Nsc3DViewExportTool:
        """Open a new NSC 3D Layout Export tool.

        Returns
        -------
        tool : :class:`.Nsc3DViewExportTool`
            The newly instantiated tool object.
        """
        return Nsc3DViewExportTool(self.opsys)

    def run_3d_layout_export(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str = "default",
        xpixels: int = 1920,
        ypixels: int = 1080,
        zrd_file: Path | str | None = None,
        ray_filter: str | None = None,
        use_polarization: bool = False,
        fletch_rays: bool = False,
        surf_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        ray_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        color_rays_by: _TY_NSC_RAYS_COLOR_BY = "segment",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        camera_elev: ConvertableToRealScalarQuantityTy = 45,
        camera_azim: ConvertableToRealScalarQuantityTy = 35,
        camera_roll: ConvertableToRealScalarQuantityTy = -30,
    ) -> "Nsc3DViewExportOutput":
        """Execute a new non-sequential 3D view export tool with the specified settings.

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

        zrd_file : Path | str | None
            The ZRD file to use for the 3D view export.

            Default: None

        ray_filter : str | None
            The setting for the ray filter in the 3D view export.

            Default: None

        use_polarization : bool
            Whether to use polarization in the 3D view export.

            Default: False

        fletch_rays : bool
            Whether to fletch rays in the 3D view export.

            Default: False

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the 3D view export.

            Default: "standard"

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the 3D view export.

            Default: "standard"

        color_rays_by : {"source", "wave number", "wavelength", "segment"}
            The setting for coloring rays by source, wave number, wavelength, or segment in the 3D view export.

            Default: "segment"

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
        out : :class:`.Nsc3DViewExportOutput`
            The output of the 3D layout export execution, including metadata and utility methods for handling the
            exported image file.
        """
        return NscTools.run_3d_layout_export(
            self.opsys,
            name=name,
            show_progress=show_progress,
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
        )

    def open_shaded_model_export(self) -> NscShadedModelExportTool:
        """Open a new NSC Shaded Model Export tool.

        Returns
        -------
        tool : :class:`.NscShadedModelExportTool`
            The newly instantiated tool object.
        """
        return NscShadedModelExportTool(self.opsys)

    def run_shaded_model_export(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str = "default",
        xpixels: int = 1920,
        ypixels: int = 1080,
        zrd_file: Path | str | None = None,
        ray_filter: str | None = None,
        use_polarization: bool = False,
        fletch_rays: bool = False,
        surf_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        ray_line_thickness: _TY_LINE_THICK_TYPE = "standard",
        color_rays_by: _TY_NSC_RAYS_COLOR_BY = "segment",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        camera_elev: ConvertableToRealScalarQuantityTy = 45,
        camera_azim: ConvertableToRealScalarQuantityTy = 35,
        camera_roll: ConvertableToRealScalarQuantityTy = -30,
        opacity: _TY_OPACITY_TYPE = "50%",
        brightness: ConvertableToRealScalarQuantityTy = "50%",
    ) -> "NscShadedModelExportOutput":
        """Execute a new non-sequential shaded model export tool with the specified settings.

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

        zrd_file : pathlib.Path | str
            The ZRD file to use for the shaded model export.

            Default: None

        ray_filter : str
            The setting for the ray filter in the shaded model export.

            Default: None

        use_polarization : bool
            Whether to use polarization in the shaded model export.

            Default: False

        fletch_rays : bool
            Whether to fletch rays in the shaded model export.

            Default: False

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the shaded model export.

            Default: "standard"

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the shaded model export.

            Default: "standard"

        color_rays_by : {"source", "wave number", "wavelength", "segment"}
            The setting for coloring rays by source, wave number, wavelength, or segment in the shaded model export.

            Default: "segment"

        split_nsc_rays : bool
            Whether to split non-sequential component rays in the shaded model export.

            Default: False

        scatter_nsc_rays : bool
            Whether to scatter non-sequential component rays in the shaded model export.

            Default: False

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

        Returns
        -------
        out : :class:`.NscShadedModelExportOutput`
            The output of the shaded model export execution, including metadata and utility methods for handling the
            exported image file.
        """
        return NscTools.run_shaded_model_export(
            self.opsys,
            name=name,
            show_progress=show_progress,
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
            opacity=opacity,
            brightness=brightness,
        )

    def open_nsc_ray_trace(self) -> NscRayTraceTool:
        """Open a new NSC Ray Trace tool.

        Returns
        -------
        tool : :class:`.NscRayTraceTool`
            The newly instantiated tool object.
        """
        return NscTools.open_nsc_ray_trace(self.opsys)

    # fmt: off
    @overload
    def run_nsc_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_rays_per_source: int | Mapping[str, int] | None = None,
        explicit_rays: None = None,
        generate_sequences: bool | Literal["auto-grouped"] = False,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: Literal[False] = False,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> "NscRayTraceOutput": ...
    @overload # noqa: E301
    def run_nsc_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_rays_per_source: int | Mapping[str, int] | None = None,
        explicit_rays: ExplicitNscRays | None = ...,
        generate_sequences: bool | Literal["auto-grouped"] = False,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: ZRDFileOption | Literal[True],
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> "NscRayTraceZRDOutput": ...
    @overload # noqa: E301
    def run_nsc_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_rays_per_source: int | Mapping[str, int] | None = None,
        explicit_rays: ExplicitNscRays | None = None,
        generate_sequences: bool | Literal["auto-grouped"] = False,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: SourceFileOption,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> "NscRayTraceSourceOutput": ...
    @overload # noqa: E301
    def run_nsc_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_rays_per_source: int | Mapping[str, int] | None = None,
        explicit_rays: ExplicitNscRays | None = ...,
        generate_sequences: bool | Literal["auto-grouped"] = False,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: str,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> "NscRayTraceZRDOutput | NscRayTraceSourceOutput": ...
    @overload # noqa: E301
    def run_nsc_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_rays_per_source: int | Mapping[str, int] | None = None,
        explicit_rays: ExplicitNscRays,
        generate_sequences: bool | Literal["auto-grouped"] = False,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: Literal[False] = False,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> "NscRayTraceExplicitRaysOutput": ...
    @overload # noqa: E301
    def run_nsc_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_rays_per_source: int | Mapping[str, int] | None = None,
        explicit_rays: ExplicitNscRays | None = ...,
        generate_sequences: bool | Literal["auto-grouped"] = False,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: str | bool | ZRDFileOption | SourceFileOption | Literal["default"] = False,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> "NscRayTraceOutput | NscRayTraceZRDOutput | NscRayTraceSourceOutput | NscRayTraceExplicitRaysOutput": ...
    # fmt: on

    def run_nsc_ray_trace(
        self,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_rays_per_source: int | Mapping[str, int] | None = None,
        explicit_rays: ExplicitNscRays | None = None,
        generate_sequences: bool | Literal["auto-grouped"] = False,
        num_cores: int | Literal["auto"] = "auto",
        use_pol: bool = False,
        ignore_err: bool = True,
        split_rays: bool = False,
        scatter_rays: bool = False,
        rayfile: str | bool | ZRDFileOption | SourceFileOption | Literal["default"] = False,
        pathfile: str | bool = False,
        ray_filter: str | None = None,
    ) -> "NscRayTraceOutput | NscRayTraceZRDOutput | NscRayTraceSourceOutput | NscRayTraceExplicitRaysOutput":
        """Execute a new NSC Ray Trace with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool | "auto"
            Whether to display a progress bar of the NSC Ray Trace progress. If set to "auto",
            then a progress bar will be displayed if the total number of rays to trace is
            equal to or above the threshold of 1E6 rays, or if ray splitting and / or scattering is enabled.

            Default: "auto"

        clear_detectors : bool
            Whether to clear detectors before executing the ray trace.

            Default: True

        num_rays_per_source : int | Mapping[str, int] | None
            Optional override for the number of rays to use per source object defined in the system. If given
            as an integer, all sources with launch this many rays. If specified as a mapping (for example as a
            dict) then this is interpreted as the source name to number of rays for each source - any sources
            left out from the mapping will default to using their currently defined
            :attr:`.SourceObject.num_analysis_rays`. Including the wildcard, ``"*"``, key in the mapping will
            result in any sources (excluded from the mapping) taking on the corresponding number of rays instead.

            Note that if `explicit_rays` is provided, then this argument will default to 0, such that all other
            sources are switched off by default and only the explicitly provided rays will be traced.

            Default: None, such that each source uses its currently defined :attr:`.SourceObject.num_analysis_rays`.

        explicit_rays : :class:`.ExplicitNscRays` | None
            Optional ray starting coordinates and direction cosines to include in the ray trace.

            .. warning::

                Use of this argument is recommended only for investigating a few specific rays, rather than for
                tracing a large number of rays. This is because each explicit ray is traced from its own temporary
                source ray object which is created for the purpose of the ray trace, and so performance will be
                significantly worse than using the standard source objects defined in the system.

                If you need to trace a regular pattern of rays, you can add a :class:`.SourceRayObject` to the system
                and configure it to emit the desired pattern of rays via :meth:`.SourceObject.change_array_settings`.

            Default: None

        generate_sequences : bool | "auto-grouped"
            Whether to automatically run the sequence generator tool after ray tracing to generate sequences based on
            the ray trace results. If set to "auto-grouped", then generated sequences will be automatically grouped.

            Default: False

        num_cores : int | "auto"
            Number of CPU cores to use for the ray trace.

            Default: "auto", such that it is set using ``os.cpu_count()``.

        use_pol : bool
            Whether to enable polarization calculations. This will automatically be set
            to True if `split_rays` is switched on.

            Default: False

        ignore_err : bool
            Whether errors generated by ray tracing are to be ignored.

            Default: True

        split_rays : bool
            Whether rays will split according to the interface properties.

            Default: False

        scatter_rays : bool
            Whether rays will scatter according to the scatter properties of the interface.

            Default: False

        rayfile : str | bool | :class:`.ZRDFileOption` | :class:`.SourceFileOption`
            Optional filename to which to save rays. This can be of a few different types as shown in the signature
            above. If set to ``False``, then saving rays will be switched off. If set to ``True`` then rays will be
            saved to a ZRD file with name equivalent to the lens file, by default; note that this is equivalent to
            setting this arg to a default-constructed :class:`.ZRDFileOption` instance.

            If you need to change the ZRD format type of the generated ZRD file (if saving to a ZRD), use the
            :class:`.ZRDFileOption` as that class has a ``format_type`` field for this purpose.

            Default: False

        pathfile : str | bool
            Optional filename to which to save ray paths. Similarly to `rayfile`, set this to ``False`` to switch
            path file saving off.

            Default: False

        ray_filter : str
            Optional filter to apply to ray trees when saving rays. This gets applied to each ray tree traced, and
            then only if the tree passes the given filter will it get saved to the :attr:`NscRayTraceTool.rayfile`.

            Default: None

        Returns
        -------
        out : (
            :class:`.NscRayTraceOutput` | :class:`.NscRayTraceExplicitRaysOutput` |
            :class:`.NscRayTraceZRDOutput` | :class:`.NscRayTraceSourceOutput`
        )
            Output object containing information about the ray trace.
        """
        return NscTools.run_nsc_ray_trace(
            self.opsys,
            name=name,
            show_progress=show_progress,
            clear_detectors=clear_detectors,
            num_rays_per_source=num_rays_per_source,
            explicit_rays=explicit_rays,
            generate_sequences=generate_sequences,
            num_cores=num_cores,
            use_pol=use_pol,
            ignore_err=ignore_err,
            split_rays=split_rays,
            scatter_rays=scatter_rays,
            rayfile=rayfile,
            pathfile=pathfile,
            ray_filter=ray_filter,
        )

    def open_zrd_reader(self) -> RayDatabaseReaderTool:
        """Open a new ray database reader tool.

        Returns
        -------
        tool : :class:`.RayDatabaseReaderTool`
            The newly instantiated tool object.
        """
        return NscTools.open_zrd_reader(self.opsys)

    # fmt: off
    @overload
    def open_sequence_generator(self, *, mode: Literal["straight-through-paths"]) -> NscSequenceGeneratorStraightThroughPathsTool: ... # noqa: E501
    @overload
    def open_sequence_generator(self, *, mode: Literal["via-ray-database"]) -> NscSequenceGeneratorViaRayDatabaseTool: ... # noqa: E501
    @overload
    def open_sequence_generator(self, *, mode: Literal["straight-through-paths", "via-ray-database"]) -> NscSequenceGeneratorStraightThroughPathsTool | NscSequenceGeneratorViaRayDatabaseTool: ... # noqa: E501
    # fmt: on

    def open_sequence_generator(
        self,
        *,
        mode: Literal["straight-through-paths", "via-ray-database"] = "straight-through-paths",
    ):
        """Open a new NSC Sequence Generator tool.

        Parameters
        ----------
        mode : {"straight-through-paths", "via-ray-database"}
            The mode for the sequence generator tool to open, which determines the method by which sequences are
            generated.

            Default: "straight-through-paths"

        Returns
        -------
        tool : :class:`.NscSequenceGeneratorStraightThroughPathsTool` |
            :class:`.NscSequenceGeneratorViaRayDatabaseTool`
            The newly instantiated tool object.
        """
        return NscTools.open_sequence_generator(self.opsys, mode=mode)

    # fmt: off
    @overload
    def run_sequence_generator(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        mode: Literal["straight-through-paths"],
        clear_existing: bool = True,
        enable_auto_grouping: bool = True,
        add_to_group: str | None = None,
        end_with_detector: bool = False,
    ) -> "NscSequenceGenerationOutput": ...
    @overload # noqa: E301
    def run_sequence_generator(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        mode: Literal["via-ray-database"],
        enable_auto_grouping: bool = True,
        add_to_group: str | None = None,
        zrd_file: str | Path = "default",
        ray_filter: str | None = None,
        relative_min_flux: float = 0.0,
        sort_by: _Ty_SortByType = "TotalEndingFlux",
    ) -> "NscSequenceGenerationOutput": ...
    @overload # noqa: E301
    def run_sequence_generator(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        mode: Literal["straight-through-paths", "via-ray-database"],
        clear_existing: bool = True,
        enable_auto_grouping: bool = True,
        add_to_group: str | None = None,
        **kwargs,
    ) -> "NscSequenceGenerationOutput": ...
    # fmt: on

    def run_sequence_generator(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        mode: Literal["straight-through-paths", "via-ray-database"] = "straight-through-paths",
        clear_existing: bool = True,
        enable_auto_grouping: bool = True,
        add_to_group: str | None = None,
        **kwargs,
    ) -> "NscSequenceGenerationOutput":
        """Execute a new sequence generation tool with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        mode : {"straight-through-paths", "via-ray-database"}
            The mode for the sequence generator tool to open, which determines the method by which sequences are
            generated.

            Default: "straight-through-paths"

        show_progress : bool
            Whether to display a progress bar of the sequence generation tool progress.

            Default: False

        clear_existing : bool
            Whether to clear existing sequences and groups before generation.

            Default: True

        enable_auto_grouping : bool | None
            Whether to automatically group the generated sequences.

            Default: True

        add_to_group : str | None
            The name of an existing group to add generated sequences to. If the specified group does not
            exist, a new group with the specified name will be created and the generated sequences will be
            added to it.

            If ``enable_auto_grouping`` is set to ``True``, the ``add_to_group`` setting will be ignored.

            Default: None

        kwargs : Keyword Arguments
            Additional keyword arguments for the selected generation mode. For ``mode="straight-through-paths"``,
            ``end_with_detector`` defaults to False. For ``mode="via-ray-database"``, ``zrd_file`` defaults to
            "default", ``ray_filter`` defaults to None, ``relative_min_flux`` defaults to 0.0, and ``sort_by``
            defaults to "TotalEndingFlux".

        Returns
        -------
        out : :class:`.NscSequenceGenerationOutput`
            The output of the sequence generation execution.
        """
        return NscTools.run_sequence_generator(
            self.opsys,
            name=name,
            show_progress=show_progress,
            mode=mode,
            clear_existing=clear_existing,
            enable_auto_grouping=enable_auto_grouping,
            add_to_group=add_to_group,
            **kwargs,
        )

    def open_quick_focus(self) -> NscQuickFocusTool:
        """Open a new NSC quick focus tool.

        Returns
        -------
        tool : :class:`.NscQuickFocusTool`
            The newly instantiated NSC quick focus tool object.
        """
        return NscQuickFocusTool(self.opsys)

    def run_quick_focus(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        detector: NscObject | str | int | None = None,
        sequence: _TY_QF_SEQUENCE_TYPE | None = None,
        snap_to_sequence: _TY_QF_SNAP_TO_SEQUENCE_TYPE | None = None,
        enable_first_ray_snapping: bool = False,
        criterion: _TY_QF_CRITERION_TYPE = "spot",
        wavelength: Wavelength | str | int | Literal["all"] = "all",
        sampling: _TY_QF_SAMPLING_TYPE | str = 257,
    ) -> "NscQuickFocusOutput":
        """Execute a new NSC quick focus tool with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        detector : :class:`.NscObject` | str | int | None
            Detector to use in the calculation.

            This can be given as:
                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Default: None, such that the tool automatically selects the first suitable detector in the system.

        sequence : :class:`.NscSequence` | :class:`.NscSequenceGroup` | str | int | None
            The sequence, or sequence group, to use for the quick focus.

            Default: None, such that the tool automatically selects the first suitable sequence group or sequence
            for the selected detector.

        snap_to_sequence : :class:`.NscSequence` | str | int | None
            Which sequence within the selected group (if a group is selected) to snap the detector rotation to. If a
            single sequence is selected, then this will automatically snap to that sequence.

            Default: None, such that the tool automatically selects the appropriate sequence within the group.

        enable_first_ray_snapping : bool
            Whether to enable first ray snapping during the quick focus.

            Default: False

        criterion : {"spot", "xspot", "yspot"}
            The optimization criterion.

            Options are:

            - "spot": Spot size radial (default)
            - "xspot": Spot size X only
            - "yspot": Spot size Y only

            Default: "spot" (the radial spot size).

        wavelength : :class:`Wavelength` | str | int | {"all"}
            The wavelength to use for the quick focus. Use "all" to indicate all wavelengths.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", indicating all wavelengths will be used.

        sampling : int | str
            The sampling to use for the quick focus.

            Can be any of: 257, 513, 1025, 2049, 4097, 8193, 16385, 32769, 65537, 131073.

            Default: 257

        Returns
        -------
        out : :class:`NscQuickFocusOutput`
            The result of the quick focus operation.
        """
        return NscTools.run_quick_focus(
            self.opsys,
            name=name,
            show_progress=show_progress,
            detector=detector,
            sequence=sequence,
            snap_to_sequence=snap_to_sequence,
            enable_first_ray_snapping=enable_first_ray_snapping,
            criterion=criterion,
            wavelength=wavelength,
            sampling=sampling,
        )
