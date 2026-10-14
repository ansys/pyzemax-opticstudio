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

"""Non-sequential mode quick focus optimization tool related classes."""

from contextlib import contextmanager
import logging
import math
from typing import Generator, Iterable, Literal

import numpy as np

from .. import Quantity
from .._setting_info import _WAVE_SETTING_INFO, _NscDetectorSettingInfo, _SettingInfo
from ..enums.tools import ToolType
from ..nsc_objects import NscObject
from ..opsys.nsc import NscSequence, NscSequenceGroup
from ..results.outputs.tools.nsc_quick_focus import (
    NscQuickFocusExecMetadata,
    NscQuickFocusOutput,
)
from ..sysdata.wavelength import Wavelength
from ..task import SettingsView, Task
from ..utilities._type_aliases import DoubleArrayQuantityTy, DoubleArrayTy
from ..utilities.misc import filter_none_to_dict
from .tool import Tool

logger = logging.getLogger(__name__)

_TY_CRITERION_TYPE = Literal["spot", "xspot", "yspot"]
_TY_SAMPLING_TYPE = Literal[257, 513, 1025, 2049, 4097, 8193, 16385, 32769, 65537, 131073]
_TY_SEQUENCE_TYPE = NscSequence | NscSequenceGroup | str | int
_TY_SNAP_TO_SEQUENCE_TYPE = NscSequence | str | int


def _validate_criterion(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "spot":
                return "SpotSizeRadial"
            case "xspot":
                return "SpotSizeXOnly"
            case "yspot":
                return "SpotSizeYOnly"

    raise ValueError(f"Expected criterion to be one of: {_TY_CRITERION_TYPE.__args__}")


def _convert_criterion(value, *_):
    match value:
        case "SpotSizeRadial":
            return "spot"
        case "SpotSizeXOnly":
            return "xspot"
        case "SpotSizeYOnly":
            return "yspot"


def _validate_sampling(value, *_):
    try:
        sampling = int(str(value).removeprefix("S_"))
    except (TypeError, ValueError) as ex:
        raise ValueError(f"Expected sampling to be one of: {_TY_SAMPLING_TYPE.__args__}") from ex

    if sampling not in _TY_SAMPLING_TYPE.__args__:
        raise ValueError(f"Expected sampling to be one of: {_TY_SAMPLING_TYPE.__args__}")
    return f"S_{sampling}"


def _convert_sampling(value, *_):
    return int(str(value).removeprefix("S_"))


def _validate_sequence(value, opsys, *_):
    if isinstance(value, NscSequence):
        if value.owner is not opsys.sequences:
            raise ValueError("Sequence is associated with a different optical system than the task!")
        return value
    if isinstance(value, NscSequenceGroup):
        if value.owner is not opsys.sequences:
            raise ValueError("Sequence group is associated with a different optical system than the task!")
        return value
    if isinstance(value, (str, int)):
        return value

    raise TypeError(f"Invalid type ({type(value)}) for sequence argument.")


def _validate_snap_to_sequence(value, opsys, *_):
    if isinstance(value, NscSequence):
        if value.owner is not opsys.sequences:
            raise ValueError("Sequence is associated with a different optical system than the task!")
        return value
    if isinstance(value, (str, int)):
        return value

    raise TypeError(f"Invalid type ({type(value)}) for snap_to_sequence argument.")


def _available_strings(Settings, name: str) -> tuple[str, ...]:
    return tuple(str(value) for value in getattr(Settings, name))


def _find_available_sequence_index(value: str, available_sequences: tuple[str, ...]) -> int:
    if value in available_sequences:
        return available_sequences.index(value)

    sequence_name_prefix = f"{value} :"
    for index, sequence in enumerate(available_sequences):
        if sequence.startswith(sequence_name_prefix):
            return index

    raise ValueError(f"NSC sequence '{value}' is not valid for the current tool settings.")


def _set_sequence(value, sview: SettingsView) -> bool:
    Settings = sview.owner._TheSettingsInterface
    if isinstance(value, NscSequence):
        try:
            Settings.SelectAvailableSequence(value.index)
        except Exception as ex:
            msg = f"NSC sequence at index {value.index} is not valid for the current tool settings."
            raise ValueError(msg) from ex
        return False

    if isinstance(value, NscSequenceGroup):
        available_groups = _available_strings(Settings, "AvailableSequenceGroups")
        try:
            Settings.SelectAvailableSequenceGroup(available_groups.index(value.name))
        except ValueError as ex:
            raise ValueError(
                f"NSC sequence group '{value.name}' is not valid for the current tool settings. Valid groups are: "
                f"{', '.join(available_groups)}"
            ) from ex
        return False

    if isinstance(value, int):
        try:
            Settings.SelectAvailableSequence(int(value))
        except Exception as ex:
            raise ValueError(f"NSC sequence index {value} is not valid for the current tool settings.") from ex
        return False

    available_groups = _available_strings(Settings, "AvailableSequenceGroups")
    if value in available_groups:
        Settings.SelectAvailableSequenceGroup(available_groups.index(value))
        return False

    available_sequences = _available_strings(Settings, "AvailableSequences")
    Settings.SelectAvailableSequence(_find_available_sequence_index(value, available_sequences))
    return False


def _set_snap_to_sequence(value, sview: SettingsView) -> bool:
    Settings = sview.owner._TheSettingsInterface
    if isinstance(value, NscSequence):
        try:
            Settings.SelectAvailableSnapToSequence(value.index)
        except Exception as ex:
            raise ValueError(f"NSC sequence at index {value.index} cannot be used as a snap-to sequence.") from ex
        return False

    if isinstance(value, int):
        try:
            Settings.SelectAvailableSnapToSequence(int(value))
        except Exception as ex:
            raise ValueError(f"NSC snap-to sequence index {value} is not valid for the current tool settings.") from ex
        return False

    available_sequences = _available_strings(Settings, "AvailableSnapToSequences")
    Settings.SelectAvailableSnapToSequence(_find_available_sequence_index(value, available_sequences))
    return False


def _tilts_from_rotation(rotation: DoubleArrayTy) -> DoubleArrayQuantityTy:
    tilts = np.array(
        [
            math.degrees(math.atan2(-1 * rotation[1, 2], rotation[2, 2])),
            math.degrees(math.asin(rotation[0, 2])),
            math.degrees(math.atan2(-1 * rotation[0, 1], rotation[0, 0])),
        ],
        dtype=np.float64,
    )
    return Quantity(tilts, "degree")


def _detector_pose(detector: NscObject) -> tuple[DoubleArrayQuantityTy, DoubleArrayQuantityTy, DoubleArrayTy]:
    rotation, position = detector.global_transform
    return position, _tilts_from_rotation(rotation), rotation


class NscQuickFocusTool(Tool):
    """A non-sequential quick focus optimizer tool."""

    _setting_metadata = {
        "detector": _NscDetectorSettingInfo("Detector"),
        "sequence": _SettingInfo("Sequence", validator=_validate_sequence, callback=_set_sequence),
        "snap_to_sequence": _SettingInfo(
            "SnapToSequence",
            validator=_validate_snap_to_sequence,
            callback=_set_snap_to_sequence,
        ),
        "enable_first_ray_snapping": _SettingInfo("EnableFirstRaySnapping"),
        "criterion": _SettingInfo("Criterion", validator=_validate_criterion, converter=_convert_criterion),
        "wavelength": _WAVE_SETTING_INFO,
        "sampling": _SettingInfo("Sampling", validator=_validate_sampling, converter=_convert_sampling),
    }

    _only_enabled_for = "nsc"

    def __init__(self, opsys=None):
        """Initialize the tool."""
        super().__init__(ToolType.NSCQuickFocus, opsys)

    @property
    def detector(self) -> NscObject:
        """The detector to optimize."""
        return self.settings_view.detector

    @detector.setter
    def detector(self, value: NscObject | str | int):
        self.settings_view.detector = value

    @property
    def sequence(self) -> str:
        """The selected sequence or sequence group."""
        return self.settings_view.sequence

    @sequence.setter
    def sequence(self, value: _TY_SEQUENCE_TYPE):
        self.settings_view.sequence = value

    @property
    def snap_to_sequence(self) -> str:
        """The reference sequence selected for detector snapping."""
        return self.settings_view.snap_to_sequence

    @snap_to_sequence.setter
    def snap_to_sequence(self, value: _TY_SNAP_TO_SEQUENCE_TYPE):
        self.settings_view.snap_to_sequence = value

    @property
    def enable_first_ray_snapping(self) -> bool:
        """Whether to use only the first traced ray of the snap-to sequence for detector snapping."""
        return self.settings_view.enable_first_ray_snapping

    @enable_first_ray_snapping.setter
    def enable_first_ray_snapping(self, value: bool):
        self.settings_view.enable_first_ray_snapping = value

    @property
    def criterion(self) -> _TY_CRITERION_TYPE:
        """The optimization criterion."""
        return self.settings_view.criterion

    @criterion.setter
    def criterion(self, value: _TY_CRITERION_TYPE):
        self.settings_view.criterion = value

    @property
    def wavelength(self) -> Wavelength | Literal["all"]:
        """The wavelength number to use, or ``"all"`` to use all wavelengths."""
        return self.settings_view.wavelength

    @wavelength.setter
    def wavelength(self, value: Wavelength | str | int | Literal["all"]):
        self.settings_view.wavelength = value

    @property
    def sampling(self) -> str:
        """The ray sampling grid size."""
        return self.settings_view.sampling

    @sampling.setter
    def sampling(self, value: _TY_SAMPLING_TYPE | str):
        self.settings_view.sampling = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        detector: NscObject | str | int | None = None,
        sequence: _TY_SEQUENCE_TYPE | None = None,
        snap_to_sequence: _TY_SNAP_TO_SEQUENCE_TYPE | None = None,
        enable_first_ray_snapping: bool | None = None,
        criterion: _TY_CRITERION_TYPE | None = None,
        wavelength: Wavelength | str | int | Literal["all"] | None = None,
        sampling: _TY_SAMPLING_TYPE | str | None = None,
        **_,
    ) -> NscQuickFocusOutput:
        """Execute NSC Quick Focus with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        detector : :class:`.NscObject` | str | int
            Detector to use in the calculation.

            This can be given as:
                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Default: None, which uses the currently selected detector.

        sequence : :class:`.NscSequence` | :class:`.NscSequenceGroup` | str | int
            The sequence, or sequence group, to use for the quick focus.

            Default: None, which uses the currently selected sequence / sequence group.

        snap_to_sequence : :class:`.NscSequence` | str | int
            Which sequence within the selected group (if a group is selected) to snap the detector rotation to. If a
            single sequence is selected, then this will automatically snap to that sequence.

            Default: None, which uses the currently selected snap to sequence within the group.

        enable_first_ray_snapping : bool
            Whether to enable first ray snapping during the quick focus.

            Default: None, which uses the currently selected setting for first ray snapping.

        criterion : {"spot", "xspot", "yspot"}
            The optimization criterion.

            Options are:

            - "spot": Spot size radial (default)
            - "xspot": Spot size X only
            - "yspot": Spot size Y only

            Default: None, which uses the currently selected criterion.

        wavelength : :class:`Wavelength` | str | int | {"all"}
            The wavelength to use for the quick focus. Use "all" to indicate all wavelengths.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, which uses the currently selected wavelength.

        sampling : int | str
            The sampling to use for the quick focus.

            Can be any of: 257, 513, 1025, 2049, 4097, 8193, 16385, 32769, 65537, 131073.

            Default: None, which uses the currently selected sampling.

        Returns
        -------
        out : :class:`NscQuickFocusOutput`
            The result of the quick focus operation.
        """
        selected_detector = (
            self.detector if detector is None else _NscDetectorSettingInfo._validate_nsc_object(detector, self.opsys)
        )
        initial_position, initial_tilt, initial_rotation = _detector_pose(selected_detector)
        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                detector=detector,
                sequence=sequence,
                snap_to_sequence=snap_to_sequence,
                enable_first_ray_snapping=enable_first_ray_snapping,
                criterion=criterion,
                wavelength=wavelength,
                sampling=sampling,
            ),
        )
        self.opsys.update()
        final_position, final_tilt, final_rotation = _detector_pose(selected_detector)

        for parameter_name in ("x", "y", "z", "tx", "ty", "tz"):
            getattr(selected_detector, parameter_name)._mark_changed()

        logger.info(
            "NSC Quick Focus adjusted detector '%s' global position; tilt\n   from %s; %s\n   to %s; %s",
            selected_detector.name,
            initial_position,
            initial_tilt,
            final_position,
            final_tilt,
        )
        settings_cache = self.get_last_settings()
        meta = NscQuickFocusExecMetadata(
            **base_meta.asdict(),
            detector=settings_cache["detector"].number,
            sequence=settings_cache["sequence"],
            snap_to_sequence=settings_cache["snap_to_sequence"],
            enable_first_ray_snapping=settings_cache["enable_first_ray_snapping"],
            criterion=settings_cache["criterion"],
            wavelength=settings_cache["wavelength"],
            sampling=settings_cache["sampling"],
            initial_detector_position=initial_position,
            initial_detector_tilt=initial_tilt,
            final_detector_position=final_position,
            final_detector_tilt=final_tilt,
            initial_detector_rotation=initial_rotation,
            final_detector_rotation=final_rotation,
        )
        return NscQuickFocusOutput(meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        detector: NscObject | str | int | None = None,
        sequence: _TY_SEQUENCE_TYPE | None = None,
        snap_to_sequence: _TY_SNAP_TO_SEQUENCE_TYPE | None = None,
        enable_first_ray_snapping: bool | None = None,
        criterion: _TY_CRITERION_TYPE | None = None,
        wavelength: Wavelength | str | int | Literal["all"] | None = None,
        sampling: _TY_SAMPLING_TYPE | str | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the NSC Quick Focus settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        detector : :class:`.NscObject` | str | int
            Detector to use in the calculation.

            This can be given as:
                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        sequence : :class:`.NscSequence` | :class:`.NscSequenceGroup` | str | int
            The sequence, or sequence group, to use for the quick focus.

            Default: None, meaning this setting will not be updated.

        snap_to_sequence : :class:`.NscSequence` | str | int
            Which sequence within the selected group (if a group is selected) to snap the detector rotation to. If a
            single sequence is selected, then this will automatically snap to that sequence.

            Default: None, meaning this setting will not be updated.

        enable_first_ray_snapping : bool
            Whether to enable first ray snapping during the quick focus.

            Default: None, meaning this setting will not be updated.

        criterion : {"spot", "xspot", "yspot"}
            The optimization criterion.

            Options are:

            - "spot": Spot size radial (default)
            - "xspot": Spot size X only
            - "yspot": Spot size Y only

            Default: None, meaning this setting will not be updated.

        wavelength : :class:`Wavelength` | str | int | {"all"}
            The wavelength to use for the quick focus. Use "all" to indicate all wavelengths.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        sampling : int | str
            The sampling to use for the quick focus.

            Can be any of: 257, 513, 1025, 2049, 4097, 8193, 16385, 32769, 65537, 131073.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`SettingsView`
            The current settings view for the NSC Quick Focus tool.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                detector=detector,
                sequence=sequence,
                snap_to_sequence=snap_to_sequence,
                enable_first_ray_snapping=enable_first_ray_snapping,
                criterion=criterion,
                wavelength=wavelength,
                sampling=sampling,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        detector: NscObject | str | int | None = None,
        sequence: _TY_SEQUENCE_TYPE | None = None,
        snap_to_sequence: _TY_SNAP_TO_SEQUENCE_TYPE | None = None,
        enable_first_ray_snapping: bool | None = None,
        criterion: _TY_CRITERION_TYPE | None = None,
        wavelength: Wavelength | str | int | Literal["all"] | None = None,
        sampling: _TY_SAMPLING_TYPE | str | None = None,
        **_,
    ) -> Generator[SettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        detector : :class:`.NscObject` | str | int
            Detector to use in the calculation.

            This can be given as:
                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        sequence : :class:`.NscSequence` | :class:`.NscSequenceGroup` | str | int
            The sequence, or sequence group, to use for the quick focus.

            Default: None, meaning this setting will not be updated.

        snap_to_sequence : :class:`.NscSequence` | str | int
            Which sequence within the selected group (if a group is selected) to snap the detector rotation to. If a
            single sequence is selected, then this will automatically snap to that sequence.

            Default: None, meaning this setting will not be updated.

        enable_first_ray_snapping : bool
            Whether to enable first ray snapping during the quick focus.

            Default: None, meaning this setting will not be updated.

        criterion : {"spot", "xspot", "yspot"}
            The optimization criterion.

            Options are:

            - "spot": Spot size radial (default)
            - "xspot": Spot size X only
            - "yspot": Spot size Y only

            Default: None, meaning this setting will not be updated.

        wavelength : :class:`Wavelength` | str | int | {"all"}
            The wavelength to use for the quick focus. Use "all" to indicate all wavelengths.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        sampling : int | str
            The sampling to use for the quick focus.

            Can be any of: 257, 513, 1025, 2049, 4097, 8193, 16385, 32769, 65537, 131073.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        :class:`.SettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                detector=detector,
                sequence=sequence,
                snap_to_sequence=snap_to_sequence,
                enable_first_ray_snapping=enable_first_ray_snapping,
                criterion=criterion,
                wavelength=wavelength,
                sampling=sampling,
            ),
        ) as settings_view:
            yield settings_view
