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

"""Aberration fan analysis classes."""

from contextlib import contextmanager
from typing import Generator, Iterable, Literal, cast

from .._setting_info import (
    _FIELD_SETTING_INFO,
    _SURF_SETTING_INFO,
    _WAVE_SETTING_INFO,
    _FieldSettingInfo,
    _SettingInfo,
    _validate_natural_number,
    _WavelengthSettingInfo,
)
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.fans import (
    FullFieldAberrationExecMetadata,
    FullFieldAberrationOutput,
    OpdFanExecMetadata,
    OpticalPathFanOutput,
    PupilAberrationFanOutput,
    PupilAberrFanExecMetadata,
    RayFanExecMetadata,
    RayFanOutput,
)
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import filter_none_to_dict
from ..utilities.units import to_quantity
from .analysis import Analysis, T_Out

_TY_FFA_ABERRATION_TYPE = Literal["defocus", "primary_astigmatism", "primary_coma", "specified_term"]
_TY_FFA_DECOMPOSITION = Literal["zernike_terms"]
_TY_FFA_DISPLAY = Literal["absolute", "relative", "average"]
_TY_FFA_FIELD_SHAPE = Literal["rectangular", "elliptical"]
_TY_FFA_PUPIL_SAMPLING = Literal[
    "32x32",
    "64x64",
    "128x128",
    "256x256",
    "512x512",
    "1024x1024",
    "2048x2048",
    "4096x4096",
    "8192x8192",
    "16384x16384",
]


def _normalize_enum_alias(value: str) -> str:
    return value.casefold().replace("-", "_").replace(" ", "_")


def _validate_enum_alias(value, mapping: dict[str, str], label: str):
    if isinstance(value, str):
        normalized = _normalize_enum_alias(value)
        for alias, api_name in mapping.items():
            if normalized in (alias, api_name.casefold()):
                return api_name

    raise ValueError(f"Expected {label} to be one of: {tuple(mapping)}")


def _convert_enum_alias(value, mapping: dict[str, str]):
    for alias, api_name in mapping.items():
        if value == api_name:
            return alias
    return value


_FFA_ABERRATION_TYPES = {
    "defocus": "Defocus",
    "primary_astigmatism": "PrimaryAstigmatism",
    "primary_coma": "PrimaryComa",
    "specified_term": "SpecifiedTerm",
}
_FFA_DECOMPOSITION_TYPES = {"zernike_terms": "ZernikeTerms"}
_FFA_DISPLAY_TYPES = {"absolute": "Absolute", "relative": "Relative", "average": "Average"}
_FFA_FIELD_SHAPES = {"rectangular": "Rectangular", "elliptical": "Elliptical"}


def _validate_ffa_aberration_type(value, *_):
    return _validate_enum_alias(value, _FFA_ABERRATION_TYPES, "aberration_type")


def _convert_ffa_aberration_type(value, *_):
    return _convert_enum_alias(value, _FFA_ABERRATION_TYPES)


def _validate_ffa_decomposition(value, *_):
    return _validate_enum_alias(value, _FFA_DECOMPOSITION_TYPES, "decomposition")


def _convert_ffa_decomposition(value, *_):
    return _convert_enum_alias(value, _FFA_DECOMPOSITION_TYPES)


def _validate_ffa_display(value, *_):
    return _validate_enum_alias(value, _FFA_DISPLAY_TYPES, "display")


def _convert_ffa_display(value, *_):
    return _convert_enum_alias(value, _FFA_DISPLAY_TYPES)


def _validate_ffa_field_shape(value, *_):
    return _validate_enum_alias(value, _FFA_FIELD_SHAPES, "field_shape")


def _convert_ffa_field_shape(value, *_):
    return _convert_enum_alias(value, _FFA_FIELD_SHAPES)


def _validate_ffa_pupil_sampling(value, *_):
    if isinstance(value, str):
        sampling = value.removeprefix("S_")
        if sampling in _TY_FFA_PUPIL_SAMPLING.__args__:
            return f"S_{sampling}"

    raise ValueError(f"Expected pupil_sampling to be one of: {_TY_FFA_PUPIL_SAMPLING.__args__}")


def _convert_ffa_pupil_sampling(value, *_):
    return value.removeprefix("S_")


def _validate_ffa_aberration_number(value, *_):
    value = int(value)
    if value < 0 or value > 231:
        raise ValueError("Aberration number must be in the range [0, 231].")
    return value


def _set_ffa_aberration_type(value, settings_view) -> bool:
    if value == "SpecifiedTerm":
        return False

    Settings = settings_view.owner._TheSettingsInterface
    if not Settings.SetAberrationByType(getattr(type(Settings.AberrationType), value)):
        raise ValueError(f"Could not set aberration type to {value}.")
    return False


def _set_ffa_aberration_number(value, settings_view) -> bool:
    if value == 0:
        return False

    Settings = settings_view.owner._TheSettingsInterface
    if not Settings.SetAberrationByNumber(value):
        raise ValueError(f"Could not set aberration number to {value}.")
    return False


class BaseFanAnalysis(Analysis[T_Out]):
    """Base class for aberration fan analysis types."""

    _setting_metadata = {
        "field": _FIELD_SETTING_INFO,
        "wave": _WAVE_SETTING_INFO,
        "num_rays": _SettingInfo("NumberOfRays"),
        "vignette_pupil": _SettingInfo("VignettedPupil"),
        "check_aper": _SettingInfo("CheckApertures"),
    }

    _only_enabled_for = "seq"

    @property
    def field(self) -> Field | Literal["all"]:
        """Field used in the calculation."""
        return self.settings_view.field

    @field.setter
    def field(self, value: Field | str | int | Literal["all"]):
        self.settings_view.field = value

    @property
    def wave(self) -> Wavelength | Literal["all"]:
        """Wavelength used in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | str | int | Literal["all"]):
        self.settings_view.wave = value

    @property
    def num_rays(self) -> int:
        """Number of rays traced per quadrant."""
        return self.settings_view.num_rays

    @num_rays.setter
    def num_rays(self, value: int):
        self.settings_view.num_rays = value

    @property
    def vignette_pupil(self) -> bool:
        """Whether the pupil data will be scaled to the unvignetted pupil."""
        return self.settings_view.vignette_pupil

    @vignette_pupil.setter
    def vignette_pupil(self, value: bool):
        self.settings_view.vignette_pupil = value

    @property
    def check_aper(self) -> bool:
        """Whether to check if rays pass all surface apertures."""
        return self.settings_view.check_aper

    @check_aper.setter
    def check_aper(self, value: bool):
        self.settings_view.check_aper = value


##### Optical Path Difference #####


class OpticalPathFanAnalysis(BaseFanAnalysis[OpticalPathFanOutput]):
    """A sequential mode OPD Fan analysis."""

    _setting_metadata = {
        **BaseFanAnalysis._setting_metadata,
        "surf": _SURF_SETTING_INFO,
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the OPD Fan analysis."""
        super().__init__(AnalysisType.OpticalPathFan, opsys, **kwargs)

    @property
    def surf(self) -> Surface:
        """Surface at which OPD is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | str | int):
        self.settings_view.surf = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        field: Field | str | int | Literal["all"] | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        **_,
    ) -> OpticalPathFanOutput:
        """Execute the OPD Fan analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the OPD is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: None, such that the current value of this setting is used.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, such that the current value of this setting is used.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, such that the current value of this setting is used.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, such that the current value of this setting is used.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.OpticalPathFanOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.seq import SeqSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]
        stg_field: Field | Literal["all"] = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        meta = OpdFanExecMetadata(
            **base_meta.asdict(),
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
            surf_info=stg_surf.get_basic_info(),
        )
        return OpticalPathFanOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        field: Field | str | int | Literal["all"] | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the OPD Fan analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the OPD is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, meaning this setting will not be updated.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, meaning this setting will not be updated.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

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
                    field=field,
                    wave=wave,
                    num_rays=num_rays,
                    vignette_pupil=vignette_pupil,
                    check_aper=check_aper,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        field: Field | str | int | Literal["all"] | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the OPD is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, meaning this setting will not be updated.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, meaning this setting will not be updated.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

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
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### Pupil Aberration #####


class PupilAberrationFanAnalysis(BaseFanAnalysis[PupilAberrationFanOutput]):
    """A sequential mode Pupil Aberration Fan analysis."""

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Pupil Aberration Fan analysis."""
        super().__init__(AnalysisType.PupilAberrationFan, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        field: Field | str | int | Literal["all"] | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        **_,
    ) -> PupilAberrationFanOutput:
        """Execute the Pupil Aberration Fan analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: None, such that the current value of this setting is used.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, such that the current value of this setting is used.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, such that the current value of this setting is used.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, such that the current value of this setting is used.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.PupilAberrationFanOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.seq import SeqSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_field: Field | Literal["all"] = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        meta = PupilAberrFanExecMetadata(
            **base_meta.asdict(),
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
        return PupilAberrationFanOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | Literal["all"] | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Pupil Aberration Fan analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, meaning this setting will not be updated.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, meaning this setting will not be updated.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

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
                    field=field,
                    wave=wave,
                    num_rays=num_rays,
                    vignette_pupil=vignette_pupil,
                    check_aper=check_aper,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | Literal["all"] | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, meaning this setting will not be updated.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, meaning this setting will not be updated.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### Ray Aberration #####

_TY_ABERR_COMP_TYPE = Literal["x", "y"]


def _validate_aberr_comp_type(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "x" | "aberration_x":
                return "Aberration_X"
            case "y" | "aberration_y":
                return "Aberration_Y"

    raise ValueError(f"Expected aberration component to be one of: {_TY_ABERR_COMP_TYPE.__args__}")


def _convert_aberr_comp_type(value, *_):
    match value:
        case "Aberration_X":
            return "x"
        case "Aberration_Y":
            return "y"


class RayFanAnalysis(BaseFanAnalysis[RayFanOutput]):
    """A sequential mode Ray Aberration Fan analysis."""

    _setting_metadata = {
        **BaseFanAnalysis._setting_metadata,
        "surf": _SURF_SETTING_INFO,
        "tangential": _SettingInfo(
            "Tangential", validator=_validate_aberr_comp_type, converter=_convert_aberr_comp_type
        ),
        "sagittal": _SettingInfo("Sagittal", validator=_validate_aberr_comp_type, converter=_convert_aberr_comp_type),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Ray Fan analysis."""
        super().__init__(AnalysisType.RayFan, opsys, **kwargs)

    @property
    def surf(self) -> Surface:
        """Surface at which Ray Fan is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | str | int):
        self.settings_view.surf = value

    @property
    def tangential(self) -> _TY_ABERR_COMP_TYPE:
        """Tangential fan aberration component, either 'x' or 'y'."""
        return self.settings_view.tangential

    @tangential.setter
    def tangential(self, value: _TY_ABERR_COMP_TYPE):
        self.settings_view.tangential = value

    @property
    def sagittal(self) -> _TY_ABERR_COMP_TYPE:
        """Sagittal fan aberration component, either 'x' or 'y'."""
        return self.settings_view.sagittal

    @sagittal.setter
    def sagittal(self, value: _TY_ABERR_COMP_TYPE):
        self.settings_view.sagittal = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        field: Field | str | int | Literal["all"] | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        tangential: _TY_ABERR_COMP_TYPE | None = None,
        sagittal: _TY_ABERR_COMP_TYPE | None = None,
        **_,
    ) -> RayFanOutput:
        """Execute the Ray Aberration Fan analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the Ray Aberration Fan is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: None, such that the current value of this setting is used.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, such that the current value of this setting is used.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, such that the current value of this setting is used.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, such that the current value of this setting is used.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: None, such that the current value of this setting is used.

        tangential : {"x", "y"}
            Tangential fan aberration component.

            Default: None, such that the current value of this setting is used.

        sagittal : {"x", "y"}
            Sagittal fan aberration component.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.RayFanOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.seq import SeqSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
                tangential=tangential,
                sagittal=sagittal,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]
        stg_field: Field | Literal["all"] = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        meta = RayFanExecMetadata(
            **base_meta.asdict(),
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
            surf_info=stg_surf.get_basic_info(),
            tangential=settings_cache["tangential"],
            sagittal=settings_cache["sagittal"],
        )
        return RayFanOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        field: Field | str | int | Literal["all"] | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        tangential: _TY_ABERR_COMP_TYPE | None = None,
        sagittal: _TY_ABERR_COMP_TYPE | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Ray Aberration Fan analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the Ray Aberration Fan is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, meaning this setting will not be updated.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, meaning this setting will not be updated.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: None, meaning this setting will not be updated.

        tangential : {"x", "y"}
            Tangential fan aberration component.

            Default: None, meaning this setting will not be updated.

        sagittal : {"x", "y"}
            Sagittal fan aberration component.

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
                    field=field,
                    wave=wave,
                    num_rays=num_rays,
                    vignette_pupil=vignette_pupil,
                    check_aper=check_aper,
                    tangential=tangential,
                    sagittal=sagittal,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        field: Field | str | int | Literal["all"] | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        tangential: _TY_ABERR_COMP_TYPE | None = None,
        sagittal: _TY_ABERR_COMP_TYPE | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the Ray Aberration Fan is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, meaning this setting will not be updated.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, meaning this setting will not be updated.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: None, meaning this setting will not be updated.

        tangential : {"x", "y"}
            Tangential fan aberration component.

            Default: None, meaning this setting will not be updated.

        sagittal : {"x", "y"}
            Sagittal fan aberration component.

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
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
                tangential=tangential,
                sagittal=sagittal,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### Full Field Aberration #####


def _validate_field_width(value, opsys, *_):
    return to_quantity(value, opsys.fields.units).m


def _convert_field_width(value, opsys, *_):
    return to_quantity(value, opsys.fields.units)


class FullFieldAberrationAnalysis(Analysis[FullFieldAberrationOutput]):
    """A sequential mode Full Field Aberration analysis."""

    _setting_metadata = {
        "field": _FieldSettingInfo("Field", allow_all=False),
        "wave": _WavelengthSettingInfo("Wavelength", allow_all=False),
        "field_shape": _SettingInfo(
            "FieldShape", validator=_validate_ffa_field_shape, converter=_convert_ffa_field_shape
        ),
        "x_field_width": _SettingInfo("XFieldWidth", validator=_validate_field_width, converter=_convert_field_width),
        "y_field_width": _SettingInfo("YFieldWidth", validator=_validate_field_width, converter=_convert_field_width),
        "x_field_sampling": _SettingInfo("XFieldSampling", validator=_validate_natural_number),
        "y_field_sampling": _SettingInfo("YFieldSampling", validator=_validate_natural_number),
        "pupil_sampling": _SettingInfo(
            "PupilSampling", validator=_validate_ffa_pupil_sampling, converter=_convert_ffa_pupil_sampling
        ),
        "display": _SettingInfo("Display", validator=_validate_ffa_display, converter=_convert_ffa_display),
        "decomposition": _SettingInfo(
            "Decomposition", validator=_validate_ffa_decomposition, converter=_convert_ffa_decomposition
        ),
        "maximum_term": _SettingInfo("MaximumTerm"),
        "aberration_type": _SettingInfo(
            "AberrationType",
            validator=_validate_ffa_aberration_type,
            converter=_convert_ffa_aberration_type,
            callback=_set_ffa_aberration_type,
        ),
        "aberration_number": _SettingInfo(
            "AberrationNumber", validator=_validate_ffa_aberration_number, callback=_set_ffa_aberration_number
        ),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Full Field Aberration analysis."""
        super().__init__(AnalysisType.FullFieldAberration, opsys, **kwargs)

    @property
    def field(self) -> Field:
        """Field used in the calculation."""
        return self.settings_view.field

    @field.setter
    def field(self, value: Field | str | int):
        self.settings_view.field = value

    @property
    def wave(self) -> Wavelength:
        """Wavelength used in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | str | int):
        self.settings_view.wave = value

    @property
    def field_shape(self) -> _TY_FFA_FIELD_SHAPE:
        """Shape of the sampled field region, either 'rectangular' or 'elliptical'."""
        return self.settings_view.field_shape

    @field_shape.setter
    def field_shape(self, value: _TY_FFA_FIELD_SHAPE):
        self.settings_view.field_shape = value

    @property
    def x_field_width(self) -> RealQuantityTy:
        """Field width in the x direction."""
        return self.settings_view.x_field_width

    @x_field_width.setter
    def x_field_width(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.x_field_width = value

    @property
    def y_field_width(self) -> RealQuantityTy:
        """Field width in the y direction."""
        return self.settings_view.y_field_width

    @y_field_width.setter
    def y_field_width(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.y_field_width = value

    @property
    def x_field_sampling(self) -> int:
        """Number of field samples in the x direction."""
        return self.settings_view.x_field_sampling

    @x_field_sampling.setter
    def x_field_sampling(self, value: int):
        self.settings_view.x_field_sampling = value

    @property
    def y_field_sampling(self) -> int:
        """Number of field samples in the y direction."""
        return self.settings_view.y_field_sampling

    @y_field_sampling.setter
    def y_field_sampling(self, value: int):
        self.settings_view.y_field_sampling = value

    @property
    def pupil_sampling(self) -> _TY_FFA_PUPIL_SAMPLING:
        """Resolution of the ray grid used to sample the pupil."""
        return self.settings_view.pupil_sampling

    @pupil_sampling.setter
    def pupil_sampling(self, value: _TY_FFA_PUPIL_SAMPLING):
        self.settings_view.pupil_sampling = value

    @property
    def display(self) -> _TY_FFA_DISPLAY:
        """Aberration display normalization, any of 'absolute', 'relative', or 'average'."""
        return self.settings_view.display

    @display.setter
    def display(self, value: _TY_FFA_DISPLAY):
        self.settings_view.display = value

    @property
    def decomposition(self) -> _TY_FFA_DECOMPOSITION:
        """Aberration decomposition basis."""
        return self.settings_view.decomposition

    @decomposition.setter
    def decomposition(self, value: _TY_FFA_DECOMPOSITION):
        self.settings_view.decomposition = value

    @property
    def maximum_term(self) -> int:
        """Maximum Zernike term included in the decomposition."""
        return self.settings_view.maximum_term

    @maximum_term.setter
    def maximum_term(self, value: int):
        self.settings_view.maximum_term = value

    @property
    def aberration_type(self) -> _TY_FFA_ABERRATION_TYPE:
        """Type of aberration to display.

        Can be any of:
        - 'defocus'
        - 'primary_astigmatism'
        - 'primary_coma'
        - 'specified_term'
        """
        return self.settings_view.aberration_type

    @aberration_type.setter
    def aberration_type(self, value: _TY_FFA_ABERRATION_TYPE):
        self.settings_view.aberration_type = value

    @property
    def aberration_number(self) -> int:
        """Zernike term number when displaying a specified term."""
        return self.settings_view.aberration_number

    @aberration_number.setter
    def aberration_number(self, value: int):
        self.settings_view.aberration_number = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        field_shape: _TY_FFA_FIELD_SHAPE | None = None,
        x_field_width: ConvertableToRealScalarQuantityTy | None = None,
        y_field_width: ConvertableToRealScalarQuantityTy | None = None,
        x_field_sampling: int | None = None,
        y_field_sampling: int | None = None,
        pupil_sampling: _TY_FFA_PUPIL_SAMPLING | None = None,
        display: _TY_FFA_DISPLAY | None = None,
        decomposition: _TY_FFA_DECOMPOSITION | None = None,
        maximum_term: int | None = None,
        aberration_type: _TY_FFA_ABERRATION_TYPE | None = None,
        aberration_number: int | None = None,
        **_,
    ) -> FullFieldAberrationOutput:
        """Execute the Full Field Aberration analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: None, such that the current value of this setting is used.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: None, such that the current value of this setting is used.

        field_shape : {"rectangular", "elliptical"}
            The shape of the sampled field region.

            Default: None, such that the current value of this setting is used.

        x_field_width : :class:`pint.Quantity` | float | int | str
            The width of the sampled field region in the x direction.

            Default: None, such that the current value of this setting is used.

        y_field_width : :class:`pint.Quantity` | float | int | str
            The width of the sampled field region in the y direction.

            Default: None, such that the current value of this setting is used.

        x_field_sampling : int
            The number of samples in the x direction for the sampled field region.

            Default: None, such that the current value of this setting is used.

        y_field_sampling : int
            The number of samples in the y direction for the sampled field region.

            Default: None, such that the current value of this setting is used.

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Resolution of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        display : {"absolute", "relative", "average"}
            Aberration display normalization type.

            Default: None, such that the current value of this setting is used.

        decomposition : {"zernike_terms"}
            Aberration decomposition basis.

            Default: None, such that the current value of this setting is used.

        maximum_term : int | None
            The maximum Zernike term to include in the decomposition.

            Default: None, such that the current value of this setting is used.

        aberration_type : {"defocus", "primary_astigmatism", "primary_coma", "specified_term"}
            The type of aberration to analyze.

            Default: None, such that the current value of this setting is used.

        aberration_number : int | None
            The specific aberration number to analyze when aberration_type is "specified_term".

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.FullFieldAberrationOutput`
            An object containing the results from the analysis execution.
        """
        if aberration_number is not None and aberration_type is None:
            aberration_type = "specified_term"

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                field_shape=field_shape,
                x_field_width=x_field_width,
                y_field_width=y_field_width,
                x_field_sampling=x_field_sampling,
                y_field_sampling=y_field_sampling,
                pupil_sampling=pupil_sampling,
                display=display,
                decomposition=decomposition,
                maximum_term=maximum_term,
                aberration_type=aberration_type,
                aberration_number=aberration_number,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_field: Field = settings_cache["field"]
        stg_wave: Wavelength = settings_cache["wave"]
        stg_ab_type = settings_cache["aberration_type"]
        stg_ab_num = settings_cache["aberration_number"]

        meta = FullFieldAberrationExecMetadata(
            **base_meta.asdict(),
            field={stg_field.name: stg_field.getdata()},
            wave={stg_wave.name: stg_wave.getdata()},
            field_shape=settings_cache["field_shape"],
            display=settings_cache["display"],
            aberration_type=stg_ab_type if stg_ab_num == 0 else None,
            aberration_number=stg_ab_num if stg_ab_num != 0 else None,
            field_units=self.opsys.fields.units,
        )
        return FullFieldAberrationOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        field_shape: _TY_FFA_FIELD_SHAPE | None = None,
        x_field_width: ConvertableToRealScalarQuantityTy | None = None,
        y_field_width: ConvertableToRealScalarQuantityTy | None = None,
        x_field_sampling: int | None = None,
        y_field_sampling: int | None = None,
        pupil_sampling: _TY_FFA_PUPIL_SAMPLING | None = None,
        display: _TY_FFA_DISPLAY | None = None,
        decomposition: _TY_FFA_DECOMPOSITION | None = None,
        maximum_term: int | None = None,
        aberration_type: _TY_FFA_ABERRATION_TYPE | None = None,
        aberration_number: int | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Full Field Aberration analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        field_shape : {"rectangular", "elliptical"}
            The shape of the sampled field region.

            Default: None, meaning this setting will not be updated.

        x_field_width : :class:`pint.Quantity` | float | int | str
            The width of the sampled field region in the x direction.

            Default: None, meaning this setting will not be updated.

        y_field_width : :class:`pint.Quantity` | float | int | str
            The width of the sampled field region in the y direction.

            Default: None, meaning this setting will not be updated.

        x_field_sampling : int
            The number of samples in the x direction for the sampled field region.

            Default: None, meaning this setting will not be updated.

        y_field_sampling : int
            The number of samples in the y direction for the sampled field region.

            Default: None, meaning this setting will not be updated.

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Resolution of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        display : {"absolute", "relative", "average"}
            Aberration display normalization type.

            Default: None, meaning this setting will not be updated.

        decomposition : {"zernike_terms"}
            Aberration decomposition basis.

            Default: None, meaning this setting will not be updated.

        maximum_term : int | None
            The maximum Zernike term to include in the decomposition.

            Default: None, meaning this setting will not be updated.

        aberration_type : {"defocus", "primary_astigmatism", "primary_coma", "specified_term"}
            The type of aberration to analyze.

            Default: None, meaning this setting will not be updated.

        aberration_number : int | None
            The specific aberration number to analyze when aberration_type is "specified_term".

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        if aberration_number is not None and aberration_type is None:
            aberration_type = "specified_term"

        return cast(
            ConfigSettingsView,
            super().settings(
                lock=lock,
                **filter_none_to_dict(
                    field=field,
                    wave=wave,
                    field_shape=field_shape,
                    x_field_width=x_field_width,
                    y_field_width=y_field_width,
                    x_field_sampling=x_field_sampling,
                    y_field_sampling=y_field_sampling,
                    pupil_sampling=pupil_sampling,
                    display=display,
                    decomposition=decomposition,
                    maximum_term=maximum_term,
                    aberration_type=aberration_type,
                    aberration_number=aberration_number,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        field_shape: _TY_FFA_FIELD_SHAPE | None = None,
        x_field_width: ConvertableToRealScalarQuantityTy | None = None,
        y_field_width: ConvertableToRealScalarQuantityTy | None = None,
        x_field_sampling: int | None = None,
        y_field_sampling: int | None = None,
        pupil_sampling: _TY_FFA_PUPIL_SAMPLING | None = None,
        display: _TY_FFA_DISPLAY | None = None,
        decomposition: _TY_FFA_DECOMPOSITION | None = None,
        maximum_term: int | None = None,
        aberration_type: _TY_FFA_ABERRATION_TYPE | None = None,
        aberration_number: int | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        field_shape : {"rectangular", "elliptical"}
            The shape of the sampled field region.

            Default: None, meaning this setting will not be updated.

        x_field_width : :class:`pint.Quantity` | float | int | str
            The width of the sampled field region in the x direction.

            Default: None, meaning this setting will not be updated.

        y_field_width : :class:`pint.Quantity` | float | int | str
            The width of the sampled field region in the y direction.

            Default: None, meaning this setting will not be updated.

        x_field_sampling : int
            The number of samples in the x direction for the sampled field region.

            Default: None, meaning this setting will not be updated.

        y_field_sampling : int
            The number of samples in the y direction for the sampled field region.

            Default: None, meaning this setting will not be updated.

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Resolution of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        display : {"absolute", "relative", "average"}
            Aberration display normalization type.

            Default: None, meaning this setting will not be updated.

        decomposition : {"zernike_terms"}
            Aberration decomposition basis.

            Default: None, meaning this setting will not be updated.

        maximum_term : int | None
            The maximum Zernike term to include in the decomposition.

            Default: None, meaning this setting will not be updated.

        aberration_type : {"defocus", "primary_astigmatism", "primary_coma", "specified_term"}
            The type of aberration to analyze.

            Default: None, meaning this setting will not be updated.

        aberration_number : int | None
            The specific aberration number to analyze when aberration_type is "specified_term".

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        if aberration_number is not None and aberration_type is None:
            aberration_type = "specified_term"

        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                field_shape=field_shape,
                x_field_width=x_field_width,
                y_field_width=y_field_width,
                x_field_sampling=x_field_sampling,
                y_field_sampling=y_field_sampling,
                pupil_sampling=pupil_sampling,
                display=display,
                decomposition=decomposition,
                maximum_term=maximum_term,
                aberration_type=aberration_type,
                aberration_number=aberration_number,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)
