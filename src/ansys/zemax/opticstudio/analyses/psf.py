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

"""PSF analysis classes."""

from contextlib import contextmanager
from typing import Generator, Iterable, Literal, cast

from .._setting_info import _SURF_SETTING_INFO, _WAVE_SETTING_INFO, _FieldSettingInfo, _SettingInfo
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.psf import (
    FftPsfExecMetadata,
    FftPsfLineEdgeSpreadExecMetadata,
    FftPsfLineEdgeSpreadOutput,
    FftPsfOutput,
    HuygensPsfExecMetadata,
    HuygensPsfOutput,
)
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import filter_none_to_dict
from ..utilities.units import to_quantity
from .analysis import Analysis, T_Out

_TY_PSF_TYPE = Literal["intensity", "phase", "real", "imag"]
_TY_ROTATION = Literal[0, 90, 180, 270]
_TY_SAMPLING = Literal[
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


def _validate_psf_type(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "linear" | "log" | "intensity":
                return "Linear"
            case "phase":
                return "Phase"
            case "real":
                return "Real"
            case "imag" | "imaginary":
                return "Imaginary"

    raise ValueError(f"Expected data_type to be one of: {_TY_PSF_TYPE.__args__}")


def _convert_psf_type(value, *_):
    match value:
        case "Linear" | "Log":
            return "intensity"
        case "Phase":
            return "phase"
        case "Real":
            return "real"
        case "Imaginary":
            return "imag"


def _validate_rotation(value, _, sview):
    if value not in _TY_ROTATION.__args__:
        raise ValueError(f"Expected rotation to be one of: {_TY_ROTATION.__args__}")

    a_type: AnalysisType = getattr(sview.owner, "analysis_type")
    match a_type:
        case AnalysisType.FftPsf:
            return f"CW{value}"
        case AnalysisType.HuygensPsf:
            return f"Rotate_{value}"


def _convert_rotation(value, _, sview):
    a_type: AnalysisType = getattr(sview.owner, "analysis_type")
    match a_type:
        case AnalysisType.FftPsf:
            return int(value.removeprefix("CW"))
        case AnalysisType.HuygensPsf:
            return int(value.removeprefix("Rotate_"))


def _validate_image_delta(value, *_):
    return to_quantity(value, "um").m


def _convert_image_delta(value, *_):
    return to_quantity(value, "um")


class BasePsfAnalysis(Analysis[T_Out]):
    """Base class for PSF analyses."""

    _setting_metadata = {
        "field": _FieldSettingInfo("Field", allow_all=False),
        "wave": _WAVE_SETTING_INFO,
        "psf_type": _SettingInfo("Type", validator=_validate_psf_type, converter=_convert_psf_type),
        "rotation": _SettingInfo("Rotation", validator=_validate_rotation, converter=_convert_rotation),
        "image_delta": _SettingInfo("ImageDelta", validator=_validate_image_delta, converter=_convert_image_delta),
        "use_pol": _SettingInfo("UsePolarization"),
        "normalize": _SettingInfo("Normalize"),
    }

    _only_enabled_for = "seq"

    @property
    def field(self) -> Field:
        """Field used in the calculation."""
        return self.settings_view.field

    @field.setter
    def field(self, value: Field | str | int):
        self.settings_view.field = value

    @property
    def wave(self) -> Wavelength | Literal["all"]:
        """Wavelength used in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | str | int | Literal["all"]):
        self.settings_view.wave = value

    @property
    def psf_type(self) -> _TY_PSF_TYPE:
        """Type of data."""
        return self.settings_view.psf_type

    @psf_type.setter
    def psf_type(self, value: _TY_PSF_TYPE):
        self.settings_view.psf_type = value

    @property
    def rotation(self) -> _TY_ROTATION:
        """Rotation of the PSF profile in degrees."""
        return self.settings_view.rotation

    @rotation.setter
    def rotation(self, value: _TY_ROTATION):
        self.settings_view.rotation = value

    @property
    def image_delta(self) -> RealQuantityTy:
        """Distance between points in image space.

        If zero, a default spacing is used. If negative, the image delta is set to the
        maximum allowed value and the full sampling grid is used.
        """
        return self.settings_view.image_delta

    @image_delta.setter
    def image_delta(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.image_delta = value

    @property
    def use_pol(self) -> bool:
        """Whether polarization is considered in the calculation."""
        return self.settings_view.use_pol

    @use_pol.setter
    def use_pol(self, value: bool):
        self.settings_view.use_pol = value

    @property
    def normalize(self) -> bool:
        """Whether peak intensity will be normalized to unity."""
        return self.settings_view.normalize

    @normalize.setter
    def normalize(self, value: bool):
        self.settings_view.normalize = value


##### FFT-PSF #####


def _validate_psf_sampling(value, *_):
    if value not in _TY_SAMPLING.__args__:
        raise ValueError(f"Expected sampling to be one of: {_TY_SAMPLING.__args__}")
    return f"PsfS_{value}"


def _convert_psf_sampling(value, *_):
    return value.removeprefix("PsfS_")


class FftPsfAnalysis(BasePsfAnalysis[FftPsfOutput]):
    """A sequential mode FFT-PSF analysis."""

    _setting_metadata = {
        **BasePsfAnalysis._setting_metadata,
        "surf": _SURF_SETTING_INFO,
        "sampling": _SettingInfo("SampleSize", validator=_validate_psf_sampling, converter=_convert_psf_sampling),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None, **kwargs):
        """Initialize the FFT-PSF analysis."""
        super().__init__(AnalysisType.FftPsf, opsys, **kwargs)

    @property
    def surf(self) -> Surface:
        """Surface at which PSF is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | str | int):
        self.settings_view.surf = value

    @property
    def sampling(self) -> _TY_SAMPLING:
        """Resolution of ray grid used to sample the pupil."""
        return self.settings_view.sampling

    @sampling.setter
    def sampling(self, value: _TY_SAMPLING):
        self.settings_view.sampling = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        psf_type: _TY_PSF_TYPE | None = None,
        sampling: _TY_SAMPLING | None = None,
        rotation: _TY_ROTATION | None = None,
        image_delta: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        normalize: bool | None = None,
        **_,
    ) -> FftPsfOutput:
        """Execute the FFT-PSF analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the PSF is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: None, such that the current value of this setting is used.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, such that the current value of this setting is used.

        psf_type : {"intensity", "phase", "real", "imag"}
            Type of data computed.

            Default: None, such that the current value of this setting is used.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value of this setting is used.

        normalize : bool
            Whether peak intensity will be normalized to unity.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.FftPsfOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                field=field,
                wave=wave,
                psf_type=psf_type,
                sampling=sampling,
                rotation=rotation,
                image_delta=image_delta,
                use_pol=use_pol,
                normalize=normalize,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]
        stg_field: Field = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        meta = FftPsfExecMetadata(
            **base_meta.asdict(),
            field={stg_field.name: stg_field.getdata()},
            waves=(
                {wav.name: wav.getdata() for wav in self.opsys.system_data.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
            psf_type=settings_cache["psf_type"],
            used_pol=settings_cache["use_pol"],
            normalized=settings_cache["normalize"],
            surf_info=stg_surf.get_basic_info(),
        )
        return FftPsfOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        psf_type: _TY_PSF_TYPE | None = None,
        sampling: _TY_SAMPLING | None = None,
        rotation: _TY_ROTATION | None = None,
        image_delta: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        normalize: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the FFT-PSF analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the PSF is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        psf_type : {"intensity", "phase", "real", "imag"}
            Type of data computed.

            Default: None, meaning this setting will not be updated.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        normalize : bool
            Whether peak intensity will be normalized to unity.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        return cast(
            ConfigSettingsView,
            super().settings(
                lock,
                **filter_none_to_dict(
                    surf=surf,
                    field=field,
                    wave=wave,
                    psf_type=psf_type,
                    sampling=sampling,
                    rotation=rotation,
                    image_delta=image_delta,
                    use_pol=use_pol,
                    normalize=normalize,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        psf_type: _TY_PSF_TYPE | None = None,
        sampling: _TY_SAMPLING | None = None,
        rotation: _TY_ROTATION | None = None,
        image_delta: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        normalize: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the PSF is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        psf_type : {"intensity", "phase", "real", "imag"}
            Type of data computed.

            Default: None, meaning this setting will not be updated.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        normalize : bool
            Whether peak intensity will be normalized to unity.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(
                surf=surf,
                field=field,
                wave=wave,
                psf_type=psf_type,
                sampling=sampling,
                rotation=rotation,
                image_delta=image_delta,
                use_pol=use_pol,
                normalize=normalize,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### Huygens PSF #####


def _validate_sampling(value, *_):
    if value not in _TY_SAMPLING.__args__:
        raise ValueError(f"Expected sampling to be one of: {_TY_SAMPLING.__args__}")
    return f"S_{value}"


def _convert_sampling(value, *_):
    return value.removeprefix("S_")


class HuygensPsfAnalysis(BasePsfAnalysis[HuygensPsfOutput]):
    """A sequential mode Huygens PSF analysis."""

    _setting_metadata = {
        **BasePsfAnalysis._setting_metadata,
        "image_sampling": _SettingInfo("ImageSampleSize", validator=_validate_sampling, converter=_convert_sampling),
        "pupil_sampling": _SettingInfo("PupilSampleSize", validator=_validate_sampling, converter=_convert_sampling),
        "use_centroid": _SettingInfo("UseCentroid"),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Huygens PSF analysis."""
        super().__init__(AnalysisType.HuygensPsf, opsys, **kwargs)

    @property
    def image_sampling(self) -> _TY_SAMPLING:
        """Resolution of ray grid used to sample the pupil."""
        return self.settings_view.image_sampling

    @image_sampling.setter
    def image_sampling(self, value: _TY_SAMPLING):
        self.settings_view.image_sampling = value

    @property
    def pupil_sampling(self) -> _TY_SAMPLING:
        """Resolution of grid on which diffraction image intensity will be computed."""
        return self.settings_view.pupil_sampling

    @pupil_sampling.setter
    def pupil_sampling(self, value: _TY_SAMPLING):
        self.settings_view.pupil_sampling = value

    @property
    def use_centroid(self) -> bool:
        """Whether to center on the geometric image centroid, or the chief ray."""
        return self.settings_view.use_centroid

    @use_centroid.setter
    def use_centroid(self, value: bool):
        self.settings_view.use_centroid = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        psf_type: _TY_PSF_TYPE | None = None,
        image_sampling: _TY_SAMPLING | None = None,
        pupil_sampling: _TY_SAMPLING | None = None,
        rotation: _TY_ROTATION | None = None,
        image_delta: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        normalize: bool | None = None,
        use_centroid: bool | None = None,
        **_,
    ) -> HuygensPsfOutput:
        """Execute the Huygens PSF analysis with the specified settings.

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

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, such that the current value of this setting is used.

        psf_type : {"intensity", "phase", "real", "imag"}
            Type of data computed.

            Default: None, such that the current value of this setting is used.

        image_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the grid on which diffraction image intensity is computed.

            Default: None, such that the current value of this setting is used.

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value of this setting is used.

        normalize : bool
            Whether peak intensity will be normalized to unity.

            Default: None, such that the current value of this setting is used.

        use_centroid : bool
            Whether to center on the geometric image centroid, or the chief ray.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.HuygensPsfOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                psf_type=psf_type,
                image_sampling=image_sampling,
                pupil_sampling=pupil_sampling,
                rotation=rotation,
                image_delta=image_delta,
                use_pol=use_pol,
                normalize=normalize,
                use_centroid=use_centroid,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_field: Field = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        meta = HuygensPsfExecMetadata(
            **base_meta.asdict(),
            field={stg_field.name: stg_field.getdata()},
            waves=(
                {wav.name: wav.getdata() for wav in self.opsys.system_data.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
            psf_type=settings_cache["psf_type"],
            used_pol=settings_cache["use_pol"],
            normalized=settings_cache["normalize"],
        )
        return HuygensPsfOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        psf_type: _TY_PSF_TYPE | None = None,
        image_sampling: _TY_SAMPLING | None = None,
        pupil_sampling: _TY_SAMPLING | None = None,
        rotation: _TY_ROTATION | None = None,
        image_delta: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        normalize: bool | None = None,
        use_centroid: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Huygens PSF analysis settings.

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

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        psf_type : {"intensity", "phase", "real", "imag"}
            Type of data computed.

            Default: None, meaning this setting will not be updated.

        image_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the grid on which diffraction image intensity is computed.

            Default: None, meaning this setting will not be updated.

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        normalize : bool
            Whether peak intensity will be normalized to unity.

            Default: None, meaning this setting will not be updated.

        use_centroid : bool
            Whether to center on the geometric image centroid, or the chief ray.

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
                    psf_type=psf_type,
                    image_sampling=image_sampling,
                    pupil_sampling=pupil_sampling,
                    rotation=rotation,
                    image_delta=image_delta,
                    use_pol=use_pol,
                    normalize=normalize,
                    use_centroid=use_centroid,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        psf_type: _TY_PSF_TYPE | None = None,
        image_sampling: _TY_SAMPLING | None = None,
        pupil_sampling: _TY_SAMPLING | None = None,
        rotation: _TY_ROTATION | None = None,
        image_delta: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        normalize: bool | None = None,
        use_centroid: bool | None = None,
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

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        psf_type : {"intensity", "phase", "real", "imag"}
            Type of data computed.

            Default: None, meaning this setting will not be updated.

        image_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the grid on which diffraction image intensity is computed.

            Default: None, meaning this setting will not be updated.

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        normalize : bool
            Whether peak intensity will be normalized to unity.

            Default: None, meaning this setting will not be updated.

        use_centroid : bool
            Whether to center on the geometric image centroid, or the chief ray.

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
                psf_type=psf_type,
                image_sampling=image_sampling,
                pupil_sampling=pupil_sampling,
                rotation=rotation,
                image_delta=image_delta,
                use_pol=use_pol,
                normalize=normalize,
                use_centroid=use_centroid,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


_TY_AX_PSF_TYPE = Literal["x-intensity", "x-phase", "x-real", "x-imag", "y-intensity", "y-phase", "y-real", "y-imag"]


def _validate_ax_psf_type(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "x-linear" | "x-log" | "x-intensity":
                return "X_Linear"
            case "x-phase":
                return "X_Phase"
            case "x-real":
                return "X_RealPart"
            case "x-imag" | "x-imaginary":
                return "X_ImaginaryPart"
            case "y-linear" | "y-log" | "y-intensity":
                return "Y_Linear"
            case "y-phase":
                return "Y_Phase"
            case "y-real":
                return "Y_RealPart"
            case "y-imag" | "y-imaginary":
                return "Y_ImaginaryPart"

    raise ValueError(f"Expected data_type to be one of: {_TY_AX_PSF_TYPE.__args__}")


def _convert_ax_psf_type(value, *_):
    match value:
        case "X_Linear" | "X_Log" | "X_Intensity":
            return "x-intensity"
        case "X_Phase":
            return "x-phase"
        case "X_RealPart":
            return "x-real"
        case "X_ImaginaryPart":
            return "x-imag"
        case "Y_Linear" | "Y_Log" | "Y_Intensity":
            return "y-intensity"
        case "Y_Phase":
            return "y-phase"
        case "Y_RealPart":
            return "y-real"
        case "Y_ImaginaryPart":
            return "y-imag"


def _validate_spread(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "line":
                return "Line"
            case "edge":
                return "Edge"

    raise ValueError("Expected spread to be one of: 'line', 'edge'")


def _convert_spread(value, *_):
    match value:
        case "Line":
            return "line"
        case "Edge":
            return "edge"


class FftPsfLineEdgeSpreadAnalysis(Analysis[FftPsfLineEdgeSpreadOutput]):
    """A sequential mode FFT-PSF line edge spread analysis."""

    _setting_metadata = {
        "field": _FieldSettingInfo("Field", allow_all=False),
        "wave": _WAVE_SETTING_INFO,
        "spread": _SettingInfo("Spread", validator=_validate_spread, converter=_convert_spread),
        "psf_type": _SettingInfo("Type", validator=_validate_ax_psf_type, converter=_convert_ax_psf_type),
        "sampling": _SettingInfo("SampleSize", validator=_validate_sampling, converter=_convert_sampling),
        "use_pol": _SettingInfo("UsePolarization"),
        "use_coherence": _SettingInfo("UseCoherentPSF"),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None, **kwargs):
        """Initialize the FFT-PSF line edge spread analysis."""
        super().__init__(AnalysisType.FftPsfLineEdgeSpread, opsys, **kwargs)

    @property
    def field(self) -> Field:
        """Field used in the calculation."""
        return self.settings_view.field

    @field.setter
    def field(self, value: Field | str | int):
        self.settings_view.field = value

    @property
    def wave(self) -> Wavelength | Literal["all"]:
        """Wavelength used in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | str | int | Literal["all"]):
        self.settings_view.wave = value

    @property
    def spread(self) -> Literal["line", "edge"]:
        """Whether to compute the line spread or edge spread function."""
        return self.settings_view.spread

    @spread.setter
    def spread(self, value: Literal["line", "edge"]):
        self.settings_view.spread = value

    @property
    def psf_type(self) -> _TY_AX_PSF_TYPE:
        """Type of data."""
        return self.settings_view.psf_type

    @psf_type.setter
    def psf_type(self, value: _TY_AX_PSF_TYPE):
        self.settings_view.psf_type = value

    @property
    def sampling(self) -> _TY_SAMPLING:
        """Resolution of ray grid used to sample the pupil."""
        return self.settings_view.sampling

    @sampling.setter
    def sampling(self, value: _TY_SAMPLING):
        self.settings_view.sampling = value

    @property
    def use_pol(self) -> bool:
        """Whether polarization is considered in the calculation."""
        return self.settings_view.use_pol

    @use_pol.setter
    def use_pol(self, value: bool):
        self.settings_view.use_pol = value

    @property
    def use_coherence(self) -> bool:
        """Whether coherent PSF is used in the calculation."""
        return self.settings_view.use_coherence

    @use_coherence.setter
    def use_coherence(self, value: bool):
        self.settings_view.use_coherence = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        spread: Literal["line", "edge"] | None = None,
        psf_type: _TY_AX_PSF_TYPE | None = None,
        sampling: _TY_SAMPLING | None = None,
        use_pol: bool | None = None,
        use_coherence: bool | None = None,
        **_,
    ) -> FftPsfLineEdgeSpreadOutput:
        """Execute the FFT-PSF line edge spread analysis with the specified settings.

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

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, such that the current value of this setting is used.

        spread : {"line", "edge"}
            Whether to compute the line spread function or edge spread function.

            Default: None, such that the current value of this setting is used.

        psf_type : {"x-intensity", "x-phase", "x-real", "x-imag", "y-intensity", "y-phase", "y-real", "y-imag"}
            Type of data computed.

            Default: None, such that the current value of this setting is used.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value of this setting is used.

        use_coherence : bool
            Whether coherent PSF is used in the calculation.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.FftPsfLineEdgeSpreadOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                spread=spread,
                psf_type=psf_type,
                sampling=sampling,
                use_pol=use_pol,
                use_coherence=use_coherence,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_field: Field = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        meta = FftPsfLineEdgeSpreadExecMetadata(
            **base_meta.asdict(),
            field={stg_field.name: stg_field.getdata()},
            waves=(
                {wav.name: wav.getdata() for wav in self.opsys.system_data.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
            spread=settings_cache["spread"],
            psf_type=settings_cache["psf_type"],
            used_pol=settings_cache["use_pol"],
            use_coherence=settings_cache["use_coherence"],
        )
        return FftPsfLineEdgeSpreadOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        spread: Literal["line", "edge"] | None = None,
        psf_type: _TY_AX_PSF_TYPE | None = None,
        sampling: _TY_SAMPLING | None = None,
        use_pol: bool | None = None,
        use_coherence: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the FFT-PSF line edge spread analysis settings.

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

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        spread : {"line", "edge"}
            Whether to compute the line spread function or edge spread function.

            Default: None, meaning this setting will not be updated.

        psf_type : {"x-intensity", "x-phase", "x-real", "x-imag", "y-intensity", "y-phase", "y-real", "y-imag"}
            Type of data computed.

            Default: None, meaning this setting will not be updated.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        use_coherence : bool
            Whether coherent PSF is used in the calculation.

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
                    spread=spread,
                    psf_type=psf_type,
                    sampling=sampling,
                    use_pol=use_pol,
                    use_coherence=use_coherence,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        spread: Literal["line", "edge"] | None = None,
        psf_type: _TY_AX_PSF_TYPE | None = None,
        sampling: _TY_SAMPLING | None = None,
        use_pol: bool | None = None,
        use_coherence: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        spread : {"line", "edge"}
            Whether to compute the line spread function or edge spread function.

            Default: None, meaning this setting will not be updated.

        psf_type : {"x-intensity", "x-phase", "x-real", "x-imag", "y-intensity", "y-phase", "y-real", "y-imag"}
            Type of data computed.

            Default: None, meaning this setting will not be updated.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        use_coherence : bool
            Whether coherent PSF is used in the calculation.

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
                spread=spread,
                psf_type=psf_type,
                sampling=sampling,
                use_pol=use_pol,
                use_coherence=use_coherence,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)
