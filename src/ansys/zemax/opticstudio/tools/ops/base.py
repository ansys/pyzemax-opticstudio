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

"""Generic tools launchers and executors."""

import importlib
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Generic, Literal, cast, overload
import weakref

from ..._typing import TypeVar
from ...enums.tools import ToolType
from ...env import tighten_log_level
from ...nsc_objects import NscObject
from ...opsys import NscSystem, SeqSystem
from ...surfaces import Surface
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy
from ...utilities.net import raise_if_owner_destroyed
from ..export_to_cad import ExportToCADTool
from ..export_to_speos_whitebox import ExportToSpeosWhiteboxTool
from ..file_manager import FileManager, ProjectToFileConverter
from ..optimize.global_search import _TY_FILTERING_LEVEL, GlobalSearchOptimizationTool
from ..optimize.hammer import HammerOptimizationTool
from ..optimize.local import _TY_OPT_ALG_TYPE, LocalOptimizationTool
from ..shaded_model_visualization_export import ShadedModelVisualizationExportTool
from ..tool import Tool
from ..zar import CreateZARTool, RestoreZARTool
from ..zprj import CreateZPRJTool, RestoreZPRJTool

if TYPE_CHECKING:
    from ...results.outputs.tools.export_to_cad import ExportToCADOutput
    from ...results.outputs.tools.export_to_speos_whitebox import ExportToSpeosWhiteboxOutput
    from ...results.outputs.tools.file_manager import ConvertProjectToFileOutput, FileManagerOutput
    from ...results.outputs.tools.optimize.global_search import GlobalSearchOptimizationOutput
    from ...results.outputs.tools.optimize.local import HammerOptimizationOutput, LocalOptimizationOutput
    from ...results.outputs.tools.shaded_model_visualization_export import ShadedModelVisualizationExportOutput
    from ...results.outputs.tools.zar import CreateArchiveOutput, RestoreArchiveOutput
    from ...results.outputs.tools.zprj import CreateProjectArchiveOutput, RestoreProjectArchiveOutput

logger = logging.getLogger(__name__)

T_SystemType = TypeVar("T_SystemType", SeqSystem, NscSystem)


class Tools:
    """An interface through which to open and run tools on any open optical system."""

    __specialized: dict[ToolType, tuple[str, str]] = {
        ToolType.NSCRayTrace: ("nsc_ray_trace.NscRayTraceTool", "nsc_ray_trace"),
        ToolType.RayDatabaseReader: ("zrd_reader.RayDatabaseReaderTool", "zrd_reader"),
        ToolType.QuickFocus: ("seq_quick_focus.SeqQuickFocusTool", "quick_focus"),
        ToolType.NSCQuickFocus: ("nsc_quick_focus.NscQuickFocusTool", "quick_focus"),
        ToolType.CreateZAR: ("zar.CreateZARTool", "zar_creator"),
        ToolType.RestoreZAR: ("zar.RestoreZARTool", "zar_restorer"),
        ToolType.ShadedModelVisualizationExport: (
            "shaded_model_visualization_export.ShadedModelVisualizationExportTool",
            "shaded_model_visualization_export",
        ),
        ToolType.SequenceSelector: (
            "nsc_sequence_selector.NscSequenceGeneratorViaRayDatabaseTool",
            "sequence_generator",
        ),
        ToolType.CreateProject: ("zprj.CreateZPRJTool", "zprj_creator"),
        ToolType.RestoreProject: ("zprj.RestoreZPRJTool", "zprj_restorer"),
        ToolType.FileManager: ("file_manager.FileManager", "file_manager"),
        ToolType.ProjectToFileConverter: ("file_manager.ProjectToFileConverter", "project_to_file_converter"),
        ToolType.ExportCAD: ("export_to_cad.ExportToCADTool", "export_to_cad"),
        ToolType.ExportToSpeosWhitebox: (
            "export_to_speos_whitebox.ExportToSpeosWhiteboxTool",
            "export_to_speos_whitebox",
        ),
        ToolType.LocalOptimization: ("optimize.local.LocalOptimizationTool", "local_optimization"),
        ToolType.HammerOptimization: ("optimize.hammer.HammerOptimizationTool", "hammer_optimization"),
        ToolType.GlobalOptimization: ("optimize.global_search.GlobalSearchOptimizationTool", "global_optimization"),
    }

    @classmethod
    def open(cls, tool_type: ToolType | str, opsys: T_SystemType | str | None = None):
        """Open a new tool of the specified type.

        Use :meth:`.Tool.close` to close the returned tool object once you
        are finished with it. Alternatively, and the recommended way, call this method
        using a context manager (i.e. the ``with`` statement), which will ensure that the tool is
        properly closed after use, even if exceptions are raised while using the tool.

        .. note::

            This is a generic, catch-all method for opening any tool type; returning
            a base :class:`.Tool` instance. If a specific method exists for the tool
            type you need, then you may prefer to use that as you will then get a more
            tailored API for that tool. For example, to open a NSC Ray Trace tool you
            should use :meth:`.NscTools.open_nsc_ray_trace` instead of calling this
            method with the corresponding type specified.

        Parameters
        ----------
        tool_type : :class:`.ToolType` | str
            The type of tool to open.

        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.Tool`
            The newly instantiated tool object.
        """
        if isinstance(tool_type, str):
            tool_type = getattr(ToolType, tool_type)
        if not isinstance(tool_type, ToolType):
            raise TypeError("Expected tool_type to be of type ToolType or str.")
        if spec := cls.__specialized.get(tool_type):
            qualcls, intername = spec
            logger.warning(
                "A specialized Tool class exists for %s, automatically redirecting "
                "to this. Note that you can use the specific open_%s and run_%s methods, instead "
                "of the generic open and run methods, to get, e.g., better auto-complete "
                "suggestions (and to avoid seeing this warning).",
                tool_type.name,
                intername,
                intername,
            )
            mod_name, class_name = qualcls.rsplit(".", 1)
            module = importlib.import_module(f"ansys.zemax.opticstudio.tools.{mod_name}")
            return getattr(module, class_name)(opsys)

        return Tool(tool_type, opsys=opsys)

    @classmethod
    def run(cls, tool_type: ToolType | str, opsys: T_SystemType | str | None = None, **kwargs):
        """Execute a new tool of the specified type, with settings given via keyword arguments.

        .. note::

            This is a generic, catch-all method for running any tool type. If a specific method
            exists for the tool type you need, then you may prefer to use that as you will then
            get a more tailored API for that tool. For example, to run a NSC Ray Trace tool you
            should call :meth:`.NscTools.run_nsc_ray_trace` instead of calling this method with
            the corresponding type specified.

        Parameters
        ----------
        tool_type : :class:`.ToolType` | str
            The type of tool to open.

        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        kwargs : Keyword Arguments
            Settings to pass to the tool before execution.
        """
        with cls.open(tool_type, opsys=opsys) as tool:
            return tool.run(**kwargs)

    @staticmethod
    def open_export_to_cad(opsys: T_SystemType | str | None = None) -> ExportToCADTool:
        """Open a new Export CAD tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.ExportToCADTool`
            The newly instantiated tool object.
        """
        return ExportToCADTool(opsys)

    @classmethod
    def run_export_to_cad(
        cls,
        opsys: T_SystemType | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str = "default",
        file_type: Literal["step", "iges", "sat", "stl"] = "step",
        configuration_mode: Literal["current", "single", "all-by-file", "all-by-layer", "all-at-once"] = "current",
        configuration: int | None = None,
        first_comp: Surface | NscObject | str | int | Literal["auto"] = "auto",
        last_comp: Surface | NscObject | str | int | Literal["auto"] = "auto",
        wavelength: int | Literal["all"] = "all",
        field: int | Literal["all"] = "all",
        num_rays: int = 32,
        ray_pattern: Literal[
            "xy-fan",
            "x-fan",
            "y-fan",
            "ring",
            "list",
            "random",
            "grid",
            "solid-ring",
            "solid-beam",
        ] = "xy-fan",
        ray_layer: int = 1,
        lens_layer: int = 0,
        delete_vignetted: bool = True,
        surfaces_as_solids: bool = True,
        export_dummy_surfaces: bool = False,
        dummy_thickness: ConvertableToRealScalarQuantityTy = 1.0,
        spline_segments: int = 32,
        tolerance: ConvertableToRealScalarQuantityTy = 1e-4,
        angular_tolerance: Literal["low", "medium", "high", "presentation"] = "medium",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        use_polarization: bool = False,
        ray_filter: str = "",
        auto_name_faces: bool = False,
        file_version: str = "current",
        export_ray_footprint: bool = False,
        ray_footprint_layer: int = 0,
        export_chief_ray: bool = False,
    ) -> "ExportToCADOutput":
        """Execute a new Export CAD tool with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the tool progress.

            Default: False

        output_file : pathlib.Path | str
            The path of the exported CAD file. If set to ``"default"``, the output file will be based on the
            current system file path. If no file extension is specified, the extension is determined from
            ``file_type``.

            Default: "default"

        file_type : {'step', 'iges', 'sat', 'stl'}
            The output CAD file type.

            Default: "step"

        configuration_mode : {'current', 'single', 'all-by-file', 'all-by-layer', 'all-at-once'}
            The configuration export mode. If ``configuration_mode`` is ``'single'``, ``configuration`` must also be
            specified. If ``configuration`` is specified without ``configuration_mode``, single-configuration mode is
            used.

            Default: "current"

        configuration : int
            The configuration number to export when using single-configuration mode.

            Default: None

        first_comp : :class:`.Surface` | :class:`.NscObject` | str | int | {'auto'}
            The first component to export. For sequential systems this corresponds to the first surface. For
            non-sequential systems this corresponds to the first object.

            Default: "auto"

        last_comp : :class:`.Surface` | :class:`.NscObject` | str | int | {'auto'}
            The last component to export. For sequential systems this corresponds to the last surface. For
            non-sequential systems this corresponds to the last object.

            Default: "auto"

        wavelength : int | {'all'}
            The wavelength to export.

            Default: "all"

        field : int | {'all'}
            The field to export.

            Default: "all"

        num_rays : int
            The number of rays to export.

            Default: 32

        ray_pattern : {'xy-fan', 'x-fan', 'y-fan', 'ring', 'list', 'random', 'grid', 'solid-ring', 'solid-beam'}
            The ray pattern to export.

            Default: "xy-fan"

        ray_layer : int
            Layer of the output file to place rays.

            Default: 1

        lens_layer : int
            Layer of the output file to place lenses.

            Default: 0

        delete_vignetted : bool
            Whether to delete vignetted rays.

            Default: True

        surfaces_as_solids : bool
            Whether to export sequential surfaces as solids.

            Default: True

        export_dummy_surfaces : bool
            Whether to export dummy surfaces.

            Default: False

        dummy_thickness : :class:`pint.Quantity` | float | int | str
            The thickness of dummy surfaces to export. If a value is specified without units, it is assumed to be in
            the :attr:`.OpticalSystem.lens_units` of the system associated with this tool instance.

            Default: 1.0

        spline_segments : int
            The number of segments to use when exporting spline entities.

            Default: 32

        tolerance : :class:`pint.Quantity` | float | int | str
            The approximate accuracy of the exported objects in lens units. If a value is specified without units, it
            is assumed to be in the :attr:`.OpticalSystem.lens_units` of the system associated with this tool instance.

            Default: 1e-4

        angular_tolerance : {'low', 'medium', 'high', 'presentation'}
            The approximate angular accuracy of the exported objects.

            Default: "medium"

        split_nsc_rays : bool
            Whether to split non-sequential rays.

            Default: False

        scatter_nsc_rays : bool
            Whether to scatter non-sequential rays.

            Default: False

        use_polarization : bool
            Whether to use polarization.

            Default: False

        ray_filter : str
            The non-sequential ray filter to apply.

            Default: ""

        auto_name_faces : bool
            Whether to automatically name faces.

            Default: False

        file_version : str
            The file version to use for the exported CAD file.

            Default: "current"

        export_ray_footprint : bool
            Whether to export the ray footprint.

            Default: False

        ray_footprint_layer : int
            The layer of the output file to place the ray footprint.

            Default: 0

        export_chief_ray : bool
            Whether to export the chief ray.

            Default: False

        Returns
        -------
        out : :class:`.ExportToCADOutput`
            The output object containing information about the exported CAD file.
        """
        with cls.open_export_to_cad(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                output_file=output_file,
                file_type=file_type,
                configuration_mode=configuration_mode,
                configuration=configuration,
                first_comp=first_comp,
                last_comp=last_comp,
                wavelength=wavelength,
                field=field,
                num_rays=num_rays,
                ray_pattern=ray_pattern,
                ray_layer=ray_layer,
                lens_layer=lens_layer,
                delete_vignetted=delete_vignetted,
                surfaces_as_solids=surfaces_as_solids,
                export_dummy_surfaces=export_dummy_surfaces,
                dummy_thickness=dummy_thickness,
                spline_segments=spline_segments,
                tolerance=tolerance,
                angular_tolerance=angular_tolerance,
                split_nsc_rays=split_nsc_rays,
                scatter_nsc_rays=scatter_nsc_rays,
                use_polarization=use_polarization,
                ray_filter=ray_filter,
                auto_name_faces=auto_name_faces,
                file_version=file_version,
                export_ray_footprint=export_ray_footprint,
                ray_footprint_layer=ray_footprint_layer,
                export_chief_ray=export_chief_ray,
            )

    @staticmethod
    def open_export_to_speos_whitebox(opsys: T_SystemType | str | None = None) -> ExportToSpeosWhiteboxTool:
        """Open a new Export to Speos Whitebox tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.ExportToSpeosWhiteboxTool`
            The newly instantiated tool object.
        """
        return ExportToSpeosWhiteboxTool(opsys)

    @classmethod
    def run_export_to_speos_whitebox(
        cls,
        opsys: T_SystemType | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str = "default",
    ) -> "ExportToSpeosWhiteboxOutput":
        """Execute a new Export to Speos Whitebox tool with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        output_file : pathlib.Path | str
            Output file path for the exported Whitebox model. If set to ``"default"``, the output file will be set to
            the current system file path with a ``.ODX`` extension.

            Default: "default"

        Returns
        -------
        out : :class:`.ExportToSpeosWhiteboxOutput`
            Output object containing execution metadata and file helpers.
        """
        with cls.open_export_to_speos_whitebox(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                output_file=output_file,
            )

    @staticmethod
    def open_file_manager(opsys: T_SystemType | str | None = None) -> FileManager:
        """Open a new File Manager tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.FileManager`
            The newly instantiated File Manager tool object.
        """
        return FileManager(opsys)

    @classmethod
    def run_file_manager(
        cls,
        opsys: T_SystemType | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        all_to: Literal["project", "root"] = "project",
    ) -> "FileManagerOutput":
        """Execute a new File Manager tool with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str | None
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str
            Name for the output.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the tool progress.

            Default: False

        all_to : {'project', 'root'}
            Whether to set all files to the project or root source before execution.

            Default: "project"

        Returns
        -------
        out : :class:`.FileManagerOutput`
            The output object containing information about the file management operation.
        """
        with cls.open_file_manager(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                all_to=all_to,
            )

    @staticmethod
    def open_project_to_file_converter(opsys: T_SystemType | str | None = None) -> ProjectToFileConverter:
        """Open a new Project to File Converter tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.ProjectToFileConverter`
            The newly instantiated Project to File Converter tool object.
        """
        return ProjectToFileConverter(opsys)

    @classmethod
    def run_project_to_file_converter(
        cls,
        opsys: T_SystemType | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_folder: str | Path | None = None,
        overwrite: Literal["all", "none"] = "none",
    ) -> "ConvertProjectToFileOutput":
        """Execute a new Project to File Converter tool with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str | None
            Name for the output.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        output_folder : str | pathlib.Path | None
            The folder to save the output files.

            Default: None

        overwrite : {'all', 'none'}
            Whether to overwrite existing files during conversion.

            Default: "none"

        Returns
        -------
        out : :class:`.ConvertProjectToFileOutput`
            The output object containing information about the conversion operation.
        """
        with cls.open_project_to_file_converter(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                output_folder=output_folder,
                overwrite=overwrite,
            )

    @staticmethod
    def open_zar_creator(opsys: T_SystemType | str | None = None) -> CreateZARTool:
        """Open a new Zemax Archive Creator tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.CreateZARTool`
            The newly instantiated Zemax Archive Creator tool object.
        """
        return CreateZARTool(opsys)

    @classmethod
    def run_zar_creator(
        cls,
        opsys: T_SystemType | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        zar_file: str | Path | None = None,
        use_data_compression: bool = True,
        overwrite: bool = False,
    ) -> "CreateArchiveOutput":
        """Execute a new Zemax Archive Creator tool with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str | None
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the tool progress.

            Default: False

        zar_file : str | pathlib.Path
            Path to the Zemax Archive file to create.

            Default: None

        use_data_compression : bool
            Whether to use data compression in the Zemax Archive file.

            Default: True

        overwrite : bool
            Whether to overwrite the existing Zemax Archive file.

            Default: False

        Returns
        -------
        :class:`.CreateArchiveOutput`
            The output associated with the Create Zemax Archive execution.
        """
        with cls.open_zar_creator(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                zar_file=zar_file,
                use_data_compression=use_data_compression,
                overwrite=overwrite,
            )

    @staticmethod
    def open_zar_restorer(opsys: T_SystemType | str | None = None) -> RestoreZARTool:
        """Open a new Zemax Archive Restorer tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.RestoreZARTool`
            The newly instantiated Zemax Archive Restorer tool object.
        """
        return RestoreZARTool(opsys)

    @classmethod
    def run_zar_restorer(
        cls,
        opsys: T_SystemType | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        zar_file: str | Path | None = None,
        output_folder: str | Path | None = None,
        to_project_directory: bool | None = False,
        overwrite_all: bool = False,
    ) -> "RestoreArchiveOutput":
        """Execute a new Zemax Archive Restorer tool with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str
            Name for the output.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the tool progress.

            Default: False

        zar_file : str | pathlib.Path
            The Zemax Archive file to restore from.

            Default: None

        output_folder : str | pathlib.Path
            The output folder for restored files.

            Default: None

        to_project_directory : bool
            Whether to restore files to the project directory.

            Default: False

        overwrite_all : bool
            Whether to overwrite existing files during restore.

            Default: False

        Returns
        -------
        :class:`.RestoreArchiveOutput`
            The output associated with the Restore Zemax Archive execution.
        """
        with cls.open_zar_restorer(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                zar_file=zar_file,
                output_folder=output_folder,
                to_project_directory=to_project_directory,
                overwrite_all=overwrite_all,
            )

    @staticmethod
    def open_create_zprj_tool(opsys: T_SystemType | str | None = None) -> CreateZPRJTool:
        """Open a new Create ZPRJ tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.CreateZPRJTool`
            The newly instantiated Create ZPRJ tool object.
        """
        return CreateZPRJTool(opsys)

    @classmethod
    def run_create_zprj_tool(
        cls,
        opsys: T_SystemType | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        zprj_file: str | Path | None = None,
        use_data_compression: bool = True,
        overwrite: bool = False,
    ) -> "CreateProjectArchiveOutput":
        """Execute a new Create ZPRJ tool with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str
            Name for the output.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the tool progress.

            Default: False

        zprj_file : str | pathlib.Path
            Path to the Zemax Project Archive file to create.

            Default: None

        use_data_compression : bool
            Whether to use data compression in the Zemax Project Archive file.

            Default: True

        overwrite : bool
            Whether to overwrite the existing Zemax Project Archive file.

            Default: False

        Returns
        -------
        :class:`.CreateProjectArchiveOutput`
            The output associated with the Create Zemax Project Archive execution.
        """
        with cls.open_create_zprj_tool(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                zprj_file=zprj_file,
                use_data_compression=use_data_compression,
                overwrite=overwrite,
            )

    @staticmethod
    def open_restore_zprj_tool(opsys: T_SystemType | str | None = None) -> RestoreZPRJTool:
        """Open a new Restore ZPRJ tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.RestoreZPRJTool`
            The newly instantiated Restore ZPRJ tool object.
        """
        return RestoreZPRJTool(opsys)

    @classmethod
    def run_restore_zprj_tool(
        cls,
        opsys: T_SystemType | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        zprj_file: str | Path | None = None,
        output_folder: str | Path | None = None,
        overwrite: Literal["all", "none"] = "none",
    ) -> "RestoreProjectArchiveOutput":
        """Execute a new Restore ZPRJ tool with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str
            Name for the output.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the tool progress.

            Default: False

        zprj_file : str | pathlib.Path
            The Zemax Project Archive file path.

            Default: None

        output_folder : str | pathlib.Path
            The output folder where the files will be restored.

            Default: None

        overwrite : {'all', 'none'}
            Whether to overwrite existing files during extraction.

            Default: "none"

        Returns
        -------
        out : :class:`.RestoreProjectArchiveOutput`
            The output object containing information about the extraction operation.
        """
        with cls.open_restore_zprj_tool(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                zprj_file=zprj_file,
                output_folder=output_folder,
                overwrite=overwrite,
            )

    @staticmethod
    def open_shaded_model_visualization_export(
        opsys: T_SystemType | str | None = None,
    ) -> ShadedModelVisualizationExportTool:
        """Open a new Shaded Model Visualization Export tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.ShadedModelVisualizationExportTool`
            The newly instantiated tool object.
        """
        return ShadedModelVisualizationExportTool(opsys)

    @classmethod
    def run_shaded_model_visualization_export(
        cls,
        opsys: T_SystemType | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        start_surface: Surface | str | int | Literal["all"] = "all",
        end_surface: Surface | str | int | Literal["all"] = "all",
        object_number: int | str | Literal["all"] = "all",
    ) -> "ShadedModelVisualizationExportOutput":
        """Execute a new shaded model visualization export tool with the specified settings.

        .. hint::

            You should typically use the :meth:`.SeqSystem.draw` and :meth:`.NscSystem.draw` methods for visualizing
            the optical system, instead of calling this tool directly. See :ref:`visualizing_optical_systems` for
            more information and examples.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str | None
            Optional name to assign to the output object.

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

            Default: "all", such that all surfaces are included by default.

        end_surface : :class:`.Surface` | str | int | {"all"}
            The last surface of the lens group to be included in the shaded model visualization export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)
                - the string "all" to indicate all surfaces should be used

            Default: "all", such that all surfaces are included by default.

        object_number : int | str | {"all"}
            The object index to include in the output triangles. Use the string "all" to indicate all
            objects should be used.

            Default: "all", such that all objects are included by default.

        Returns
        -------
        out : :class:`.ShadedModelVisualizationExportOutput`
            The output of the shaded model visualization export execution.
        """
        with cls.open_shaded_model_visualization_export(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                start_surface=start_surface,
                end_surface=end_surface,
                object_number=object_number,
            )

    @staticmethod
    def open_local_optimization(opsys: T_SystemType | str | None = None) -> LocalOptimizationTool:
        """Open a new Local Optimization tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.LocalOptimizationTool`
            The newly instantiated Local Optimization tool object.
        """
        return LocalOptimizationTool(opsys)

    # fmt: off
    @overload
    @classmethod
    def run_local_optimization(
        cls,
        opsys: T_SystemType | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = ...,
        algorithm: _TY_OPT_ALG_TYPE = ...,
        cycles: Literal["auto", "1", "5", "10", "50"] | int = "auto",
        num_cores: int | Literal["auto"] = ...,
    ) -> "LocalOptimizationOutput": ...
    @overload  # noqa: E301
    @classmethod
    def run_local_optimization(
        cls,
        opsys: T_SystemType | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = ...,
        algorithm: _TY_OPT_ALG_TYPE = ...,
        duration: ConvertableToRealScalarQuantityTy = ...,
        num_cores: int | Literal["auto"] = ...,
    ) -> "LocalOptimizationOutput": ...
    # fmt: on

    @classmethod
    def run_local_optimization(
        cls,
        opsys: T_SystemType | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        algorithm: _TY_OPT_ALG_TYPE = "damped least squares",
        num_cores: int | Literal["auto"] = "auto",
        **kwargs,
    ) -> "LocalOptimizationOutput":
        """Execute a new Local Optimization tool with the specified settings.

        .. hint::

            It is recommended to use the :meth:`.OpticalSystem.optimize` method instead of calling
            this tool method directly.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str | None
            Optional name to assign to the output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        algorithm : {"damped least squares", "dls", "orthogonal descent", "od"}
            The optimization algorithm to use.

            Default: "damped least squares"

        cycles : {"auto", "1", "5", "10", "50", "inf", "infinite"} | int
            The number of optimization cycles to perform.

            Default: "auto"

        duration : :class:`pint.Quantity` | float | int | str
            The maximum duration of the optimization as a value convertible to a real scalar
            quantity in units of time. Only one of ``cycles`` or ``duration`` may be specified; if both
            are given, then ``cycles`` will be ignored.

            If a value is specified without units, it will be assumed to be in seconds.

            Default: None

        num_cores : int | "auto"
            The number of CPU cores to use for optimization.

            Default: "auto"

        Returns
        -------
        out : :class:`.LocalOptimizationOutput`
            The output of the local optimization execution.
        """
        with cls.open_local_optimization(opsys) as tool:
            return tool.run(
                name=name,
                show_progress=show_progress,
                algorithm=algorithm,
                cycles=kwargs.get("cycles", "auto") if "duration" not in kwargs else "inf",
                duration=kwargs.get("duration"),
                num_cores=num_cores,
            )

    @staticmethod
    def open_hammer_optimization(opsys: T_SystemType | str | None = None) -> HammerOptimizationTool:
        """Open a new Hammer Optimization tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.HammerOptimizationTool`
            The newly instantiated Hammer Optimization tool object.
        """
        return HammerOptimizationTool(opsys)

    @classmethod
    def run_hammer_optimization(
        cls,
        opsys: T_SystemType | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = False,
        algorithm: _TY_OPT_ALG_TYPE = "damped least squares",
        num_cores: int | Literal["auto"] = "auto",
        duration: ConvertableToRealScalarQuantityTy = "10 s",
    ) -> "HammerOptimizationOutput":
        """Execute a new Hammer Optimization tool with the specified settings.

        .. hint::

            It is recommended to use the :meth:`.OpticalSystem.hammer` method instead of calling
            this tool method directly.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str | None
            Optional name to assign to the output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        algorithm : {"damped least squares", "dls", "orthogonal descent", "od"}
            The optimization algorithm to use.

            Default: "damped least squares"

        num_cores : int | "auto"
            The number of CPU cores to use for optimization.

            Default: "auto"

        duration : :class:`pint.Quantity` | float | int | str
            The maximum duration of the optimization as a value convertible to a real scalar
            quantity in units of time.

            If a value is specified without units, it will be assumed to be in seconds.

            Default: "10 s"

        Returns
        -------
        out : :class:`.HammerOptimizationOutput`
            The output of the hammer optimization execution.
        """
        with cls.open_hammer_optimization(opsys) as tool:
            return tool.run(
                name=name, show_progress=show_progress, algorithm=algorithm, num_cores=num_cores, duration=duration
            )

    @staticmethod
    def open_global_optimization(opsys: T_SystemType | str | None = None) -> GlobalSearchOptimizationTool:
        """Open a new Global Search Optimization tool.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        tool : :class:`.GlobalSearchOptimizationTool`
            The newly instantiated Global Search Optimization tool object.
        """
        return GlobalSearchOptimizationTool(opsys)

    @classmethod
    def run_global_optimization(
        cls,
        opsys: T_SystemType | str | None = None,
        name: str | None = None,
        *,
        show_progress: bool = True,
        algorithm: _TY_OPT_ALG_TYPE = "damped least squares",
        num_cores: int | Literal["auto"] = "auto",
        num_designs: int = 10,
        filtering: _TY_FILTERING_LEVEL = "medium",
        output_path: Path | str = "default",
        duration: ConvertableToRealScalarQuantityTy = "1 min",
        load_best_design: bool = True,
    ) -> "GlobalSearchOptimizationOutput":
        """Execute a new Global Search Optimization tool with the specified settings.

        .. hint::

            It is recommended to use the :meth:`.OpticalSystem.global_search` method instead of calling
            this tool method directly.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            The optical system to open the tool on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        name : str | None
            Optional name to assign to the output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: True

        algorithm : {"damped least squares", "dls", "orthogonal descent", "od"}
            The optimization algorithm to use.

            Default: "damped least squares"

        num_cores : int | "auto"
            The number of CPU cores to use for optimization.

            Default: "auto"

        num_designs : int
            The number of designs to generate during the global search optimization.

            Default: 10

        filtering : {"off", "low", "medium", "high", "very high"}
            The level of filtering to apply to the generated designs during the global search optimization.

            Default: "medium"

        output_path : pathlib.Path | str
            The folder to save the generated designs to.

            Default: "default", such that the designs will be saved to the same folder as the lens file.

        duration : :class:`pint.Quantity` | float | int | str
            The maximum duration of the optimization as a value convertible to a real scalar
            quantity in units of time.

            If a value is specified without units, it will be assumed to be in seconds.

            Default: "1 min"

        load_best_design : bool
            Whether to load the best design found during the optimization into the optical system
            after the optimization is complete.

            Default: True

        Returns
        -------
        out : :class:`.GlobalSearchOptimizationOutput`
            The output of the global search optimization execution.
        """
        orig_filepath: Path | None = None
        with cls.open_global_optimization(opsys) as tool:
            opsys_ = tool.opsys
            if not load_best_design:
                with tighten_log_level("WARNING"):
                    orig_filepath = opsys_.save()

            out = tool.run(
                name=name,
                show_progress=show_progress,
                algorithm=algorithm,
                num_cores=num_cores,
                num_designs=num_designs,
                filtering=filtering,
                output_path=output_path,
                duration=duration,
            )

        if not load_best_design and orig_filepath is not None:
            from ...launcher import get_zos

            with tighten_log_level("WARNING"):
                get_zos().load(orig_filepath, opsys=opsys_)
        else:
            logger.info(
                "Loaded best design into system '%s' after global optimization, new filepath: '%s'",
                opsys_.name,
                opsys_.filepath,
            )

        return out


class SystemTools(Generic[T_SystemType]):
    """An interface through which to open and run tools on a specific optical system."""

    def __init__(self, opsys: T_SystemType):
        """Initialize an interface instance for a specific optical system."""
        self.__opsys = weakref.ref(opsys)

    @property
    @raise_if_owner_destroyed("optical system", "tools interface")
    def opsys(self):
        """The :class:`.OpticalSystem` associated with this tools interface."""
        return cast(T_SystemType, self.__opsys())

    def open(self, tool_type: ToolType | str):
        """Open a new tool of the specified type.

        Use :meth:`.Tool.close` to close the returned tool object once you
        are finished with it. Alternatively, and the recommended way, call this method
        using a context manager (i.e. the ``with`` statement), which will ensure that the tool is
        properly closed after use, even if exceptions are raised while using the tool.

        .. note::

            This is a generic, catch-all method for opening any tool type; returning
            a base :class:`.Tool` instance. If a specific method exists for the tool
            type you need, then you may prefer to use that as you will then get a more
            tailored API for that tool. For example, to open a NSC Ray Trace tool you
            should use :meth:`.NscSystemTools.open_nsc_ray_trace` instead of calling this
            method with the corresponding type specified.

        Parameters
        ----------
        tool_type : :class:`.ToolType` | str
            The type of tool to open.

        Returns
        -------
        tool : :class:`.Tool`
            The newly instantiated tool object.
        """
        return Tools.open(tool_type, opsys=self.opsys)

    def run(self, tool_type: ToolType | str, **kwargs):
        """Execute a new tool of the specified type, with settings given via keyword arguments.

        .. note::

            This is a generic, catch-all method for running any tool type. If a specific method
            exists for the tool type you need, then you may prefer to use that as you will then
            get a more tailored API for that tool. For example, to run a NSC Ray Trace tool you
            should call :meth:`.NscSystemTools.run_nsc_ray_trace` instead of calling this method
            with the corresponding type specified.

        Parameters
        ----------
        tool_type : :class:`.ToolType` | str
            The type of tool to open.

        kwargs : Keyword Arguments
            Settings to pass to the tool before execution.
        """
        return Tools.run(tool_type, opsys=self.opsys, **kwargs)

    def open_export_to_cad(self) -> ExportToCADTool:
        """Open a new Export CAD tool."""
        return Tools.open_export_to_cad(self.opsys)

    def run_export_to_cad(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str = "default",
        file_type: Literal["step", "iges", "sat", "stl"] = "step",
        configuration_mode: Literal["current", "single", "all-by-file", "all-by-layer", "all-at-once"] = "current",
        configuration: int | None = None,
        first_comp: Surface | NscObject | str | int | Literal["auto"] = "auto",
        last_comp: Surface | NscObject | str | int | Literal["auto"] = "auto",
        wavelength: int | Literal["all"] = "all",
        field: int | Literal["all"] = "all",
        num_rays: int = 32,
        ray_pattern: Literal[
            "xy-fan",
            "x-fan",
            "y-fan",
            "ring",
            "list",
            "random",
            "grid",
            "solid-ring",
            "solid-beam",
        ] = "xy-fan",
        ray_layer: int = 1,
        lens_layer: int = 0,
        delete_vignetted: bool = True,
        surfaces_as_solids: bool = True,
        export_dummy_surfaces: bool = False,
        dummy_thickness: ConvertableToRealScalarQuantityTy = 1.0,
        spline_segments: int = 32,
        tolerance: ConvertableToRealScalarQuantityTy = 1e-4,
        angular_tolerance: Literal["low", "medium", "high", "presentation"] = "medium",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        use_polarization: bool = False,
        ray_filter: str = "",
        auto_name_faces: bool = False,
        file_version: str = "current",
        export_ray_footprint: bool = False,
        ray_footprint_layer: int = 0,
        export_chief_ray: bool = False,
    ) -> "ExportToCADOutput":
        """Execute the Export CAD tool with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        output_file : pathlib.Path | str
            The path of the exported CAD file. If set to ``"default"``, the output file will be based on the
            current system file path. If no file extension is specified, the extension is determined from
            ``file_type``.

            Default: "default"

        file_type : {'step', 'iges', 'sat', 'stl'}
            The output CAD file type.

            Default: "step"

        configuration_mode : {'current', 'single', 'all-by-file', 'all-by-layer', 'all-at-once'}
            The configuration export mode. If ``configuration_mode`` is ``'single'``, ``configuration`` must also be
            specified. If ``configuration`` is specified without ``configuration_mode``, single-configuration mode is
            used.

            Default: "current"

        configuration : int
            The configuration number to export when using single-configuration mode.

            Default: None

        first_comp : :class:`.Surface` | :class:`.NscObject` | str | int | {'auto'}
            The first component to export. For sequential systems this corresponds to the first surface. For
            non-sequential systems this corresponds to the first object.

            Default: "auto"

        last_comp : :class:`.Surface` | :class:`.NscObject` | str | int | {'auto'}
            The last component to export. For sequential systems this corresponds to the last surface. For
            non-sequential systems this corresponds to the last object.

            Default: "auto"

        wavelength : int | {'all'}
            The wavelength to export.

            Default: "all"

        field : int | {'all'}
            The field to export.

            Default: "all"

        num_rays : int
            The number of rays to export.

            Default: 32

        ray_pattern : {'xy-fan', 'x-fan', 'y-fan', 'ring', 'list', 'random', 'grid', 'solid-ring', 'solid-beam'}
            The ray pattern to export.

            Default: "xy-fan"

        ray_layer : int
            Layer of the output file to place rays.

            Default: 1

        lens_layer : int
            Layer of the output file to place lenses.

            Default: 0

        delete_vignetted : bool
            Whether to delete vignetted rays.

            Default: True

        surfaces_as_solids : bool
            Whether to export sequential surfaces as solids.

            Default: True

        export_dummy_surfaces : bool
            Whether to export dummy surfaces.

            Default: False

        dummy_thickness : :class:`pint.Quantity` | float | int | str
            The thickness of dummy surfaces to export. If a value is specified without units, it is assumed to be in
            the :attr:`.OpticalSystem.lens_units` of the system associated with this tool instance.

            Default: 1.0

        spline_segments : int
            The number of segments to use when exporting spline entities.

            Default: 32

        tolerance : :class:`pint.Quantity` | float | int | str
            The approximate accuracy of the exported objects in lens units. If a value is specified without units, it
            is assumed to be in the :attr:`.OpticalSystem.lens_units` of the system associated with this tool instance.

            Default: 1e-4

        angular_tolerance : {'low', 'medium', 'high', 'presentation'}
            The approximate angular accuracy of the exported objects.

            Default: "medium"

        split_nsc_rays : bool
            Whether to split non-sequential rays.

            Default: False

        scatter_nsc_rays : bool
            Whether to scatter non-sequential rays.

            Default: False

        use_polarization : bool
            Whether to use polarization.

            Default: False

        ray_filter : str
            The non-sequential ray filter to apply.

            Default: ""

        auto_name_faces : bool
            Whether to automatically name faces.

            Default: False

        file_version : str
            The file version to use for the exported CAD file.

            Default: "current"

        export_ray_footprint : bool
            Whether to export the ray footprint.

            Default: False

        ray_footprint_layer : int
            The layer of the output file to place the ray footprint.

            Default: 0

        export_chief_ray : bool
            Whether to export the chief ray.

            Default: False

        Returns
        -------
        out : :class:`.ExportToCADOutput`
            The output object containing information about the exported CAD file.
        """
        return Tools.run_export_to_cad(
            opsys=self.opsys,
            name=name,
            show_progress=show_progress,
            output_file=output_file,
            file_type=file_type,
            configuration_mode=configuration_mode,
            configuration=configuration,
            first_comp=first_comp,
            last_comp=last_comp,
            wavelength=wavelength,
            field=field,
            num_rays=num_rays,
            ray_pattern=ray_pattern,
            ray_layer=ray_layer,
            lens_layer=lens_layer,
            delete_vignetted=delete_vignetted,
            surfaces_as_solids=surfaces_as_solids,
            export_dummy_surfaces=export_dummy_surfaces,
            dummy_thickness=dummy_thickness,
            spline_segments=spline_segments,
            tolerance=tolerance,
            angular_tolerance=angular_tolerance,
            split_nsc_rays=split_nsc_rays,
            scatter_nsc_rays=scatter_nsc_rays,
            use_polarization=use_polarization,
            ray_filter=ray_filter,
            auto_name_faces=auto_name_faces,
            file_version=file_version,
            export_ray_footprint=export_ray_footprint,
            ray_footprint_layer=ray_footprint_layer,
            export_chief_ray=export_chief_ray,
        )

    def open_export_to_speos_whitebox(self) -> ExportToSpeosWhiteboxTool:
        """Open a new Export to Speos Whitebox tool."""
        return Tools.open_export_to_speos_whitebox(self.opsys)

    def run_export_to_speos_whitebox(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str = "default",
    ) -> "ExportToSpeosWhiteboxOutput":
        """Execute the Export to Speos Whitebox tool with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        output_file : pathlib.Path | str
            Output file path for the exported Whitebox model. If set to ``"default"``, the output file will be set to
            the current system file path with a ``.ODX`` extension.

            Default: "default"

        Returns
        -------
        out : :class:`.ExportToSpeosWhiteboxOutput`
            Output object containing execution metadata and file helpers.
        """
        return Tools.run_export_to_speos_whitebox(
            opsys=self.opsys,
            name=name,
            show_progress=show_progress,
            output_file=output_file,
        )

    def open_zar_creator(self) -> CreateZARTool:
        """Open a new Zemax Archive Creator tool.

        Returns
        -------
        tool : :class:`.CreateZARTool`
            The newly instantiated Zemax Archive Creator tool object.
        """
        return Tools.open_zar_creator(self.opsys)

    def run_zar_creator(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        zar_file: str | Path | None = None,
        use_data_compression: bool = True,
        overwrite: bool = False,
    ) -> "CreateArchiveOutput":
        """Execute a new Zemax Archive Creator tool with the specified settings.

        Parameters
        ----------
        name : str
            Name for the output.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        zar_file : str | pathlib.Path
            Path to the Zemax Archive file to create.

            Default: None

        use_data_compression : bool
            Whether to use data compression in the Zemax Archive file.

            Default: True

        overwrite : bool
            Whether to overwrite the existing Zemax Archive file.

            Default: False

        Returns
        -------
        :class:`.CreateArchiveOutput`
            The output associated with the Create Zemax Archive execution.
        """
        return Tools.run_zar_creator(
            opsys=self.opsys,
            name=name,
            show_progress=show_progress,
            zar_file=zar_file,
            use_data_compression=use_data_compression,
            overwrite=overwrite,
        )

    def open_zar_restorer(self) -> RestoreZARTool:
        """Open a new Zemax Archive Restorer tool.

        Returns
        -------
        tool : :class:`.RestoreZARTool`
            The newly instantiated Zemax Archive Restorer tool object.
        """
        return Tools.open_zar_restorer(self.opsys)

    def run_zar_restorer(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        zar_file: str | Path | None = None,
        output_folder: str | Path | None = None,
        to_project_directory: bool | None = False,
        overwrite_all: bool = False,
    ) -> "RestoreArchiveOutput":
        """Execute a new Zemax Archive Restorer tool with the specified settings.

        Parameters
        ----------
        name : str
            Name for the output.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the tool progress.

            Default: False

        zar_file : str | pathlib.Path
            The Zemax Archive file to restore from.

            Default: None

        output_folder : str | pathlib.Path
            The output folder for restored files.

            Default: None

        to_project_directory : bool
            Whether to restore files to the project directory.

            Default: False

        overwrite_all : bool
            Whether to overwrite existing files during restore.

            Default: False

        Returns
        -------
        :class:`.RestoreArchiveOutput`
            The output associated with the Restore Zemax Archive execution.
        """
        return Tools.run_zar_restorer(
            opsys=self.opsys,
            name=name,
            show_progress=show_progress,
            zar_file=zar_file,
            output_folder=output_folder,
            to_project_directory=to_project_directory,
            overwrite_all=overwrite_all,
        )

    def open_file_manager(self) -> FileManager:
        """Open a new File Manager tool.

        Returns
        -------
        tool : :class:`.FileManager`
            The newly instantiated File Manager tool object.
        """
        return Tools.open_file_manager(self.opsys)

    def run_file_manager(
        self, name: str | None = None, *, show_progress: bool = False, all_to: Literal["project", "root"] = "project"
    ) -> "FileManagerOutput":
        """Execute a new File Manager tool with the specified settings.

        Parameters
        ----------
        name : str
            Name for the output.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        all_to : {'project', 'root'}
            Whether to set all files to the project or root source before execution.

            Default: "project"

        Returns
        -------
        out : :class:`.FileManagerOutput`
            The output object containing information about the file management operation.
        """
        return Tools.run_file_manager(
            opsys=self.opsys,
            name=name,
            show_progress=show_progress,
            all_to=all_to,
        )

    def open_project_to_file_converter(self) -> ProjectToFileConverter:
        """Open a new Project to File Converter tool.

        Returns
        -------
        tool : :class:`.ProjectToFileConverter`
            The newly instantiated Project to File Converter tool object.
        """
        return Tools.open_project_to_file_converter(self.opsys)

    def run_project_to_file_converter(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_folder: str | Path | None = None,
        overwrite: Literal["all", "none"] = "none",
    ) -> "ConvertProjectToFileOutput":
        """Execute a new Project to File Converter tool with the specified settings.

        Parameters
        ----------
        name : str
            Name for the output.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        output_folder : str | pathlib.Path
            The output folder to save files to.

            Default: None

        overwrite : {'all', 'none'}
            Whether to overwrite existing files during conversion.

            Default: "none"

        Returns
        -------
        out : :class:`.ConvertProjectToFileOutput`
            The output object containing information about the conversion operation.
        """
        return Tools.run_project_to_file_converter(
            opsys=self.opsys,
            name=name,
            show_progress=show_progress,
            output_folder=output_folder,
            overwrite=overwrite,
        )

    def open_create_zprj_tool(self) -> CreateZPRJTool:
        """Open a new Create ZPRJ tool.

        Returns
        -------
        tool : :class:`.CreateZPRJTool`
            The newly instantiated Create ZPRJ tool object.
        """
        return Tools.open_create_zprj_tool(self.opsys)

    def run_create_zprj_tool(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        zprj_file: str | Path | None = None,
        use_data_compression: bool = True,
        overwrite: bool = False,
    ) -> "CreateProjectArchiveOutput":
        """Execute a new Create ZPRJ tool with the specified settings.

        Parameters
        ----------
        name : str
            Name for the output.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        zprj_file : str | pathlib.Path
            Path to the Zemax Project Archive file to create.

            Default: None

        use_data_compression : bool
            Whether to use data compression in the Zemax Project Archive file.

            Default: True

        overwrite : bool
            Whether to overwrite the existing Zemax Project Archive file.

            Default: False

        Returns
        -------
        :class:`.CreateProjectArchiveOutput`
            The output associated with the Create Zemax Project Archive execution.
        """
        return Tools.run_create_zprj_tool(
            opsys=self.opsys,
            name=name,
            show_progress=show_progress,
            zprj_file=zprj_file,
            use_data_compression=use_data_compression,
            overwrite=overwrite,
        )

    def open_restore_zprj_tool(self) -> RestoreZPRJTool:
        """Open a new Restore ZPRJ tool.

        Returns
        -------
        tool : :class:`.RestoreZPRJTool`
            The newly instantiated Restore ZPRJ tool object.
        """
        return Tools.open_restore_zprj_tool(self.opsys)

    def run_restore_zprj_tool(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        zprj_file: str | Path | None = None,
        output_folder: str | Path | None = None,
        overwrite: Literal["all", "none"] = "none",
    ) -> "RestoreProjectArchiveOutput":
        """Execute a new Restore ZPRJ tool with the specified settings.

        Parameters
        ----------
        name : str
            Name for the output.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the tool progress.

            Default: False

        zprj_file : str | pathlib.Path
            The Zemax Project Archive file path.

            Default: None

        output_folder : str | pathlib.Path
            The output folder where the files will be restored.

            Default: None

        overwrite : {'all', 'none'}
            Whether to overwrite existing files during extraction.

            Default: "none"

        Returns
        -------
        out : :class:`.RestoreProjectArchiveOutput`
            The output object containing information about the extraction operation.
        """
        return Tools.run_restore_zprj_tool(
            opsys=self.opsys,
            name=name,
            show_progress=show_progress,
            zprj_file=zprj_file,
            output_folder=output_folder,
            overwrite=overwrite,
        )

    def open_shaded_model_visualization_export(self) -> ShadedModelVisualizationExportTool:
        """Open a new Shaded Model Visualization Export tool.

        Returns
        -------
        tool : :class:`.ShadedModelVisualizationExportTool`
            The newly instantiated tool object.
        """
        return Tools.open_shaded_model_visualization_export(self.opsys)

    def run_shaded_model_visualization_export(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        start_surface: Surface | str | int | Literal["all"] = "all",
        end_surface: Surface | str | int | Literal["all"] = "all",
        object_number: int | str | Literal["all"] = "all",
    ) -> "ShadedModelVisualizationExportOutput":
        """Execute a new shaded model visualization export tool with the specified settings.

        Parameters
        ----------
        name : str | None
            Optional name to assign to the output object.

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

            Default: "all", such that all surfaces are included by default.

        end_surface : :class:`.Surface` | str | int | {"all"}
            The last surface of the lens group to be included in the shaded model visualization export.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)
                - the string "all" to indicate all surfaces should be used

            Default: "all", such that all surfaces are included by default.

        object_number : int | str | {"all"}
            The object index to include in the output triangles. Use the string "all" to indicate all
            objects should be used.

            Default: "all", such that all objects are included by default.

        Returns
        -------
        out : :class:`.ShadedModelVisualizationExportOutput`
            The output of the shaded model visualization export execution.
        """
        return Tools.run_shaded_model_visualization_export(
            self.opsys,
            name=name,
            show_progress=show_progress,
            start_surface=start_surface,
            end_surface=end_surface,
            object_number=object_number,
        )

    def open_local_optimization(self) -> LocalOptimizationTool:
        """Open a new Local Optimization tool.

        Returns
        -------
        tool : :class:`.LocalOptimizationTool`
            The newly instantiated Local Optimization tool object.
        """
        return Tools.open_local_optimization(self.opsys)

    # fmt: off
    @overload
    def run_local_optimization(
        self,
        name: str | None = None,
        *,
        show_progress: bool = ...,
        algorithm: _TY_OPT_ALG_TYPE = ...,
        cycles: Literal["auto", "1", "5", "10", "50"] | int = "auto",
        num_cores: int | Literal["auto"] = ...,
    ) -> "LocalOptimizationOutput": ...
    @overload  # noqa: E301
    def run_local_optimization(
        self,
        name: str | None = None,
        *,
        show_progress: bool = ...,
        algorithm: _TY_OPT_ALG_TYPE = ...,
        duration: ConvertableToRealScalarQuantityTy = ...,
        num_cores: int | Literal["auto"] = ...,
    ) -> "LocalOptimizationOutput": ...
    # fmt: on

    def run_local_optimization(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        algorithm: _TY_OPT_ALG_TYPE = "damped least squares",
        num_cores: int | Literal["auto"] = "auto",
        **kwargs,
    ) -> "LocalOptimizationOutput":
        """Execute a new Local Optimization tool with the specified settings.

        .. hint::

            It is recommended to use the :meth:`.OpticalSystem.optimize` method instead of calling
            this tool method directly.

        Parameters
        ----------
        name : str | None
            Optional name to assign to the output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        algorithm : {"damped least squares", "dls", "orthogonal descent", "od"}
            The optimization algorithm to use.

            Default: "damped least squares"

        cycles : {"auto", "1", "5", "10", "50", "inf", "infinite"} | int
            The number of optimization cycles to perform.

            Default: "auto"

        duration : :class:`pint.Quantity` | float | int | str
            The maximum duration of the optimization as a value convertible to a real scalar
            quantity in units of time. Only one of ``cycles`` or ``duration`` may be specified; if both
            are given, then ``cycles`` will be ignored.

            If a value is specified without units, it will be assumed to be in seconds.

            Default: None

        num_cores : int | "auto"
            The number of CPU cores to use for optimization.

            Default: "auto"

        Returns
        -------
        out : :class:`.LocalOptimizationOutput`
            The output of the local optimization execution.
        """
        return Tools.run_local_optimization(
            self.opsys,
            name=name,
            show_progress=show_progress,
            algorithm=algorithm,
            num_cores=num_cores,
            **kwargs,
        )

    def open_hammer_optimization(self) -> HammerOptimizationTool:
        """Open a new Hammer Optimization tool.

        Returns
        -------
        tool : :class:`.HammerOptimizationTool`
            The newly instantiated Hammer Optimization tool object.
        """
        return Tools.open_hammer_optimization(self.opsys)

    def run_hammer_optimization(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        algorithm: _TY_OPT_ALG_TYPE = "damped least squares",
        num_cores: int | Literal["auto"] = "auto",
        duration: ConvertableToRealScalarQuantityTy = "10 s",
    ) -> "HammerOptimizationOutput":
        """Execute a new Hammer Optimization tool with the specified settings.

        .. hint::

            It is recommended to use the :meth:`.OpticalSystem.hammer` method instead of calling
            this tool method directly.

        Parameters
        ----------
        name : str | None
            Optional name to assign to the output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        algorithm : {"damped least squares", "dls", "orthogonal descent", "od"}
            The optimization algorithm to use.

            Default: "damped least squares"

        num_cores : int | "auto"
            The number of CPU cores to use for optimization.

            Default: "auto"

        duration : :class:`pint.Quantity` | float | int | str
            The maximum duration of the optimization as a value convertible to a real scalar
            quantity in units of time.

            If a value is specified without units, it will be assumed to be in seconds.

            Default: "10 s"

        Returns
        -------
        out : :class:`.HammerOptimizationOutput`
            The output of the hammer optimization execution.
        """
        return Tools.run_hammer_optimization(
            self.opsys,
            name=name,
            show_progress=show_progress,
            algorithm=algorithm,
            num_cores=num_cores,
            duration=duration,
        )

    def open_global_optimization(self) -> GlobalSearchOptimizationTool:
        """Open a new Global Search Optimization tool.

        Returns
        -------
        tool : :class:`.GlobalSearchOptimizationTool`
            The newly instantiated Global Search Optimization tool object.
        """
        return Tools.open_global_optimization(self.opsys)

    def run_global_optimization(
        self,
        name: str | None = None,
        *,
        show_progress: bool = True,
        algorithm: _TY_OPT_ALG_TYPE = "damped least squares",
        num_cores: int | Literal["auto"] = "auto",
        num_designs: int = 10,
        filtering: _TY_FILTERING_LEVEL = "medium",
        output_path: Path | str = "default",
        duration: ConvertableToRealScalarQuantityTy = "1 min",
        load_best_design: bool = True,
    ) -> "GlobalSearchOptimizationOutput":
        """Execute a new Global Search Optimization tool with the specified settings.

        .. hint::

            It is recommended to use the :meth:`.OpticalSystem.global_search` method instead of calling
            this tool method directly.

        Parameters
        ----------
        name : str | None
            Optional name to assign to the output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: True

        algorithm : {"damped least squares", "dls", "orthogonal descent", "od"}
            The optimization algorithm to use.

            Default: "damped least squares"

        num_cores : int | "auto"
            The number of CPU cores to use for optimization.

            Default: "auto"

        num_designs : int
            The number of designs to generate during the global search optimization.

            Default: 10

        filtering : {"off", "low", "medium", "high", "very high"}
            The level of filtering to apply to the generated designs during the global search optimization.

            Default: "medium"

        output_path : pathlib.Path | str
            The folder to save the generated designs to.

            Default: "default", such that the designs will be saved to the same folder as the lens file.

        duration : :class:`pint.Quantity` | float | int | str
            The maximum duration of the optimization as a value convertible to a real scalar
            quantity in units of time.

            If a value is specified without units, it will be assumed to be in seconds.

            Default: "1 min"

        load_best_design : bool
            Whether to load the best design found during the optimization into the optical system
            after the optimization is complete.

            Default: True

        Returns
        -------
        out : :class:`.GlobalSearchOptimizationOutput`
            The output of the global search optimization execution.
        """
        return Tools.run_global_optimization(
            self.opsys,
            name=name,
            show_progress=show_progress,
            algorithm=algorithm,
            num_cores=num_cores,
            num_designs=num_designs,
            filtering=filtering,
            output_path=output_path,
            duration=duration,
            load_best_design=load_best_design,
        )
