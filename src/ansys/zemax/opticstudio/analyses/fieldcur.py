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

"""Field curvature and distortion analysis classes."""

from contextlib import contextmanager
import logging
from typing import Generator, Iterable, Literal, cast

from .. import Unit
from .._setting_info import (
    _WAVE_SETTING_INFO,
    _FieldSettingInfo,
    _SettingInfo,
)
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.fieldcur import (
    FieldCurvatureAndDistortionExecMetadata,
    FieldCurvatureAndDistortionOutput,
)
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities._type_aliases import RealValueOrQuantityTy
from ..utilities.misc import filter_none_to_dict
from ..utilities.units import dimensionless_quantity
from .analysis import Analysis

logger = logging.getLogger(__name__)

_TY_DISTORTION_TYPE = Literal["ftan-theta", "ftheta", "calibrated-ftan-theta", "calibrated-ftheta", "smia-tv"]
_TY_ORIENTATION = Literal["-x", "+x", "-y", "+y"]


def _validate_distortion_type(value, _, sview):
    if isinstance(value, str):
        match value.casefold():
            case "ftan-theta" | "f_tantheta":
                return "F_TanTheta"
            case "ftheta" | "f_theta":
                return "F_Theta"
            case "calibrated-ftan-theta" | "cal_f_tantheta":
                return "Cal_F_TanTheta"
            case "calibrated-ftheta" | "cal_f_theta":
                return "Cal_F_Theta"
            case "smia-tv" | "smia_tv":
                if not sview.use_relative_distortion:
                    logger.warning("Switching to relative distortion because SMIA-TV distortion type is selected.")
                    sview.use_relative_distortion = True
                return "SMIA_TV"

    raise ValueError(f"Expected distortion type to be one of: {_TY_DISTORTION_TYPE.__args__}")


def _convert_distortion_type(value, *_):
    match value:
        case "F_TanTheta":
            return "ftan-theta"
        case "F_Theta":
            return "ftheta"
        case "Cal_F_TanTheta":
            return "calibrated-ftan-theta"
        case "Cal_F_Theta":
            return "calibrated-ftheta"
        case "SMIA_TV":
            return "smia-tv"


def _validate_use_relative_distortion(value, _, sview):
    if bool(value):
        return "Percent"

    if sview.distortion_type == "smia-tv":
        logger.warning(
            "SMIA-TV distortion type always uses relative distortion. Ignoring attempt to set absolute distortion."
        )
        return "Percent"
    return "Absolute"


def _convert_use_relative_distortion(value, _, sview):
    if sview.distortion_type == "smia-tv":
        return True  # SMIA-TV distortion type always uses relative distortion

    match value:
        case "Percent":
            return True
        case "Absolute":
            return False


def _validate_orientation(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "-x" | "minus_x":
                return "Minus_X"
            case "+x" | "plus_x":
                return "Plus_X"
            case "-y" | "minus_y":
                return "Minus_Y"
            case "+y" | "plus_y":
                return "Plus_Y"

    raise ValueError(f"Expected orientation to be one of: {_TY_ORIENTATION.__args__}")


def _convert_orientation(value, *_):
    match value:
        case "Minus_X":
            return "-x"
        case "Plus_X":
            return "+x"
        case "Minus_Y":
            return "-y"
        case "Plus_Y":
            return "+y"


def _validate_reference_field(value, opsys, sview):
    if sview.distortion_type != "smia-tv":
        if value is not None:
            logger.warning("Reference field is only used for SMIA-TV distortion type. Ignoring specified value.")
        return 1

    if value is None:
        raise ValueError("SMIA-TV distortion type requires a reference field to be specified.")

    return _FieldSettingInfo("ReferenceField", allow_all=False)._validate_field(value, opsys, sview)


def _convert_reference_field(value, opsys, sview):
    if sview.distortion_type != "smia-tv":
        return None

    field = _FieldSettingInfo._convert_field(value, opsys)
    if field == "all":
        return None
    return field


def _validate_field_aspect_ratio(value, _, sview):
    if sview.distortion_type != "smia-tv" and value != 1:
        logger.warning("Field aspect ratio is only used for SMIA-TV distortion type. Ignoring specified value.")
        return 1

    value = dimensionless_quantity(value)
    if value.m <= 0:
        raise ValueError("Field aspect ratio must be a positive number.")
    return float(value.m)


def _convert_field_aspect_ratio(value: float, *_):
    return dimensionless_quantity(value).m


class FieldCurvatureAndDistortionAnalysis(Analysis):
    """A sequential mode field curvature and distortion analysis."""

    _setting_metadata = {
        "wave": _WAVE_SETTING_INFO,
        "distortion_type": _SettingInfo(
            "Distortion", validator=_validate_distortion_type, converter=_convert_distortion_type
        ),
        "use_relative_distortion": _SettingInfo(
            "DisplayAs", validator=_validate_use_relative_distortion, converter=_convert_use_relative_distortion
        ),
        "orientation": _SettingInfo("ScanType", validator=_validate_orientation, converter=_convert_orientation),
        "ignore_vignetting": _SettingInfo("IgnoreVignette"),
        "reference_field": _SettingInfo(
            "ReferenceField",
            needs_special_setter="Field",
            validator=_validate_reference_field,
            converter=_convert_reference_field,
        ),
        "field_aspect_ratio": _SettingInfo(
            "FieldAspectRatio",
            validator=_validate_field_aspect_ratio,
            converter=_convert_field_aspect_ratio,
        ),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None, **kwargs):
        """Initialize the field curvature and distortion analysis."""
        super().__init__(AnalysisType.FieldCurvatureAndDistortion, opsys=opsys, **kwargs)

    @property
    def wave(self) -> Wavelength | Literal["all"]:
        """Wavelength to analyze."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | str | int | Literal["all"]):
        self.settings_view.wave = value

    @property
    def distortion_type(self) -> _TY_DISTORTION_TYPE:
        """Type of distortion to analyze.

        Can be any of:
        - "ftan-theta"
        - "ftheta"
        - "calibrated-ftan-theta"
        - "calibrated-ftheta"
        - "smia-tv"
        """
        return self.settings_view.distortion_type

    @distortion_type.setter
    def distortion_type(self, value: _TY_DISTORTION_TYPE):
        self.settings_view.distortion_type = value

    @property
    def use_relative_distortion(self) -> bool:
        """Whether to report distortion as a percentage of the field height."""
        return self.settings_view.use_relative_distortion

    @use_relative_distortion.setter
    def use_relative_distortion(self, value: bool):
        self.settings_view.use_relative_distortion = value

    @property
    def orientation(self) -> _TY_ORIENTATION:
        """Direction of field, any of: "-x", "+x", "-y", "+y"."""
        return self.settings_view.orientation

    @orientation.setter
    def orientation(self, value: _TY_ORIENTATION):
        self.settings_view.orientation = value

    @property
    def ignore_vignetting(self) -> bool:
        """Whether to ignore vignetted rays."""
        return self.settings_view.ignore_vignetting

    @ignore_vignetting.setter
    def ignore_vignetting(self, value: bool):
        self.settings_view.ignore_vignetting = value

    @property
    def reference_field(self) -> Field | None:
        """The reference field to use for SMIA-TV distortion analysis. Ignored for other distortion types."""
        return self.settings_view.reference_field

    @reference_field.setter
    def reference_field(self, value: Field | str | int | None):
        self.settings_view.reference_field = value

    @property
    def field_aspect_ratio(self) -> float:
        """The aspect ratio of the field of view, defined as the ratio of the field height to the field width.

        Only used for SMIA-TV distortion type.
        """
        return self.settings_view.field_aspect_ratio

    @field_aspect_ratio.setter
    def field_aspect_ratio(self, value: RealValueOrQuantityTy):
        self.settings_view.field_aspect_ratio = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        orientation: _TY_ORIENTATION | None = None,
        distortion_type: _TY_DISTORTION_TYPE | None = None,
        use_relative_distortion: bool | None = None,
        ignore_vignetting: bool | None = None,
        reference_field: Field | str | int | None = None,
        field_aspect_ratio: RealValueOrQuantityTy | None = None,
        **_,
    ) -> FieldCurvatureAndDistortionOutput:
        """Execute the field curvature and distortion analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, such that the current value of this setting is used.

        orientation : {"-x", "+x", "-y", "+y"}
            Direction of field to analyze. "-x" and "+x" correspond to the horizontal direction, while
            "-y" and "+y" correspond to the vertical direction.

            Default: None, such that the current value of this setting is used.

        distortion_type : {"ftan-theta", "ftheta", "calibrated-ftan-theta", "calibrated-ftheta", "smia-tv"}
            Type of distortion to analyze.

            Default: None, such that the current value of this setting is used.

        use_relative_distortion : bool
            Whether to report distortion as a percentage of the field height. If False, distortion will be
            reported in the same units as the field curvature.

            Default: None, such that the current value of this setting is used.

        ignore_vignetting : bool
            Whether to ignore vignetted rays in the analysis.

            Default: None, such that the current value of this setting is used.

        reference_field : :class:`.Field` | str | int | None
            The reference field to use for SMIA-TV distortion analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            This setting is only used for the "smia-tv" distortion type, and is ignored for other distortion types.

            Default: None, such that the current value of this setting is used.

        field_aspect_ratio : float
            The aspect ratio of the field of view, defined as the ratio of the field height to the field width.

            This setting is only used for the "smia-tv" distortion type, and is ignored for other distortion types.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.FieldCurvatureAndDistortionOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                wave=wave,
                orientation=orientation,
                distortion_type=distortion_type,
                use_relative_distortion=use_relative_distortion,
                ignore_vignetting=ignore_vignetting,
                reference_field=reference_field,
                field_aspect_ratio=field_aspect_ratio,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        meta = FieldCurvatureAndDistortionExecMetadata(
            **base_meta.asdict(),
            waves=(
                {wav.name: wav.getdata() for wav in self.opsys.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
            orientation=settings_cache["orientation"],
            distortion_type=settings_cache["distortion_type"],
            used_relative_distortion=settings_cache["use_relative_distortion"],
            curvature_units=self.opsys.lens_units,
            distortion_units=Unit("%") if settings_cache["use_relative_distortion"] else self.opsys.lens_units,
        )
        return FieldCurvatureAndDistortionOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        orientation: _TY_ORIENTATION | None = None,
        distortion_type: _TY_DISTORTION_TYPE | None = None,
        use_relative_distortion: bool | None = None,
        ignore_vignetting: bool | None = None,
        reference_field: Field | str | int | None = None,
        field_aspect_ratio: RealValueOrQuantityTy | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the field curvature and distortion analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        orientation : {"-x", "+x", "-y", "+y"}
            Direction of field to analyze. "-x" and "+x" correspond to the horizontal direction, while
            "-y" and "+y" correspond to the vertical direction.

            Default: None, meaning this setting will not be updated.

        distortion_type : {"ftan-theta", "ftheta", "calibrated-ftan-theta", "calibrated-ftheta", "smia-tv"}
            Type of distortion to analyze.

            Default: None, meaning this setting will not be updated.

        use_relative_distortion : bool
            Whether to report distortion as a percentage of the field height. If False, distortion will be
            reported in the same units as the field curvature.

            Default: None, meaning this setting will not be updated.

        ignore_vignetting : bool
            Whether to ignore vignetted rays in the analysis.

            Default: None, meaning this setting will not be updated.

        reference_field : :class:`.Field` | str | int | None
            The reference field to use for SMIA-TV distortion analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            This setting is only used for the "smia-tv" distortion type, and is ignored for other distortion types.

            Default: None, meaning this setting will not be updated.

        field_aspect_ratio : float
            The aspect ratio of the field of view, defined as the ratio of the field height to the field width.

            This setting is only used for the "smia-tv" distortion type, and is ignored for other distortion types.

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
                    wave=wave,
                    orientation=orientation,
                    distortion_type=distortion_type,
                    use_relative_distortion=use_relative_distortion,
                    ignore_vignetting=ignore_vignetting,
                    reference_field=reference_field,
                    field_aspect_ratio=field_aspect_ratio,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        orientation: _TY_ORIENTATION | None = None,
        distortion_type: _TY_DISTORTION_TYPE | None = None,
        use_relative_distortion: bool | None = None,
        ignore_vignetting: bool | None = None,
        reference_field: Field | str | int | None = None,
        field_aspect_ratio: RealValueOrQuantityTy | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        orientation : {"-x", "+x", "-y", "+y"}
            Direction of field to analyze. "-x" and "+x" correspond to the horizontal direction, while
            "-y" and "+y" correspond to the vertical direction.

            Default: None, meaning this setting will not be updated.

        distortion_type : {"ftan-theta", "ftheta", "calibrated-ftan-theta", "calibrated-ftheta", "smia-tv"}
            Type of distortion to analyze.

            Default: None, meaning this setting will not be updated.

        use_relative_distortion : bool
            Whether to report distortion as a percentage of the field height. If False, distortion will be
            reported in the same units as the field curvature.

            Default: None, meaning this setting will not be updated.

        ignore_vignetting : bool
            Whether to ignore vignetted rays in the analysis.

            Default: None, meaning this setting will not be updated.

        reference_field : :class:`.Field` | str | int | None
            The reference field to use for SMIA-TV distortion analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            This setting is only used for the "smia-tv" distortion type, and is ignored for other distortion types.

            Default: None, meaning this setting will not be updated.

        field_aspect_ratio : float
            The aspect ratio of the field of view, defined as the ratio of the field height to the field width.

            This setting is only used for the "smia-tv" distortion type, and is ignored for other distortion types.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                wave=wave,
                orientation=orientation,
                distortion_type=distortion_type,
                use_relative_distortion=use_relative_distortion,
                ignore_vignetting=ignore_vignetting,
                reference_field=reference_field,
                field_aspect_ratio=field_aspect_ratio,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)
