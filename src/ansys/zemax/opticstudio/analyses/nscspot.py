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

"""NSC spot diagram analysis classes."""

from contextlib import contextmanager
import logging
from typing import Generator, Iterable, Literal, cast

from .._setting_info import (
    _WAVE_SETTING_INFO,
    _NscSequenceGroupSettingInfo,
    _NscSequenceSettingInfo,
    _NscSurfaceSettingInfo,
    _SettingInfo,
)
from ..enums.analyses import AnalysisType
from ..nsc_objects import NscObject, NscObjectFace
from ..opsys.nsc import NscSequence, NscSequenceGroup
from ..results.outputs.analyses.nscspot import NscSpotExecMetadata, NscSpotOutput
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities.misc import filter_none_to_dict
from .analysis import Analysis

_TY_PATTERN = Literal["dithered"]
_TY_REFER_TO = Literal["centroid", "middle", "vertex"]
_TY_WAVELENGTH = Wavelength | str | int | Literal["all", "source"]
_TY_SEQUENCE = NscSequence | str | int | Literal["all"]
_TY_OBJECT_FACE = NscObjectFace | tuple[NscObject | str | int, NscObjectFace | str | int] | str

_PATTERN_VALUES = ("dithered",)
_REFER_TO_VALUES = ("centroid", "middle", "vertex")

logger = logging.getLogger(__name__)


def _validate_ray_density(value, *_):
    return int(value)


def _validate_pattern(value, *_):
    if isinstance(value, str) and value.casefold() == "dithered":
        return "Dithered"
    raise ValueError(f"Expected pattern to be one of: {_PATTERN_VALUES}")


def _convert_pattern(value, *_):
    return value.lower()


def _validate_refer_to(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "centroid":
                return "Centroid"
            case "middle":
                return "Middle"
            case "vertex":
                return "Vertex"

    raise ValueError(f"Expected refer_to to be one of: {_REFER_TO_VALUES}")


def _convert_refer_to(value, *_):
    return value.lower()


def _validate_wavelength(value, opsys, settings):
    if isinstance(value, str) and value.casefold() == "source":
        return "source"
    return _WAVE_SETTING_INFO.validator(value, opsys, settings)  # type: ignore[misc]


def _convert_wavelength(value, opsys, settings):
    if hasattr(value, "GetWavelengthNumber"):
        wave_number = int(value.GetWavelengthNumber())
        if wave_number <= 0:
            name = str(settings.owner.TheSettings.GetWavelengthName())
            return "source" if name.casefold() == "source" else "all"
    return _WAVE_SETTING_INFO.converter(value, opsys, settings)  # type: ignore[misc]


class NscSpotAnalysis(Analysis[NscSpotOutput]):
    """A non-sequential spot analysis."""

    _setting_metadata = {
        "surf": _NscSurfaceSettingInfo("ObjectFace"),
        "group": _NscSequenceGroupSettingInfo("Group"),
        "sequence": _NscSequenceSettingInfo("Sequence"),
        "wavelength": _SettingInfo(
            "Wavelength",
            needs_special_setter="Wavelength",
            validator=_validate_wavelength,
            converter=_convert_wavelength,
        ),
        "ray_density": _SettingInfo("RayDensity", validator=_validate_ray_density),
        "pattern": _SettingInfo("Pattern", validator=_validate_pattern, converter=_convert_pattern),
        "refer_to": _SettingInfo("ReferTo", validator=_validate_refer_to, converter=_convert_refer_to),
        "use_direction_cosines": _SettingInfo("DirectionCosines"),
        "use_pol": _SettingInfo("UsePolarization"),
        "scatter_rays": _SettingInfo("ScatterRays"),
        "split_rays": _SettingInfo("SplitRays"),
    }

    _only_enabled_for = "nsc"

    def __init__(self, opsys=None, **kwargs):
        """Initialize the NSC Spot analysis."""
        super().__init__(AnalysisType.NSCSpotStandardNative, opsys, **kwargs)
        self.TheSettings.ShowAiryDisk = True

    @property
    def surf(self) -> NscObjectFace:
        """Object face where the spot is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: _TY_OBJECT_FACE):
        self.settings_view.surf = value

    @property
    def group(self) -> NscSequenceGroup | Literal["all"]:
        """Named sequence group used in the calculation."""
        return self.settings_view.group

    @group.setter
    def group(self, value: NscSequenceGroup | str | int):
        self.settings_view.group = value

    @property
    def sequence(self) -> NscSequence | Literal["all"]:
        """Sequence used in the calculation."""
        return self.settings_view.sequence

    @sequence.setter
    def sequence(self, value: _TY_SEQUENCE):
        self.settings_view.sequence = value

    @property
    def wavelength(self) -> Wavelength | Literal["all", "source"]:
        """Wavelength used in the calculation, or source wavelength mode."""
        wave_number = int(self.TheSettings.Wavelength.GetWavelengthNumber())
        if wave_number <= 0:
            name = str(self.TheSettings.GetWavelengthName())
            return "source" if name.casefold() == "source" else "all"
        return self.settings_view.wavelength

    @wavelength.setter
    def wavelength(self, value: _TY_WAVELENGTH):
        if value == "source":
            self.TheSettings.UseSourceWavelength()
        else:
            self.settings_view.wavelength = value

    @property
    def ray_density(self) -> int:
        """Density / sampling of the ray grid."""
        return self.settings_view.ray_density

    @ray_density.setter
    def ray_density(self, value: int):
        self.settings_view.ray_density = value

    @property
    def pattern(self) -> _TY_PATTERN:
        """The pattern of rays as they appear in a pupil plane."""
        return self.settings_view.pattern

    @pattern.setter
    def pattern(self, value: _TY_PATTERN):
        self.settings_view.pattern = value

    @property
    def refer_to(self) -> _TY_REFER_TO:
        """The reference point for the calculations."""
        return self.settings_view.refer_to

    @refer_to.setter
    def refer_to(self, value: _TY_REFER_TO):
        self.settings_view.refer_to = value

    @property
    def use_direction_cosines(self) -> bool:
        """Whether to compute ray direction cosines instead of spatial coordinates."""
        return self.settings_view.use_direction_cosines

    @use_direction_cosines.setter
    def use_direction_cosines(self, value: bool):
        self.settings_view.use_direction_cosines = value

    @property
    def use_pol(self) -> bool:
        """Whether polarization is considered in the calculation."""
        return self.settings_view.use_pol

    @use_pol.setter
    def use_pol(self, value: bool):
        self.settings_view.use_pol = value

    @property
    def scatter_rays(self) -> bool:
        """Whether rays will be statistically scattered where appropriate."""
        return self.settings_view.scatter_rays

    @scatter_rays.setter
    def scatter_rays(self, value: bool):
        self.settings_view.scatter_rays = value

    @property
    def split_rays(self) -> bool:
        """Whether split rays are traced."""
        return self.settings_view.split_rays

    @split_rays.setter
    def split_rays(self, value: bool):
        self.settings_view.split_rays = value

    def _pre_run_hook(self, auto_split_rays: bool = False, **_):
        if auto_split_rays:
            sequence = self.sequence
            if sequence != "all":
                self.split_rays = sequence.requires_splitting
                if self.split_rays:
                    logger.info(
                        "Auto-split rays: Sequence '%s' requires splitting, so split_rays is set to True.",
                        sequence.name,
                    )
                else:
                    logger.info(
                        "Auto-split rays: Sequence '%s' does not require splitting, so split_rays is set to False.",
                        sequence.name,
                    )
            else:
                group = self.group
                if group != "all":
                    self.split_rays = any(seq.requires_splitting for seq in group.sequences)
                    if self.split_rays:
                        logger.info(
                            "Auto-split rays: Group '%s' contains sequences that require splitting, "
                            "so split_rays is set to True.",
                            group.name,
                        )
                    else:
                        logger.info(
                            "Auto-split rays: Group '%s' contains no sequences that require splitting, "
                            "so split_rays is set to False.",
                            group.name,
                        )

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: _TY_OBJECT_FACE | None = None,
        group: NscSequenceGroup | str | int | None = None,
        sequence: _TY_SEQUENCE | None = None,
        wavelength: _TY_WAVELENGTH | None = None,
        ray_density: int | None = None,
        pattern: _TY_PATTERN | None = None,
        refer_to: _TY_REFER_TO | None = None,
        use_direction_cosines: bool | None = None,
        use_pol: bool | None = None,
        scatter_rays: bool | None = None,
        split_rays: bool | Literal["auto"] | None = None,
        **_,
    ) -> NscSpotOutput:
        """Execute the NSC Spot analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.NscObjectFace` | str | tuple[:class:`.NscObject` | str | int, int | str]
            Object face to analyze.

            This can be given as:
                - a :class:`.NscObjectFace` instance directly (for example, ``opsys.stop_object.clear_face``)
                - a string representing the object-face (for example, "5.1" - meaning object 5, face 1)
                - a tuple of the object and face (for example, ``(5, 1)`` - meaning object 5, face 1)

            Default: None, such that the current value of this setting is used.

        group : :class:`.NscSequenceGroup` | str | int | {"all"}
            The sequence group to use for the analysis.

            This can be given as:
                - a :class:`.NscSequenceGroup` instance directly (for example, ``opsys.sequences.get_group("Direct")``)
                - a string representing the group name (for example, "Direct")
                - an integer group number (1-based indexing)

            If specified as "all" then all sequences in the system will be used, regardless of their group membership.

            Default: None, such that the current value of this setting is used.

        sequence : :class:`.NscSequence` | str | int | {"all"}
            The sequence to use for the analysis.

            This can be given as:
                - a :class:`.NscSequence` instance directly (for example, ``opsys.sequences[1]``)
                - a string representing the sequence name (for example, "SEQ1")
                - an integer sequence number (1-based indexing)

            Default: None, such that the current value of this setting is used.

        wavelength : :class:`.Wavelength` | str | int | {"all", "source"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: None, such that the current value of this setting is used.

        ray_density : int
            The number of rays to trace per source for the analysis.

            Default: None, such that the current value of this setting is used.

        pattern : {"dithered"}
            The ray pattern to use for the analysis.

            Default: None, such that the current value of this setting is used.

        refer_to : {"centroid", "middle", "vertex"}
            The reference point to use for the analysis.

            Default: None, such that the current value of this setting is used.

        use_direction_cosines : bool
            Whether to use direction cosines for the analysis.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to enable polarization for the analysis.

            Default: None, such that the current value of this setting is used.

        scatter_rays : bool
            Whether to scatter rays for the analysis.

            Default: None, such that the current value of this setting is used.

        split_rays : bool | {"auto"}
            Whether to split rays for the analysis. If "auto" is specified, then splitting
            will be automatically enabled if the selected sequence(s) requires splitting.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.NscSpotOutput`
            An object containing the results from the analysis execution.
        """
        opsys = self.opsys.infer_as("nsc")

        with opsys.sequences.open_session():
            TheResults, base_meta = self._base_run(
                show_progress=show_progress,
                pre_run_hook_kwargs={"auto_split_rays": split_rays == "auto"},
                **filter_none_to_dict(
                    surf=surf,
                    group=group,
                    sequence=sequence,
                    wavelength=wavelength,
                    ray_density=ray_density,
                    pattern=pattern,
                    refer_to=refer_to,
                    use_direction_cosines=use_direction_cosines,
                    use_pol=use_pol,
                    scatter_rays=scatter_rays,
                    split_rays=split_rays if split_rays != "auto" else None,
                ),
            )

            settings_cache = self.get_last_settings()
            stg_object_face: NscObjectFace = settings_cache["surf"]
            stg_group: NscSequenceGroup | Literal["all"] = settings_cache["group"]
            stg_sequence: NscSequence | Literal["all"] = settings_cache["sequence"]
            stg_wavelength: Wavelength | Literal["all", "source"] = settings_cache["wavelength"]

            if isinstance(stg_object_face, NscObjectFace):
                surf_info = stg_object_face.owner.get_basic_info()
                face = stg_object_face.name

            meta = NscSpotExecMetadata(
                **base_meta.asdict(),
                surf_info=surf_info,
                face=face,
                group=stg_group.name if stg_group != "all" else "all",
                sequences=self._get_sequence_metadata(stg_sequence, stg_group),
                waves=self._get_wave_metadata(stg_wavelength),  # pyright: ignore[reportArgumentType]
                wave_numbers=self._get_wave_numbers(stg_wavelength),  # pyright: ignore[reportArgumentType]
                refer_to=settings_cache["refer_to"],
                used_dir_cosines=settings_cache["use_direction_cosines"],
                used_pol=settings_cache["use_pol"],
                scatter_rays=settings_cache["scatter_rays"],
                split_rays=settings_cache["split_rays"],
                lens_units=self.opsys.lens_units,
                source_units=self.opsys.system_data.units.source_units,
            )
        return NscSpotOutput(TheResults, meta, name=name)

    def _get_sequence_metadata(
        self, sequence: NscSequence | Literal["all"], group: NscSequenceGroup | Literal["all"]
    ) -> dict[str, str]:
        if sequence == "all":
            return (
                {seq.name: str(seq) for seq in group.sequences}
                if group != "all"
                else {seq.name: str(seq) for seq in self.opsys.sequences}
            )
        return {sequence.name: str(sequence)}

    def _get_wave_metadata(self, wavelength: Wavelength | Literal["all", "source"]):
        if wavelength == "source":
            return {"source": None}
        if wavelength == "all":
            return {wav.name: wav.getdata() for wav in self.opsys.system_data.wavelengths}
        return {wavelength.name: wavelength.getdata()}

    def _get_wave_numbers(self, wavelength: Wavelength | Literal["all", "source"]):
        if wavelength == "source":
            return {"source": None}
        if wavelength == "all":
            return {wav.name: wav.number for wav in self.opsys.system_data.wavelengths}
        return {wavelength.name: wavelength.number}

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: _TY_OBJECT_FACE | None = None,
        group: NscSequenceGroup | str | int | None = None,
        sequence: _TY_SEQUENCE | None = None,
        wavelength: _TY_WAVELENGTH | None = None,
        ray_density: int | None = None,
        pattern: _TY_PATTERN | None = None,
        refer_to: _TY_REFER_TO | None = None,
        use_direction_cosines: bool | None = None,
        use_pol: bool | None = None,
        scatter_rays: bool | None = None,
        split_rays: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the NSC Spot analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.NscObjectFace` | str | tuple[:class:`.NscObject` | str | int, int | str]
            Object face to analyze.

            This can be given as:
                - a :class:`.NscObjectFace` instance directly (for example, ``opsys.stop_object.clear_face``)
                - a string representing the object-face (for example, "5.1" - meaning object 5, face 1)
                - a tuple of the object and face (for example, ``(5, 1)`` - meaning object 5, face 1)

            Default: None, meaning this setting will not be updated.

        group : :class:`.NscSequenceGroup` | str | int | {"all"}
            The sequence group to use for the analysis.

            This can be given as:
                - a :class:`.NscSequenceGroup` instance directly (for example, ``opsys.sequences.get_group("Direct")``)
                - a string representing the group name (for example, "Direct")
                - an integer group number (1-based indexing)

            If specified as "all" then all sequences in the system will be used, regardless of their group membership.

            Default: None, meaning this setting will not be updated.

        sequence : :class:`.NscSequence` | str | int | {"all"}
            The sequence to use for the analysis.

            This can be given as:
                - a :class:`.NscSequence` instance directly (for example, ``opsys.sequences[1]``)
                - a string representing the sequence name (for example, "SEQ1")
                - an integer sequence number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        wavelength : :class:`.Wavelength` | str | int | {"all", "source"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        ray_density : int
            The number of rays to trace per source for the analysis.

            Default: None, meaning this setting will not be updated.

        pattern : {"dithered"}
            The ray pattern to use for the analysis.

            Default: None, meaning this setting will not be updated.

        refer_to : {"centroid", "middle", "vertex"}
            The reference point to use for the analysis.

            Default: None, meaning this setting will not be updated.

        use_direction_cosines : bool
            Whether to use direction cosines for the analysis.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization for the analysis.

            Default: None, meaning this setting will not be updated.

        scatter_rays : bool
            Whether to scatter rays for the analysis.

            Default: None, meaning this setting will not be updated.

        split_rays : bool | {"auto"}
            Whether to split rays for the analysis. If "auto" is specified, then splitting
            will be automatically enabled if the selected sequence(s) requires splitting.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        return cast(
            ConfigSettingsView,
            super().settings(
                lock=lock,
                **filter_none_to_dict(
                    surf=surf,
                    group=group,
                    sequence=sequence,
                    wavelength=wavelength,
                    ray_density=ray_density,
                    pattern=pattern,
                    refer_to=refer_to,
                    use_direction_cosines=use_direction_cosines,
                    use_pol=use_pol,
                    scatter_rays=scatter_rays,
                    split_rays=split_rays,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: _TY_OBJECT_FACE | None = None,
        group: NscSequenceGroup | str | int | None = None,
        sequence: _TY_SEQUENCE | None = None,
        wavelength: _TY_WAVELENGTH | None = None,
        ray_density: int | None = None,
        pattern: _TY_PATTERN | None = None,
        refer_to: _TY_REFER_TO | None = None,
        use_direction_cosines: bool | None = None,
        use_pol: bool | None = None,
        scatter_rays: bool | None = None,
        split_rays: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.NscObjectFace` | str | tuple[:class:`.NscObject` | str | int, int | str]
            Object face to analyze.

            This can be given as:
                - a :class:`.NscObjectFace` instance directly (for example, ``opsys.stop_object.clear_face``)
                - a string representing the object-face (for example, "5.1" - meaning object 5, face 1)
                - a tuple of the object and face (for example, ``(5, 1)`` - meaning object 5, face 1)

            Default: None, meaning this setting will not be updated.

        group : :class:`.NscSequenceGroup` | str | int | {"all"}
            The sequence group to use for the analysis.

            This can be given as:
                - a :class:`.NscSequenceGroup` instance directly (for example, ``opsys.sequences.get_group("Direct")``)
                - a string representing the group name (for example, "Direct")
                - an integer group number (1-based indexing)

            If specified as "all" then all sequences in the system will be used, regardless of their group membership.

            Default: None, meaning this setting will not be updated.

        sequence : :class:`.NscSequence` | str | int | {"all"}
            The sequence to use for the analysis.

            This can be given as:
                - a :class:`.NscSequence` instance directly (for example, ``opsys.sequences[1]``)
                - a string representing the sequence name (for example, "SEQ1")
                - an integer sequence number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        wavelength : :class:`.Wavelength` | str | int | {"all", "source"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        ray_density : int
            The number of rays to trace per source for the analysis.

            Default: None, meaning this setting will not be updated.

        pattern : {"dithered"}
            The ray pattern to use for the analysis.

            Default: None, meaning this setting will not be updated.

        refer_to : {"centroid", "middle", "vertex"}
            The reference point to use for the analysis.

            Default: None, meaning this setting will not be updated.

        use_direction_cosines : bool
            Whether to use direction cosines for the analysis.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization for the analysis.

            Default: None, meaning this setting will not be updated.

        scatter_rays : bool
            Whether to scatter rays for the analysis.

            Default: None, meaning this setting will not be updated.

        split_rays : bool | {"auto"}
            Whether to split rays for the analysis. If "auto" is specified, then splitting
            will be automatically enabled if the selected sequence(s) requires splitting.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                surf=surf,
                group=group,
                sequence=sequence,
                wavelength=wavelength,
                ray_density=ray_density,
                pattern=pattern,
                refer_to=refer_to,
                use_direction_cosines=use_direction_cosines,
                use_pol=use_pol,
                scatter_rays=scatter_rays,
                split_rays=split_rays,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)
