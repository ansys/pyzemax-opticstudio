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

"""NSC ray trace tool related classes."""

from contextlib import contextmanager
import logging
import os
from pathlib import Path
import tempfile
from typing import TYPE_CHECKING, Generator, Iterable, Literal, Mapping

from .. import Quantity
from .._setting_info import _SettingInfo, _validate_num_cores
from ..enums.files import ZRDFormatType
from ..enums.tools import ToolType
from ..env import logdetail, tighten_log_level
from ..results.outputs.tools.nsc_ray_trace import (
    NscRayTraceExecMetadata,
    NscRayTraceExplicitRaysExecMetadata,
    NscRayTraceExplicitRaysOutput,
    NscRayTraceGenSourceExecMetadata,
    NscRayTraceGenZRDExecMetadata,
    NscRayTraceOutput,
    NscRayTraceSourceOutput,
    NscRayTraceZRDOutput,
)
from ..task import SettingsView, Task
from ..utilities.misc import filter_none_to_dict, has_path
from .arghelpers import ExplicitNscRays, SourceFileOption, ZRDFileOption
from .tool import Tool

if TYPE_CHECKING:
    from ..nsc_objects.sources.ray import SourceRayObject
    from ..parameter.base import Parameter

logger = logging.getLogger(__name__)


def _validate_splitrays(value, _, sview: SettingsView):
    if value and not sview.use_pol:
        logger.info("Switching polarization on as ray splitting has been enabled.")
        sview.use_pol = True
    return value


def _validate_rayfile(value, opsys, sview: SettingsView):
    if not value:
        return None

    default_zrd_file = opsys.filepath.with_suffix(".ZRD").name
    if isinstance(value, bool):
        return default_zrd_file
    if isinstance(value, ZRDFileOption):
        sview.zrd_format = value.format_type
        return value.filename or default_zrd_file
    if isinstance(value, SourceFileOption):
        return value.filename
    if isinstance(value, str):
        if value.casefold() == "default":
            return default_zrd_file

        if has_path(value):
            raise ValueError("rayfile argument is not allowed to have a path component")

        obj_num = SourceFileOption.extract_object_num(value)
        if obj_num is not None:
            # TODO (sjr) More validation of obj_num, this requires NscSystem to be
            #            more developed as need to check against NscObject type.
            if obj_num < 1 or obj_num > opsys.num_objects:
                raise ValueError()

            if ext := Path(value).suffix:
                expect = (".dat", ".sdf", ".tm25ray")
                if ext.casefold() not in expect:
                    if ext.casefold() == ".zrd":
                        msg = "Invalid type for file, use ZRDFileOption for ZRD file arguments"
                    else:
                        msg = f"Invalid file extension '{ext}', expected one of {expect}"
                    raise ValueError(msg)
            return value

        return Path(value).with_suffix(".ZRD").name

    raise TypeError(f"Invalid type ({type(value)}) for rayfile argument.")


def _validate_pathfile(value, opsys, *_):
    if not value:
        return None

    if isinstance(value, str):
        if value.casefold() == "default":
            return opsys.filepath.with_suffix(".PAF").name

        if has_path(value):
            raise ValueError("pathfile argument is not allowed to have a path component")

        return Path(value).with_suffix(".PAF").name

    raise TypeError(f"Invalid type ({type(value)}) for pathfile argument.")


def _validate_ray_filter(value, _, sview: SettingsView):
    if value and not sview.save_rays:
        logger.warning("Ignoring specified ray_filter '%s' as saving rays is switched off.", value)
    return value


def _convert_rayfile(filename, _, sview: SettingsView):
    if Path(filename).suffix.casefold() == ".zrd":
        return ZRDFileOption(filename, sview.zrd_format)  # pyright: ignore[reportArgumentType]
    return SourceFileOption(filename, SourceFileOption.extract_object_num(filename) or 0)


def _convert_zrd_format(value, *_):
    return ZRDFormatType.from_str(value)


class NscRayTraceTool(Tool):
    """A non-sequential ray trace tool."""

    _setting_metadata = {
        "num_cores": _SettingInfo("NumberOfCores", validator=_validate_num_cores),
        "use_pol": _SettingInfo("UsePolarization"),
        "ignore_err": _SettingInfo("IgnoreErrors"),
        "split_rays": _SettingInfo("SplitNSCRays", validator=_validate_splitrays),
        "scatter_rays": _SettingInfo("ScatterNSCRays"),
        "save_rays": _SettingInfo("SaveRays"),
        "rayfile": _SettingInfo(
            "SaveRaysFile",
            validator=_validate_rayfile,
            converter=_convert_rayfile,
            linked_flag="SaveRays",
        ),
        "save_paths": _SettingInfo("SavePaths"),
        "pathfile": _SettingInfo("SavePathsFile", validator=_validate_pathfile, linked_flag="SavePaths"),
        "zrd_format": _SettingInfo("ZRDFormat", converter=_convert_zrd_format),
        "ray_filter": _SettingInfo("Filter", validator=_validate_ray_filter),
    }

    _only_enabled_for = "nsc"

    def __init__(self, opsys=None):
        """Initialize the tool."""
        super().__init__(ToolType.NSCRayTrace, opsys)

    @property
    def num_cores(self) -> int:
        """Number of CPU cores to use."""
        return self.settings_view.num_cores

    @num_cores.setter
    def num_cores(self, value: int | Literal["auto"]):
        self.settings_view.num_cores = value

    @property
    def use_pol(self) -> bool:
        """Whether polarization is considered for the ray tracing."""
        return self.settings_view.use_pol

    @use_pol.setter
    def use_pol(self, value: bool):
        self.settings_view.use_pol = value

    @property
    def ignore_err(self) -> bool:
        """Whether errors generated by ray tracing are ignored."""
        return self.settings_view.ignore_err

    @ignore_err.setter
    def ignore_err(self, value: bool):
        self.settings_view.ignore_err = value

    @property
    def split_rays(self) -> bool:
        """Whether rays will split according to the interface properties."""
        return self.settings_view.split_rays

    @split_rays.setter
    def split_rays(self, value: bool):
        self.settings_view.split_rays = value

    @property
    def scatter_rays(self) -> bool:
        """Whether rays will scatter according to the scatter properties of the interface."""
        return self.settings_view.scatter_rays

    @scatter_rays.setter
    def scatter_rays(self, value: bool):
        self.settings_view.scatter_rays = value

    @property
    def rayfile(self) -> ZRDFileOption | SourceFileOption:
        """Optional file to which ray data will be saved."""
        return self.settings_view.rayfile

    @rayfile.setter
    def rayfile(self, value: str | bool | ZRDFileOption | SourceFileOption):
        self.settings_view.rayfile = value

    @property
    def is_save_rays_on(self) -> bool:
        """Whether ray saving, to the optional :attr:`.NscRayTraceTool.rayfile`, is enabled."""
        return self.settings_view.save_rays

    @property
    def pathfile(self) -> str:
        """Optional file to which ray path data will be saved."""
        return self.settings_view.pathfile

    @pathfile.setter
    def pathfile(self, value: str | bool):
        self.settings_view.pathfile = value

    @property
    def is_save_paths_on(self) -> bool:
        """Whether ray path saving, to the optional :attr:`.NscRayTraceTool.pathfile`, is enabled."""
        return self.settings_view.save_paths

    @property
    def zrd_format(self) -> ZRDFormatType:
        """The format of the generated :attr:`.NscRayTraceTool.rayfile` if it's a ZRD file."""
        return self.settings_view.zrd_format

    @zrd_format.setter
    def zrd_format(self, value: ZRDFormatType):
        self.settings_view.zrd_format = value

    @property
    def ray_filter(self) -> str:
        """Optional filter to apply to ray trees when saving rays."""
        return self.settings_view.ray_filter

    @ray_filter.setter
    def ray_filter(self, value: str):
        self.settings_view.ray_filter = value

    def append_rayfile_name(self, extra: str):
        """Append some extra text to the :attr:`.NscRayTraceTool.rayfile` name.

        Parameters
        ----------
        extra : str
            Additional text to append to rayfile name.
        """
        name, ext = os.path.splitext(str(self.rayfile.filename))
        self.rayfile = f"{name}{extra}.{ext}"

    # TODO (sjr) Add *args to this to allow specific detectors to be cleared
    def clear_detectors(self):
        """Reset all pixels in all detectors (in the system) to zero energy."""
        self.TheTool.ClearDetectors(0)

    def clear_random_seed(self):
        """Clear any previously set random seed, so that each new ray trace uses new seed value."""
        self.TheTool.ResetRandomSeed()

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool | Literal["auto"] = "auto",
        clear_detectors: bool = True,
        num_rays_per_source: int | Mapping[str, int] | None = None,
        explicit_rays: ExplicitNscRays | None = None,
        num_cores: int | Literal["auto"] | None = None,
        use_pol: bool | None = None,
        ignore_err: bool | None = None,
        split_rays: bool | None = None,
        scatter_rays: bool | None = None,
        rayfile: str | bool | ZRDFileOption | SourceFileOption | Literal["default"] | None = None,
        pathfile: str | bool | None = None,
        ray_filter: str | None = None,
        **_,
    ):
        """Execute the NSC Ray Trace with the specified settings.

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

            Default: None, such that no explicit rays are included by default.

        num_cores : int | "auto"
            Number of CPU cores to use for the ray trace. If set to "auto", then
            the CPU count as determined by ``os.cpu_count()`` is used.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to enable polarization calculations. This will automatically be set
            to True if `split_rays` is switched on.

            Default: None, such that the current value of this setting is used.

        ignore_err : bool
            Whether errors generated by ray tracing are to be ignored.

            Default: None, such that the current value of this setting is used.

        split_rays : bool
            Whether rays will split according to the interface properties.

            Default: None, such that the current value of this setting is used.

        scatter_rays : bool
            Whether rays will scatter according to the scatter properties of the interface.

            Default: None, such that the current value of this setting is used.

        rayfile : str | bool | :class:`.ZRDFileOption` | :class:`.SourceFileOption`
            Optional filename to which to save rays. This can be of a few different types as shown in the signature
            above. If set to ``False``, then saving rays will be switched off. If set to ``True`` then rays will be
            saved to a ZRD file with name equivalent to the lens file, by default; note that this is equivalent to
            setting this arg to a default-constructed :class:`.ZRDFileOption` instance.

            If you need to change the ZRD format type of the generated ZRD file (if saving to a ZRD), use the
            :class:`.ZRDFileOption` as that class has a ``format_type`` field for this purpose.

            Default: None, such that the current value of this setting is used.

        pathfile : str | bool
            Optional filename to which to save ray paths. Similarly to `rayfile`, set this to ``False`` to switch
            path file saving off.

            Default: None, such that the current value of this setting is used.

        ray_filter : str
            Optional filter to apply to ray trees when saving rays. This gets applied to each ray tree traced, and
            then only if the tree passes the given filter will it get saved to the :attr:`NscRayTraceTool.rayfile`.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : (
            :class:`.NscRayTraceOutput` | :class:`.NscRayTraceExplicitRaysOutput` |
            :class:`.NscRayTraceZRDOutput` | :class:`.NscRayTraceSourceOutput`
        )
            Output object containing information about the ray trace.
        """
        from ..launcher import get_zos

        if clear_detectors:
            self.clear_detectors()

        opsys = self.opsys.infer_as("nsc")
        tmp_source_rays: list["SourceRayObject"] = []
        create_explicit_rays_output = False
        if explicit_rays is not None:
            from ..nsc_objects.sources.ray import SourceRayObjectData

            try:
                num_explicit_rays = explicit_rays._check_shapes()
            except ValueError as e:
                raise ValueError("Error in explicit_rays argument: " + str(e)) from e

            if not rayfile:
                create_explicit_rays_output = True
                with tempfile.NamedTemporaryFile(suffix=".zrd") as temp_rayfile:
                    rayfile = ZRDFileOption(Path(temp_rayfile.name).name, ZRDFormatType.UncompressedFullData)
                logger.info(
                    "No rayfile provided for ray trace with explicit rays defined; using temporary "
                    "rayfile '%s' to save rays to for processing.",
                    rayfile.filename,
                )

            logdetail(
                logger,
                "Appending %d explicit rays to temporary source ray object(s) for ray trace.",
                num_explicit_rays,
            )
            with tighten_log_level("WARNING"):
                primary_wavenum = opsys.primary_wavelength.number
                for x, y, z, l, m, n, wavenum, power in explicit_rays:
                    tmp_source_rays.append(
                        opsys.append(
                            data=SourceRayObjectData(
                                num_analysis_rays=1,
                                x=x,
                                y=y,
                                z=z,
                                x_cosine=l,
                                y_cosine=m,
                                z_cosine=n,
                                wave_number=int(wavenum) if wavenum >= 0 else primary_wavenum,
                                power=power,
                            )
                        )
                    )

            logger.info("%d explicit rays will be traced from temporary source ray object(s).", num_explicit_rays)

        is_show_progress_auto = show_progress == "auto"
        restore_ray_values: dict["Parameter", int] | None = None
        if all_sources := tuple(opsys.filter_sources()):
            if num_rays_per_source is not None:
                if explicit_rays is None and (
                    (isinstance(num_rays_per_source, Mapping) and sum(num_rays_per_source.values()) == 0)
                    or num_rays_per_source == 0
                ):
                    raise RuntimeError("Number of rays per source override does not define any rays to trace!")

                logger.info("Using temporary number of rays per source override: %s", num_rays_per_source)
                restore_ray_values = {src.num_analysis_rays: src.num_analysis_rays.value for src in all_sources}
                with tighten_log_level("WARNING"):
                    for src in all_sources:
                        if src in tmp_source_rays:
                            continue

                        if isinstance(num_rays_per_source, Mapping):
                            src.num_analysis_rays = num_rays_per_source.get(
                                src.name, num_rays_per_source.get("*", src.num_analysis_rays.value)
                            )
                        else:
                            src.num_analysis_rays = num_rays_per_source

            if sources := tuple(src for src in all_sources if src.num_analysis_rays.value > 0):
                total_rays = sum(src.total_num_analysis_rays for src in sources)
                if is_show_progress_auto:
                    show_progress = total_rays >= int(1e6)

                implicit_sources = tuple(
                    src for src in all_sources if src not in tmp_source_rays and src.num_analysis_rays.value > 0
                )
                if implicit_sources:
                    logger.info(
                        "%d total rays will be traced from the following sources:\n  - %s",
                        total_rays,
                        "\n  - ".join(
                            (
                                f"{src.name} ({src.obj_type.name}): {src.total_num_analysis_rays} rays"
                                + (
                                    f" ({src.array_settings.getdata().description})"
                                    if src.array_settings is not None
                                    else ""
                                )
                            )
                            for src in implicit_sources
                        ),
                    )
            else:
                msg = f"All source(s) in system '{opsys.name}' have zero analysis rays. Cannot perform ray trace."
                raise RuntimeError(msg)
        else:
            msg = f"No sources defined in system '{opsys.name}'. Cannot perform ray trace."
            raise RuntimeError(msg)

        if is_show_progress_auto:
            show_progress |= split_rays if split_rays is not None else self.split_rays
            show_progress |= scatter_rays if scatter_rays is not None else self.scatter_rays

        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                num_cores=num_cores,
                use_pol=use_pol,
                ignore_err=ignore_err,
                split_rays=split_rays,
                scatter_rays=scatter_rays,
                rayfile=rayfile,
                pathfile=pathfile,
                ray_filter=ray_filter,
            ),
        )
        if restore_ray_values is not None:
            with tighten_log_level("WARNING"):
                for param, initial_rays in restore_ray_values.items():
                    param.value = initial_rays

        with tighten_log_level("WARNING"):
            for tmp_source in reversed(tmp_source_rays):
                opsys.remove(tmp_source)

        source_units = opsys.system_data.units.source_units

        settings_cache = self.get_last_settings()
        saving_rays: bool = settings_cache.get("save_rays", False)
        if not saving_rays:
            meta = NscRayTraceExecMetadata(
                **base_meta.asdict(),
                total_energy=Quantity(self.TheTool.GetTotalRayEnergy(), source_units),
                lost_energy=Quantity(self.TheTool.DeadRayErrors, source_units),
                lost_thresh=Quantity(self.TheTool.DeadRayThreshold, source_units),
            )
            return NscRayTraceOutput(meta, name=name)

        stg_rayfile: ZRDFileOption | SourceFileOption = settings_cache["rayfile"]
        if isinstance(stg_rayfile, ZRDFileOption):
            zrd_file = opsys.filepath.parent / str(stg_rayfile.filename)
            if zrd_file.is_file():
                logger.info("ZRD file successfully written to: '%s'", zrd_file)
            else:
                logger.error("Ray trace completed, but a ZRD file was not written to: '%s'", zrd_file)

            if create_explicit_rays_output and explicit_rays is not None:
                meta = NscRayTraceExplicitRaysExecMetadata(
                    **base_meta.asdict(),
                    total_energy=Quantity(self.TheTool.GetTotalRayEnergy(), source_units),
                    lost_energy=Quantity(self.TheTool.DeadRayErrors, source_units),
                    lost_thresh=Quantity(self.TheTool.DeadRayThreshold, source_units),
                    num_rays=len(explicit_rays),
                )
                return NscRayTraceExplicitRaysOutput(meta, opsys, zrd_file, name=name)

            meta = NscRayTraceGenZRDExecMetadata(
                **base_meta.asdict(),
                total_energy=Quantity(self.TheTool.GetTotalRayEnergy(), source_units),
                lost_energy=Quantity(self.TheTool.DeadRayErrors, source_units),
                lost_thresh=Quantity(self.TheTool.DeadRayThreshold, source_units),
                zrd_file=zrd_file,
                zrd_file_size=Quantity(zrd_file.stat().st_size if zrd_file.is_file() else 0, "byte"),
                zrd_format=stg_rayfile.format_type,
            )
            return NscRayTraceZRDOutput(meta, opsys, name=name)

        if proj_dir := opsys.project_directory:
            source_files_path = proj_dir / "Objects" / "Sources" / "Source Files"
        else:
            source_files_path = Path(get_zos().TheApplication.ObjectsDir) / "Sources" / "Source Files"
        filename = stg_rayfile.filename
        filename = filename.removeprefix(f"{SourceFileOption.extract_object_num(filename)}-")
        source_file = source_files_path / filename
        if source_file.is_file():
            logger.info("Source file successfully written to: '%s'", source_file)
        else:
            logger.error("Ray trace completed, but a source file was not written to: '%s'", source_file)

        meta = NscRayTraceGenSourceExecMetadata(
            **base_meta.asdict(),
            total_energy=Quantity(self.TheTool.GetTotalRayEnergy(), source_units),
            lost_energy=Quantity(self.TheTool.DeadRayErrors, source_units),
            lost_thresh=Quantity(self.TheTool.DeadRayThreshold, source_units),
            source_file=source_file,
        )
        return NscRayTraceSourceOutput(meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        num_cores: int | Literal["auto"] | None = None,
        use_pol: bool | None = None,
        ignore_err: bool | None = None,
        split_rays: bool | None = None,
        scatter_rays: bool | None = None,
        rayfile: str | bool | ZRDFileOption | SourceFileOption | Literal["default"] | None = None,
        pathfile: str | bool | None = None,
        ray_filter: str | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the NSC Ray Trace settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        num_cores : int | "auto"
            Number of CPU cores to use for the ray trace.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization calculations. This will automatically be set
            to True if `split_rays` is switched on.

            Default: None, meaning this setting will not be updated.

        ignore_err : bool
            Whether errors generated by ray tracing are to be ignored.

            Default: None, meaning this setting will not be updated.

        split_rays : bool
            Whether rays will split according to the interface properties.

            Default: None, meaning this setting will not be updated.

        scatter_rays : bool
            Whether rays will scatter according to the scatter properties of the interface.

            Default: None, meaning this setting will not be updated.

        rayfile : str | bool | :class:`.ZRDFileOption` | :class:`.SourceFileOption`
            Optional filename to which to save rays. This can be of a few different types as shown in the signature
            above. If set to ``False``, then saving rays will be switched off. If set to ``True`` then rays will be
            saved to a ZRD file with name equivalent to the lens file, by default; note that this is equivalent to
            setting this arg to a default-constructed :class:`.ZRDFileOption` instance.

            If you need to change the ZRD format type of the generated ZRD file (if saving to a ZRD), use the
            :class:`.ZRDFileOption` as that class has a ``format_type`` field for this purpose.

            Default: None, meaning this setting will not be updated.

        pathfile : str | bool
            Optional filename to which to save ray paths. Similarly to `rayfile`, set this to ``False`` to switch
            path file saving off.

            Default: None, meaning this setting will not be updated.

        ray_filter : str
            Optional filter to apply to ray trees when saving rays. This gets applied to each ray tree traced, and
            then only if the tree passes the given filter will it get saved to the :attr:`NscRayTraceTool.rayfile`.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                num_cores=num_cores,
                use_pol=use_pol,
                ignore_err=ignore_err,
                split_rays=split_rays,
                scatter_rays=scatter_rays,
                rayfile=rayfile,
                pathfile=pathfile,
                ray_filter=ray_filter,
            ),
        )

    def set_random_seed(self, seed: int):
        """Set a specific random `seed`, in order to trace a reproducible set of rays.

        Parameters
        ----------
        seed : int
            A non-zero seed value.
        """
        self.TheTool.SetRandomSeed(seed)

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        num_cores: int | Literal["auto"] | None = None,
        use_pol: bool | None = None,
        ignore_err: bool | None = None,
        split_rays: bool | None = None,
        scatter_rays: bool | None = None,
        rayfile: str | bool | ZRDFileOption | SourceFileOption | Literal["default"] | None = None,
        pathfile: str | bool | None = None,
        ray_filter: str | None = None,
        **_,
    ) -> Generator[SettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        num_cores : int | "auto"
            Number of CPU cores to use for the ray trace.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization calculations. This will automatically be set
            to True if `split_rays` is switched on.

            Default: None, meaning this setting will not be updated.

        ignore_err : bool
            Whether errors generated by ray tracing are to be ignored.

            Default: None, meaning this setting will not be updated.

        split_rays : bool
            Whether rays will split according to the interface properties.

            Default: None, meaning this setting will not be updated.

        scatter_rays : bool
            Whether rays will scatter according to the scatter properties of the interface.

            Default: None, meaning this setting will not be updated.

        rayfile : str | bool | :class:`.ZRDFileOption` | :class:`.SourceFileOption`
            Optional filename to which to save rays. This can be of a few different types as shown in the signature
            above. If set to ``False``, then saving rays will be switched off. If set to ``True`` then rays will be
            saved to a ZRD file with name equivalent to the lens file, by default; note that this is equivalent to
            setting this arg to a default-constructed :class:`.ZRDFileOption` instance.

            If you need to change the ZRD format type of the generated ZRD file (if saving to a ZRD), use the
            :class:`.ZRDFileOption` as that class has a ``format_type`` field for this purpose.

            Default: None, meaning this setting will not be updated.

        pathfile : str | bool
            Optional filename to which to save ray paths. Similarly to `rayfile`, set this to ``False`` to switch
            path file saving off.

            Default: None, meaning this setting will not be updated.

        ray_filter : str
            Optional filter to apply to ray trees when saving rays. This gets applied to each ray tree traced, and
            then only if the tree passes the given filter will it get saved to the :attr:`NscRayTraceTool.rayfile`.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        :class:`.SettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                num_cores=num_cores,
                use_pol=use_pol,
                ignore_err=ignore_err,
                split_rays=split_rays,
                scatter_rays=scatter_rays,
                rayfile=rayfile,
                pathfile=pathfile,
                ray_filter=ray_filter,
            ),
        ) as settings_view:
            yield settings_view
