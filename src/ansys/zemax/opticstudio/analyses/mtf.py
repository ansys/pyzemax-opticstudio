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

"""MTF analysis classes."""

from contextlib import contextmanager
import logging
import math
from typing import Generator, Iterable, Literal, cast

from .._setting_info import (
    _FIELD_SETTING_INFO,
    _SURF_SETTING_INFO,
    _WAVE_SETTING_INFO,
    _SettingInfo,
)
from ..enums.analyses import AnalysisType
from ..enums.fields import FieldNormType, FieldType
from ..results.outputs.analyses.mtf import (
    FftMtfExecMetadata,
    FftMtfOutput,
    FftMtfVsFieldExecMetadata,
    FftMtfVsFieldOutput,
    FftThroughFocusMtfExecMetadata,
    FftThroughFocusMtfOutput,
    GeometricMtfExecMetadata,
    GeometricMtfOutput,
    GeometricMtfVsFieldExecMetadata,
    GeometricMtfVsFieldOutput,
    GeometricThroughFocusMtfExecMetadata,
    GeometricThroughFocusMtfOutput,
    HuygensMtfExecMetadata,
    HuygensMtfOutput,
    HuygensMtfVsFieldExecMetadata,
    HuygensMtfVsFieldOutput,
    HuygensThroughFocusMtfExecMetadata,
    HuygensThroughFocusMtfOutput,
)
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import filter_none_to_dict, is_iterable
from ..utilities.units import lens_quantity, to_quantity
from .analysis import Analysis, T_Out

logger = logging.getLogger(__name__)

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


def _validate_sampling(value, *_):
    if value not in _TY_SAMPLING.__args__:
        raise ValueError(f"Expected sampling to be one of: {_TY_SAMPLING.__args__}")
    return f"S_{value}"


def _convert_sampling(value, *_):
    return value.removeprefix("S_")


def _validate_maxfreq(value, opsys, *_):
    value = to_quantity(value, opsys.system_data.units.mtf_units).m
    if value < 0:
        raise ValueError("max_freq cannot be negative!")
    return value


def _convert_maxfreq(value, opsys, *_):
    return to_quantity(value, opsys.system_data.units.mtf_units)


def _validate_freq(value, opsys, *_):
    value = to_quantity(value, opsys.system_data.units.mtf_units).m
    if value < 0:
        raise ValueError("freq cannot be negative!")
    return value


def _convert_freq(value, opsys, *_):
    return to_quantity(value, opsys.system_data.units.mtf_units)


def _valdate_num_of_steps(value, *_):
    value = int(value)
    if value < 5 or value > 97 or value % 2 == 0:
        raise ValueError("num_of_steps should be in [5, 97] and be an odd number")
    return value


def _convert_num_of_steps(value, *_):
    return int(value)


def _valdate_delta_focus(value, opsys, *_):
    if opsys.system_data.is_afocal:
        value = to_quantity(value, "1/m").m
    else:
        value = lens_quantity(value, opsys=opsys).m

    if value < 0:
        raise ValueError("delta_focus cannot be negative!")
    return value


def _convert_delta_focus(value, opsys, *_):
    if opsys.system_data.is_afocal:
        value = to_quantity(value, "1/m")
    else:
        value = lens_quantity(value, opsys=opsys)
    return value


class BaseMtfAnalysis(Analysis[T_Out]):
    """Base class for MTF versus spatial frequency analysis types."""

    _setting_metadata = {
        "field": _FIELD_SETTING_INFO,
        "wave": _WAVE_SETTING_INFO,
        "use_pol": _SettingInfo("UsePolarization"),
        "max_freq": _SettingInfo("MaximumFrequency", validator=_validate_maxfreq, converter=_convert_maxfreq),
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
    def use_pol(self) -> bool:
        """Whether polarization is considered in the calculation."""
        return self.settings_view.use_pol

    @use_pol.setter
    def use_pol(self, value: bool):
        self.settings_view.use_pol = value

    @property
    def max_freq(self) -> RealQuantityTy:
        """The maximum frequency."""
        return self.settings_view.max_freq

    @max_freq.setter
    def max_freq(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.max_freq = value


class BaseThroughFocusMtfAnalysis(Analysis[T_Out]):
    """Base class for Through Focus MTF analysis types."""

    _setting_metadata = {
        "field": _FIELD_SETTING_INFO,
        "wave": _WAVE_SETTING_INFO,
        "use_pol": _SettingInfo("UsePolarization"),
        "delta_focus": _SettingInfo("DeltaFocus", validator=_valdate_delta_focus, converter=_convert_delta_focus),
        "freq": _SettingInfo("Frequency", validator=_validate_freq, converter=_convert_freq),
        "num_of_steps": _SettingInfo("NumberOfSteps", validator=_valdate_num_of_steps, converter=_convert_num_of_steps),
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
    def use_pol(self) -> bool:
        """Whether polarization is considered in the calculation."""
        return self.settings_view.use_pol

    @use_pol.setter
    def use_pol(self, value: bool):
        self.settings_view.use_pol = value

    @property
    def delta_focus(self) -> RealQuantityTy:
        """The delta focus."""
        return self.settings_view.delta_focus

    @delta_focus.setter
    def delta_focus(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.delta_focus = value

    @property
    def freq(self) -> RealQuantityTy:
        """The frequency."""
        return self.settings_view.freq

    @freq.setter
    def freq(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.freq = value

    @property
    def num_of_steps(self) -> int:
        """The number of stesp."""
        return self.settings_view.num_of_steps

    @num_of_steps.setter
    def num_of_steps(self, value: int):
        self.settings_view.num_of_steps = value

    def _prepare_freq_settings_before_run(self, settings_cache: dict):
        from ..opsys.seq import SeqSystem

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        if settings_cache["freq"] == 0.0:
            if opsys.system_data.is_afocal:
                match str(opsys.system_data.units.afocal_units).casefold():
                    case "microradian":
                        frequency = 0.0005
                    case "milliradian":
                        frequency = 0.5
                    case "radian":
                        frequency = 500
                    case "arcsecond":
                        frequency = 0.002
                    case "arcminute":
                        frequency = 0.2
                    case "degree" | _:
                        frequency = 10
                frequency = frequency / opsys.system_data.units.afocal_units
            else:
                frequency = 50.0 * opsys.system_data.units.mtf_units

            settings_cache["freq"] = frequency


_TY_SCAN_TYPE = Literal["+y", "+x", "-y", "-x"]
_TY_SCAN_TYPE_THEODOLITE = Literal["+Elevation", "+Azimuth", "-Elevation", "-Azimuth"]


def _validate_scan_type(value: str, opsys, *_):
    value = value.lower()
    match value:
        case "plus_y" | "+y" | "+elevation":
            return "Plus_Y"
        case "plus_x" | "+x" | "+azimuth":
            return "Plus_X"
        case "minus_y" | "-y" | "-elevation":
            return "Minus_Y"
        case "minus_x" | "-x" | "-azimuth":
            return "Minus_X"

    if opsys.field_type == FieldType.TheodoliteAngle:
        raise ValueError(f"Expected scan_type to be one of: {_TY_SCAN_TYPE_THEODOLITE.__args__}")
    else:
        raise ValueError(f"Expected scan_type to be one of: {_TY_SCAN_TYPE.__args__}")


def _convert_scan_type(value: str, opsys, *_):
    if opsys.field_type == FieldType.TheodoliteAngle:
        match value:
            case "Plus_Y":
                return "+Elevation"
            case "Plus_X":
                return "+Azimuth"
            case "Minus_Y":
                return "-Elevation"
            case "Minus_X":
                return "-Azimuth"
    else:
        match value:
            case "Plus_Y":
                return "+y"
            case "Plus_X":
                return "+x"
            case "Minus_Y":
                return "-y"
            case "Minus_X":
                return "-x"


def _validate_field_density(value, *_):
    value = int(value)
    if value < 5 or value > 100:
        raise ValueError("field_density should be in [5, 100]")
    return value


class BaseMtfVsFieldAnalysis(Analysis):
    """Base class for Through Focus MTF analysis types."""

    _setting_metadata = {
        "wave": _WAVE_SETTING_INFO,
        "use_pol": _SettingInfo("UsePolarization"),
        "sampling": _SettingInfo("SampleSize", validator=_validate_sampling, converter=_convert_sampling),
        "scan_type": _SettingInfo("ScanType", validator=_validate_scan_type, converter=_convert_scan_type),
        "freq_1": _SettingInfo("Freq_1", validator=_validate_freq, converter=_convert_freq),
        "freq_2": _SettingInfo("Freq_2", validator=_validate_freq, converter=_convert_freq),
        "freq_3": _SettingInfo("Freq_3", validator=_validate_freq, converter=_convert_freq),
        "freq_4": _SettingInfo("Freq_4", validator=_validate_freq, converter=_convert_freq),
        "freq_5": _SettingInfo("Freq_5", validator=_validate_freq, converter=_convert_freq),
        "freq_6": _SettingInfo("Freq_6", validator=_validate_freq, converter=_convert_freq),
        "remove_vignetting": _SettingInfo("RemoveVignetting"),
        "field_density": _SettingInfo("FieldDensity", validator=_validate_field_density),
    }

    _only_enabled_for = "seq"

    @property
    def wave(self) -> Wavelength | Literal["all"]:
        """Wavelength used in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | str | int | Literal["all"]):
        self.settings_view.wave = value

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
    def freq_1(self) -> RealQuantityTy:
        """The first frequency at which to evaluate the MTF."""
        return self.settings_view.freq_1

    @freq_1.setter
    def freq_1(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.freq_1 = value

    @property
    def freq_2(self) -> RealQuantityTy:
        """The second frequency at which to evaluate the MTF."""
        return self.settings_view.freq_2

    @freq_2.setter
    def freq_2(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.freq_2 = value

    @property
    def freq_3(self) -> RealQuantityTy:
        """The third frequency at which to evaluate the MTF."""
        return self.settings_view.freq_3

    @freq_3.setter
    def freq_3(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.freq_3 = value

    @property
    def freq_4(self) -> RealQuantityTy:
        """The fourth frequency at which to evaluate the MTF."""
        return self.settings_view.freq_4

    @freq_4.setter
    def freq_4(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.freq_4 = value

    @property
    def freq_5(self) -> RealQuantityTy:
        """The fifth frequency at which to evaluate the MTF."""
        return self.settings_view.freq_5

    @freq_5.setter
    def freq_5(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.freq_5 = value

    @property
    def freq_6(self) -> RealQuantityTy:
        """The sixth frequency at which to evaluate the MTF."""
        return self.settings_view.freq_6

    @freq_6.setter
    def freq_6(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.freq_6 = value

    @property
    def freqs(self) -> dict[str, RealQuantityTy]:
        """Dictionary of frequencies used in the calculation."""
        return dict(
            freq_1=self.freq_1,
            freq_2=self.freq_2,
            freq_3=self.freq_3,
            freq_4=self.freq_4,
            freq_5=self.freq_5,
            freq_6=self.freq_6,
        )

    @freqs.setter
    def freqs(self, value: dict[str, ConvertableToRealScalarQuantityTy] | Iterable[ConvertableToRealScalarQuantityTy]):
        if isinstance(value, dict):
            for key, val in value.items():
                if key not in {
                    "freq_1",
                    "freq_2",
                    "freq_3",
                    "freq_4",
                    "freq_5",
                    "freq_6",
                }:
                    raise ValueError(f"Invalid frequency key: {key}. The key must be one of 'freq_1' to 'freq_6'.")
                setattr(self, key, val)  # pyright: ignore[reportArgumentType]
        else:
            if not is_iterable(value):
                raise ValueError("frequencies must be a dict of frequency names to values, or an iterable of values")

            for i, val in enumerate(value):
                if i == 6:
                    logger.warning("More than 6 frequencies provided, only the first 6 will be used.")
                    break
                setattr(self, f"freq_{i + 1}", val)

    @property
    def remove_vignetting(self) -> bool:
        """Whether vignetting is removed in the calculation."""
        return self.settings_view.remove_vignetting

    @remove_vignetting.setter
    def remove_vignetting(self, value: bool):
        self.settings_view.remove_vignetting = value

    @property
    def field_density(self) -> int:
        """The field density."""
        return self.settings_view.field_density

    @field_density.setter
    def field_density(self, value: int):
        self.settings_view.field_density = value

    @property
    def scan_type(self) -> str:
        """The scan type."""
        return self.settings_view.scan_type

    @scan_type.setter
    def scan_type(self, value: str):
        self.settings_view.scan_type = value


##### FFT-MTF #####

_TY_MTF_TYPE = Literal["modulation", "real", "imag", "phase", "square"]


def _validate_mtf_type(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "mod" | "modulation":
                return "Modulation"
            case "real":
                return "Real"
            case "imag" | "imaginary":
                return "Imaginary"
            case "phase":
                return "Phase"
            case "square" | "squarewave":
                return "SquareWave"

    if value is None:
        return "Modulation"

    raise ValueError(f"Expected data_type to be one of: {_TY_MTF_TYPE.__args__}")


def _convert_mtf_type(value, *_):
    # Add those numbers for handling TFM cases.
    match value:
        case "Modulation" | "5":
            return "modulation"
        case "Real" | "6":
            return "real"
        case "Imaginary" | "7":
            return "imag"
        case "Phase" | "8":
            return "phase"
        case "SquareWave" | "9":
            return "square"


class BaseFftAnalysis(Analysis[T_Out]):
    """Base interface of the FFT settings."""

    _setting_metadata = {
        "mtf_type": _SettingInfo("Type", validator=_validate_mtf_type, converter=_convert_mtf_type),
        "sampling": _SettingInfo("SampleSize", validator=_validate_sampling, converter=_convert_sampling),
    }

    @property
    def mtf_type(self) -> Literal["modulation", "real", "imag", "phase", "square"]:
        """Type of response, any of: "modulation", "real", "imag", "phase", "square"."""
        return self.settings_view.mtf_type

    @mtf_type.setter
    def mtf_type(self, value: Literal["modulation", "real", "imag", "phase", "square"]):
        self.settings_view.mtf_type = value

    @property
    def sampling(self) -> _TY_SAMPLING:
        """Resolution of ray grid used to sample the pupil."""
        return self.settings_view.sampling

    @sampling.setter
    def sampling(self, value: _TY_SAMPLING):
        self.settings_view.sampling = value


class FftMtfAnalysis(BaseFftAnalysis[FftMtfOutput], BaseMtfAnalysis[FftMtfOutput]):
    """A sequential mode FFT-MTF analysis."""

    _setting_metadata = {
        **BaseFftAnalysis._setting_metadata,
        **BaseMtfAnalysis._setting_metadata,
        "surf": _SURF_SETTING_INFO,
        "show_diff_lim": _SettingInfo("ShowDiffractionLimit"),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the FFT-MTF analysis."""
        super().__init__(AnalysisType.FftMtf, opsys, **kwargs)

    @property
    def surf(self) -> Surface:
        """Surface at which MTF is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | str | int):
        self.settings_view.surf = value

    @property
    def show_diff_lim(self) -> bool:
        """Whether diffraction limited data will be computed."""
        return self.settings_view.show_diff_lim

    @show_diff_lim.setter
    def show_diff_lim(self, value: bool):
        self.settings_view.show_diff_lim = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        field: Field | str | int | Literal["all"] | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        mtf_type: Literal["modulation", "real", "imag", "phase", "square"] | None = None,
        sampling: _TY_SAMPLING | None = None,
        show_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> FftMtfOutput:
        """Execute the FFT-MTF analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the MTF is to be evaluated.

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

        mtf_type : {"modulation", "real", "imag", "phase", "square"}
            Type of response.

            Default: None, such that the current value of this setting is used.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value of this setting is used.

        max_freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.FftMtfOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.seq import SeqSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                field=field,
                wave=wave,
                mtf_type=mtf_type,
                sampling=sampling,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
                max_freq=max_freq,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]
        stg_field: Field | Literal["all"] = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        meta = FftMtfExecMetadata(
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
            used_pol=settings_cache["use_pol"],
            mtf_units=opsys.system_data.units.mtf_units,
            surf_info=stg_surf.get_basic_info(),
            mtf_type=settings_cache["mtf_type"],
            includes_diff_lim=settings_cache["show_diff_lim"],
        )
        return FftMtfOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        mtf_type: Literal["modulation", "real", "imag", "phase", "square"] | None = None,
        sampling: _TY_SAMPLING | None = None,
        show_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the FFT-MTF analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the MTF is to be evaluated.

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

        mtf_type : {"modulation", "real", "imag", "phase", "square"}
            Type of response.

            Default: None, meaning this setting will not be updated.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        max_freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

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
                    mtf_type=mtf_type,
                    sampling=sampling,
                    show_diff_lim=show_diff_lim,
                    use_pol=use_pol,
                    max_freq=max_freq,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        mtf_type: Literal["modulation", "real", "imag", "phase", "square"] | None = None,
        sampling: _TY_SAMPLING | None = None,
        show_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the MTF is to be evaluated.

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

        mtf_type : {"modulation", "real", "imag", "phase", "square"}
            Type of response.

            Default: None, meaning this setting will not be updated.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        max_freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this will be determined automatically.  If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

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
                mtf_type=mtf_type,
                sampling=sampling,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
                max_freq=max_freq,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


class FftThroughFocusMtfAnalysis(
    BaseFftAnalysis[FftThroughFocusMtfOutput], BaseThroughFocusMtfAnalysis[FftThroughFocusMtfOutput]
):
    """A sequential mode FFT Through Focus MTF analysis."""

    _setting_metadata = {
        **BaseThroughFocusMtfAnalysis._setting_metadata,
        **BaseFftAnalysis._setting_metadata,
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the FFT Through Focus MTF analysis."""
        super().__init__(AnalysisType.FftThroughFocusMtf, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        mtf_type: Literal["modulation", "real", "imag", "phase", "square"] | None = None,
        sampling: _TY_SAMPLING | None = None,
        use_pol: bool | None = None,
        delta_focus: ConvertableToRealScalarQuantityTy | None = None,
        freq: ConvertableToRealScalarQuantityTy | None = None,
        num_of_steps: int | str | None = None,
        **_,
    ) -> FftThroughFocusMtfOutput:
        """Execute the FFT-MTF Through Focus analysis with the specified settings.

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

        mtf_type : {"modulation", "real", "imag", "phase", "square"}
            Type of response.

            Default: None, such that the current value of this setting is used.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value of this setting is used.

        delta_focus: :class:`pint.Quantity` | float | int | str
            For focal systems, delta focus is the ± Z-axis range of the plot in lens units. For afocal
            systems, delta focus is the ± optical power range of the plot in diopters.

            Default: None, such that the current value of this setting is used.

        freq : :class:`pint.Quantity` | float | int | str
            The frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, such that the current value of this setting is used.

        num_of_steps : int | str
            The number of focal planes at which the data is computed. A smooth curve is drawn through the
            computed points. More steps yield higher accuracy and longer computation times. In the text
            output, the 101 points at each selected field point are sampled from the smooth spline curve
            based on the "# Steps" calculated data points.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.FftThroughFocusMtfOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.seq import SeqSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                mtf_type=mtf_type,
                delta_focus=delta_focus,
                sampling=sampling,
                use_pol=use_pol,
                freq=freq,
                num_of_steps=num_of_steps,
            ),
        )

        settings_cache = self.get_last_settings()

        self._prepare_freq_settings_before_run(settings_cache)

        stg_field: Field | Literal["all"] = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        meta = FftThroughFocusMtfExecMetadata(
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
            used_pol=settings_cache["use_pol"],
            delta_focus=settings_cache["delta_focus"],
            mtf_type=settings_cache["mtf_type"],
            freq=settings_cache["freq"],
            num_of_steps=settings_cache["num_of_steps"],
        )
        return FftThroughFocusMtfOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        mtf_type: Literal["modulation", "real", "imag", "phase", "square"] | None = None,
        sampling: _TY_SAMPLING | None = None,
        use_pol: bool | None = None,
        delta_focus: ConvertableToRealScalarQuantityTy | None = None,
        freq: ConvertableToRealScalarQuantityTy | None = None,
        num_of_steps: int | str | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the FFT-MTF analysis settings.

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

        mtf_type : {"modulation", "real", "imag", "phase", "square"}
            Type of response.

            Default: None, meaning this setting will not be updated.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        delta_focus: :class:`pint.Quantity` | float | int | str

            For focal systems, delta focus is the ± Z-axis range of the plot in lens units. For afocal
            systems, delta focus is the ± optical power range of the plot in diopters.

            Default: None, meaning this setting will not be updated.

        freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, meaning this setting will not be updated.

        num_of_steps : int | str
            The number of focal planes at which the data is computed. A smooth curve is drawn through the
            computed points. More steps yield higher accuracy and longer computation times. In the text
            output, the 101 points at each selected field point are sampled from the smooth spline curve
            based on the "# Steps" calculated data points.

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
                    field=field,
                    wave=wave,
                    mtf_type=mtf_type,
                    sampling=sampling,
                    use_pol=use_pol,
                    delta_focus=delta_focus,
                    freq=freq,
                    num_of_steps=num_of_steps,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        mtf_type: Literal["modulation", "real", "imag", "phase", "square"] | None = None,
        sampling: _TY_SAMPLING | None = None,
        use_pol: bool | None = None,
        delta_focus: ConvertableToRealScalarQuantityTy | None = None,
        freq: ConvertableToRealScalarQuantityTy | None = None,
        num_of_steps: int | str | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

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

        mtf_type : {"modulation", "real", "imag", "phase", "square"}
            Type of response.

            Default: None, meaning this setting will not be updated.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        delta_focus: :class:`pint.Quantity` | float | int | str

            For focal systems, delta focus is the ± Z-axis range of the plot in lens units. For afocal
            systems, delta focus is the ± optical power range of the plot in diopters.

            Default: None, meaning this setting will not be updated.

        freq : :class:`pint.Quantity` | float | int | str
            The frequency. If not given then this will be determined automatically.  If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, meaning this setting will not be updated.

        num_of_steps : int | str
            The number of focal planes at which the data is computed. A smooth curve is drawn through the
            computed points. More steps yield higher accuracy and longer computation times. In the text
            output, the 101 points at each selected field point are sampled from the smooth spline curve
            based on the "# Steps" calculated data points.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                mtf_type=mtf_type,
                sampling=sampling,
                use_pol=use_pol,
                delta_focus=delta_focus,
                freq=freq,
                num_of_steps=num_of_steps,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


class FftMtfVsFieldAnalysis(BaseMtfVsFieldAnalysis):
    """A sequential mode FFT-MTF vs Field analysis."""

    _setting_metadata = {
        **BaseMtfVsFieldAnalysis._setting_metadata,
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the FFT-MTF vs Field analysis."""
        super().__init__(AnalysisType.FftMtfvsField, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        wave: Wavelength | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        scan_type: _TY_SCAN_TYPE | _TY_SCAN_TYPE_THEODOLITE | None = None,
        use_pol: bool | None = None,
        remove_vignetting: bool | None = None,
        field_density: int | None = None,
        freq_1: ConvertableToRealScalarQuantityTy | None = None,
        freq_2: ConvertableToRealScalarQuantityTy | None = None,
        freq_3: ConvertableToRealScalarQuantityTy | None = None,
        freq_4: ConvertableToRealScalarQuantityTy | None = None,
        freq_5: ConvertableToRealScalarQuantityTy | None = None,
        freq_6: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> FftMtfVsFieldOutput:
        """Execute the FFT-MTF vs Field analysis with the specified settings.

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

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            The scan type to use. Can be "+y", "+x", "-y", "-x" for standard systems, or
            "+Elevation", "+Azimuth", "-Elevation", "-Azimuth" for theodolite systems.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value of this setting is used.

        remove_vignetting : bool
            Whether vignetting is removed in the calculation.

            Default: None, such that the current value of this setting is used.

        field_density : int
            The field density, controlling the number of field points sampled.

            Default: None, such that the current value of this setting is used.

        freq_1 : :class:`pint.Quantity` | float | int | str
            The first frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        freq_2 : :class:`pint.Quantity` | float | int | str
            The second frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        freq_3 : :class:`pint.Quantity` | float | int | str
            The third frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        freq_4 : :class:`pint.Quantity` | float | int | str
            The fourth frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        freq_5 : :class:`pint.Quantity` | float | int | str
            The fifth frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        freq_6 : :class:`pint.Quantity` | float | int | str
            The sixth frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.FftMtfVsFieldOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.seq import SeqSystem

        if all([freq == 0 for freq in [freq_1, freq_2, freq_3, freq_4, freq_5, freq_6]]):
            raise ValueError("At least one of freq_1 to freq_6 must be non-zero.")

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                wave=wave,
                sampling=sampling,
                scan_type=scan_type,
                use_pol=use_pol,
                freq_1=freq_1,
                freq_2=freq_2,
                freq_3=freq_3,
                freq_4=freq_4,
                freq_5=freq_5,
                freq_6=freq_6,
                remove_vignetting=remove_vignetting,
                field_density=field_density,
            ),
        )

        settings_cache = self.get_last_settings()

        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]

        max_field_x = max([abs(fld.x.value) for fld in opsys.system_data.fields])
        max_field_y = max([abs(fld.y.value) for fld in opsys.system_data.fields])
        max_field_r = to_quantity(
            max(math.hypot(fld.x.value.m, fld.y.value.m) for fld in opsys.system_data.fields),
            opsys.system_data.fields.units,
        )

        if opsys.system_data.fields.norm == FieldNormType.Radial:
            field_normalization_type = "radial"
        else:
            field_normalization_type = "rectangular"

        meta = FftMtfVsFieldExecMetadata(
            **base_meta.asdict(),
            waves=(
                {wav.name: wav.getdata() for wav in opsys.system_data.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
            used_pol=settings_cache["use_pol"],
            scan_type=settings_cache["scan_type"],
            freqs=dict(
                freq_1=settings_cache["freq_1"],
                freq_2=settings_cache["freq_2"],
                freq_3=settings_cache["freq_3"],
                freq_4=settings_cache["freq_4"],
                freq_5=settings_cache["freq_5"],
                freq_6=settings_cache["freq_6"],
            ),
            remove_vignetting=settings_cache["remove_vignetting"],
            field_density=settings_cache["field_density"],
            lens_units=opsys.system_data.units.lens_units,
            field_units=opsys.system_data.fields.units,
            max_field_r=max_field_r,
            max_field_x=max_field_x,  # pyright: ignore[reportArgumentType]
            max_field_y=max_field_y,  # pyright: ignore[reportArgumentType]
            field_normalization_type=field_normalization_type,
        )
        return FftMtfVsFieldOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        scan_type: _TY_SCAN_TYPE | _TY_SCAN_TYPE_THEODOLITE | None = None,
        use_pol: bool | None = None,
        remove_vignetting: bool | None = None,
        field_density: int | None = None,
        freq_1: ConvertableToRealScalarQuantityTy | None = None,
        freq_2: ConvertableToRealScalarQuantityTy | None = None,
        freq_3: ConvertableToRealScalarQuantityTy | None = None,
        freq_4: ConvertableToRealScalarQuantityTy | None = None,
        freq_5: ConvertableToRealScalarQuantityTy | None = None,
        freq_6: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the FFT-MTF analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            The scan type to use. Can be "+y", "+x", "-y", "-x" for standard systems, or
            "+Elevation", "+Azimuth", "-Elevation", "-Azimuth" for theodolite systems.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations.

            Default: None, meaning this setting will not be updated.

        remove_vignetting : bool
            Whether vignetting is removed in the calculation.

            Default: None, meaning this setting will not be updated.

        field_density : int
            The field density.

            Default: None, meaning this setting will not be updated.

        freq_1 : :class:`pint.Quantity` | float | int | str
            The first frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_2 : :class:`pint.Quantity` | float | int | str
            The second frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_3 : :class:`pint.Quantity` | float | int | str
            The third frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_4 : :class:`pint.Quantity` | float | int | str
            The fourth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_5 : :class:`pint.Quantity` | float | int | str
            The fifth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_6 : :class:`pint.Quantity` | float | int | str
            The sixth frequency to analyze.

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
                    wave=wave,
                    sampling=sampling,
                    scan_type=scan_type,
                    use_pol=use_pol,
                    remove_vignetting=remove_vignetting,
                    field_density=field_density,
                    freq_1=freq_1,
                    freq_2=freq_2,
                    freq_3=freq_3,
                    freq_4=freq_4,
                    freq_5=freq_5,
                    freq_6=freq_6,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        scan_type: _TY_SCAN_TYPE | _TY_SCAN_TYPE_THEODOLITE | None = None,
        use_pol: bool | None = None,
        remove_vignetting: bool | None = None,
        field_density: int | None = None,
        freq_1: ConvertableToRealScalarQuantityTy | None = None,
        freq_2: ConvertableToRealScalarQuantityTy | None = None,
        freq_3: ConvertableToRealScalarQuantityTy | None = None,
        freq_4: ConvertableToRealScalarQuantityTy | None = None,
        freq_5: ConvertableToRealScalarQuantityTy | None = None,
        freq_6: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            The scan type to use. Can be "+y", "+x", "-y", "-x" for standard systems, or
            "+Elevation", "+Azimuth", "-Elevation", "-Azimuth" for theodolite systems.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations.

            Default: None, meaning this setting will not be updated.

        remove_vignetting : bool
            Whether vignetting is removed in the calculation.

            Default: None, meaning this setting will not be updated.

        field_density : int
            The field density.

            Default: None, meaning this setting will not be updated.

        freq_1 : :class:`pint.Quantity` | float | int | str
            The first frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_2 : :class:`pint.Quantity` | float | int | str
            The second frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_3 : :class:`pint.Quantity` | float | int | str
            The third frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_4 : :class:`pint.Quantity` | float | int | str
            The fourth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_5 : :class:`pint.Quantity` | float | int | str
            The fifth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_6 : :class:`pint.Quantity` | float | int | str
            The sixth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(
                wave=wave,
                sampling=sampling,
                scan_type=scan_type,
                use_pol=use_pol,
                remove_vignetting=remove_vignetting,
                field_density=field_density,
                freq_1=freq_1,
                freq_2=freq_2,
                freq_3=freq_3,
                freq_4=freq_4,
                freq_5=freq_5,
                freq_6=freq_6,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### Huygens MTF #####


def _validate_image_delta(value, *_):
    return to_quantity(value, "um").m


def _convert_image_delta(value, *_):
    return to_quantity(value, "um")


class BaseHuygensAnalysis(Analysis[T_Out]):
    """A base class of the Huygens settings."""

    _setting_metadata = {
        "pupil_sampling": _SettingInfo("PupilSampleSize", validator=_validate_sampling, converter=_convert_sampling),
        "image_delta": _SettingInfo("ImageDelta", validator=_validate_image_delta, converter=_convert_image_delta),
    }

    @property
    def pupil_sampling(self) -> _TY_SAMPLING:
        """Resolution of grid on which diffraction image intensity will be computed."""
        return self.settings_view.pupil_sampling

    @pupil_sampling.setter
    def pupil_sampling(self, value: _TY_SAMPLING):
        self.settings_view.pupil_sampling = value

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


class HuygensMtfAnalysis(BaseHuygensAnalysis[HuygensMtfOutput], BaseMtfAnalysis[HuygensMtfOutput]):
    """A sequential mode Huygens MTF analysis base class."""

    _setting_metadata = {
        **BaseHuygensAnalysis._setting_metadata,
        **BaseMtfAnalysis._setting_metadata,
        "image_sampling": _SettingInfo("ImageSampleSize", validator=_validate_sampling, converter=_convert_sampling),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Huygens MTF analysis."""
        super().__init__(AnalysisType.HuygensMtf, opsys, **kwargs)

    @property
    def image_sampling(self) -> _TY_SAMPLING:
        """Resolution of ray grid used to sample the pupil."""
        return self.settings_view.image_sampling

    @image_sampling.setter
    def image_sampling(self, value: _TY_SAMPLING):
        self.settings_view.image_sampling = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        image_sampling: _TY_SAMPLING | None = None,
        pupil_sampling: _TY_SAMPLING | None = None,
        image_delta: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> HuygensMtfOutput:
        """Execute the Huygens MTF analysis with the specified settings.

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

        max_freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.HuygensMtfOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.seq import SeqSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                image_sampling=image_sampling,
                pupil_sampling=pupil_sampling,
                image_delta=image_delta,
                use_pol=use_pol,
                max_freq=max_freq,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_field: Field | Literal["all"] = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        meta = HuygensMtfExecMetadata(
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
            used_pol=settings_cache["use_pol"],
            mtf_units=opsys.system_data.units.mtf_units,
        )
        return HuygensMtfOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        image_sampling: _TY_SAMPLING | None = None,
        pupil_sampling: _TY_SAMPLING | None = None,
        image_delta: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Huygens MTF analysis settings.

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

        max_freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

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
                    image_sampling=image_sampling,
                    pupil_sampling=pupil_sampling,
                    image_delta=image_delta,
                    use_pol=use_pol,
                    max_freq=max_freq,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        image_sampling: _TY_SAMPLING | None = None,
        pupil_sampling: _TY_SAMPLING | None = None,
        image_delta: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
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

        max_freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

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
                image_sampling=image_sampling,
                pupil_sampling=pupil_sampling,
                image_delta=image_delta,
                use_pol=use_pol,
                max_freq=max_freq,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


class HuygensThroughFocusAnalysis(
    BaseHuygensAnalysis[HuygensThroughFocusMtfOutput], BaseThroughFocusMtfAnalysis[HuygensThroughFocusMtfOutput]
):
    """A sequential mode Huygens MTF analysis."""

    _setting_metadata = {
        **BaseHuygensAnalysis._setting_metadata,
        **BaseThroughFocusMtfAnalysis._setting_metadata,
        "image_sampling": _SettingInfo("ImageSampleSize", validator=_validate_sampling, converter=_convert_sampling),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Huygens Through Focus MTF analysis."""
        super().__init__(AnalysisType.HuygensThroughFocusMtf, opsys, **kwargs)

    @property
    def image_sampling(self) -> _TY_SAMPLING:
        """Resolution of ray grid used to sample the pupil."""
        return self.settings_view.image_sampling

    @image_sampling.setter
    def image_sampling(self, value: _TY_SAMPLING):
        self.settings_view.image_sampling = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        image_sampling: _TY_SAMPLING | None = None,
        pupil_sampling: _TY_SAMPLING | None = None,
        image_delta: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        delta_focus: ConvertableToRealScalarQuantityTy | None = None,
        freq: ConvertableToRealScalarQuantityTy | None = None,
        num_of_steps: int | str | None = None,
        **_,
    ) -> HuygensThroughFocusMtfOutput:
        """Execute the Huygens MTF analysis with the specified settings.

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

        delta_focus: :class:`pint.Quantity` | float | int | str
            For focal systems, delta focus is the ± Z-axis range of the plot in lens units. For afocal
            systems, delta focus is the ± optical power range of the plot in diopters.

            Default: None, such that the current value of this setting is used.

        freq : :class:`pint.Quantity` | float | int | str
            The frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, such that the current value of this setting is used.

        num_of_steps : int | str
            The number of focal planes at which the data is computed. A smooth curve is drawn through the
            computed points. More steps yield higher accuracy and longer computation times. In the text
            output, the 101 points at each selected field point are sampled from the smooth spline curve
            based on the "# Steps" calculated data points.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.HuygensThroughFocusMtfOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.seq import SeqSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                image_sampling=image_sampling,
                pupil_sampling=pupil_sampling,
                image_delta=image_delta,
                use_pol=use_pol,
                delta_focus=delta_focus,
                freq=freq,
                num_of_steps=num_of_steps,
            ),
        )
        settings_cache = self.get_last_settings()

        self._prepare_freq_settings_before_run(settings_cache)

        stg_field: Field | Literal["all"] = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        meta = HuygensThroughFocusMtfExecMetadata(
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
            used_pol=settings_cache["use_pol"],
            delta_focus=settings_cache["delta_focus"],
            freq=settings_cache["freq"],
            num_of_steps=settings_cache["num_of_steps"],
        )
        return HuygensThroughFocusMtfOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        image_sampling: _TY_SAMPLING | None = None,
        pupil_sampling: _TY_SAMPLING | None = None,
        image_delta: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        delta_focus: ConvertableToRealScalarQuantityTy | None = None,
        freq: ConvertableToRealScalarQuantityTy | None = None,
        num_of_steps: int | str | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Huygens MTF analysis settings.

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

        image_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the grid on which diffraction image intensity is computed.

            Default: None, meaning this setting will be not updated.

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will be not updated.

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: None, meaning this setting will be not updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will be not updated.

        delta_focus: :class:`pint.Quantity` | float | int | str
            For focal systems, delta focus is the ± Z-axis range of the plot in lens units. For afocal
            systems, delta focus is the ± optical power range of the plot in diopters.

            Default: None, meaning this setting will be not updated.

        freq : :class:`pint.Quantity` | float | int | str
            The frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, meaning this setting will be not updated.

        num_of_steps : int | str
            The number of focal planes at which the data is computed. A smooth curve is drawn through the
            computed points. More steps yield higher accuracy and longer computation times. In the text
            output, the 101 points at each selected field point are sampled from the smooth spline curve
            based on the "# Steps" calculated data points.

            Default: None, meaning this setting will be not updated.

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
                    image_sampling=image_sampling,
                    pupil_sampling=pupil_sampling,
                    image_delta=image_delta,
                    use_pol=use_pol,
                    delta_focus=delta_focus,
                    freq=freq,
                    num_of_steps=num_of_steps,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        image_sampling: _TY_SAMPLING | None = None,
        pupil_sampling: _TY_SAMPLING | None = None,
        image_delta: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        delta_focus: ConvertableToRealScalarQuantityTy | None = None,
        freq: ConvertableToRealScalarQuantityTy | None = None,
        num_of_steps: int | str | None = None,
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

        image_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the grid on which diffraction image intensity is computed.

            Default: None, meaning this setting will be not updated.

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will be not updated.

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: None, meaning this setting will be not updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will be not updated.

        delta_focus: :class:`pint.Quantity` | float | int | str
            For focal systems, delta focus is the ± Z-axis range of the plot in lens units. For afocal
            systems, delta focus is the ± optical power range of the plot in diopters.

            Default: None, meaning this setting will be not updated.

        freq : :class:`pint.Quantity` | float | int | str
            The frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, meaning this setting will be not updated.

        num_of_steps : int | str
            The number of focal planes at which the data is computed. A smooth curve is drawn through the
            computed points. More steps yield higher accuracy and longer computation times. In the text
            output, the 101 points at each selected field point are sampled from the smooth spline curve
            based on the "# Steps" calculated data points.

            Default: None, meaning this setting will be not updated.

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
                image_sampling=image_sampling,
                pupil_sampling=pupil_sampling,
                image_delta=image_delta,
                use_pol=use_pol,
                delta_focus=delta_focus,
                freq=freq,
                num_of_steps=num_of_steps,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


class HuygensMtfVsFieldAnalysis(BaseMtfVsFieldAnalysis):
    """A sequential mode Huygens MTF vs Field analysis."""

    _setting_metadata = {
        **BaseMtfVsFieldAnalysis._setting_metadata,
        "image_delta": _SettingInfo("ImageDelta", validator=_validate_image_delta, converter=_convert_image_delta),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Huygens MTF vs Field analysis."""
        super().__init__(AnalysisType.HuygensMtfvsField, opsys, **kwargs)

    @property
    def image_delta(self) -> ConvertableToRealScalarQuantityTy:
        """Distance between points in image space."""
        return self.settings_view.image_delta

    @image_delta.setter
    def image_delta(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.image_delta = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        wave: Wavelength | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        image_delta: ConvertableToRealScalarQuantityTy | None = None,
        scan_type: _TY_SCAN_TYPE | _TY_SCAN_TYPE_THEODOLITE | None = None,
        use_pol: bool | None = None,
        remove_vignetting: bool | None = None,
        field_density: int | None = None,
        freq_1: ConvertableToRealScalarQuantityTy | None = None,
        freq_2: ConvertableToRealScalarQuantityTy | None = None,
        freq_3: ConvertableToRealScalarQuantityTy | None = None,
        freq_4: ConvertableToRealScalarQuantityTy | None = None,
        freq_5: ConvertableToRealScalarQuantityTy | None = None,
        freq_6: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> HuygensMtfVsFieldOutput:
        """Execute the Huygens MTF vs Field analysis with the specified settings.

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

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: None, such that the current value of this setting is used.

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            The scan type to use. Can be "+y", "+x", "-y", "-x" for standard systems, or
            "+Elevation", "+Azimuth", "-Elevation", "-Azimuth" for theodolite systems.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value of this setting is used.

        remove_vignetting : bool
            Whether vignetting is removed in the calculation.

            Default: None, such that the current value of this setting is used.

        field_density : int
            The field density, controlling the number of field points sampled.

            Default: None, such that the current value of this setting is used.

        freq_1 : :class:`pint.Quantity` | float | int | str
            The first frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        freq_2 : :class:`pint.Quantity` | float | int | str
            The second frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        freq_3 : :class:`pint.Quantity` | float | int | str
            The third frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        freq_4 : :class:`pint.Quantity` | float | int | str
            The fourth frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        freq_5 : :class:`pint.Quantity` | float | int | str
            The fifth frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        freq_6 : :class:`pint.Quantity` | float | int | str
            The sixth frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.HuygensMtfVsFieldOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.seq import SeqSystem

        if all([freq == 0 for freq in [freq_1, freq_2, freq_3, freq_4, freq_5, freq_6]]):
            raise ValueError("At least one of freq_1 to freq_6 must be non-zero.")

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                wave=wave,
                sampling=sampling,
                image_delta=image_delta,
                scan_type=scan_type,
                use_pol=use_pol,
                freq_1=freq_1,
                freq_2=freq_2,
                freq_3=freq_3,
                freq_4=freq_4,
                freq_5=freq_5,
                freq_6=freq_6,
                remove_vignetting=remove_vignetting,
                field_density=field_density,
            ),
        )

        settings_cache = self.get_last_settings()

        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        max_field_x = max([abs(fld.x.value) for fld in opsys.system_data.fields])
        max_field_y = max([abs(fld.y.value) for fld in opsys.system_data.fields])
        max_field_r = to_quantity(
            max(math.hypot(fld.x.value.m, fld.y.value.m) for fld in opsys.system_data.fields),
            opsys.system_data.fields.units,
        )

        if opsys.system_data.fields.norm == FieldNormType.Radial:
            field_normalization_type = "radial"
        else:
            field_normalization_type = "rectangular"

        meta = HuygensMtfVsFieldExecMetadata(
            **base_meta.asdict(),
            waves=(
                {wav.name: wav.getdata() for wav in opsys.system_data.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
            used_pol=settings_cache["use_pol"],
            scan_type=settings_cache["scan_type"],
            freqs=dict(
                freq_1=settings_cache["freq_1"],
                freq_2=settings_cache["freq_2"],
                freq_3=settings_cache["freq_3"],
                freq_4=settings_cache["freq_4"],
                freq_5=settings_cache["freq_5"],
                freq_6=settings_cache["freq_6"],
            ),
            remove_vignetting=settings_cache["remove_vignetting"],
            field_density=settings_cache["field_density"],
            lens_units=opsys.system_data.units.lens_units,
            field_units=opsys.system_data.fields.units,
            max_field_r=max_field_r,
            max_field_x=max_field_x,  # pyright: ignore[reportArgumentType]
            max_field_y=max_field_y,  # pyright: ignore[reportArgumentType]
            field_normalization_type=field_normalization_type,
        )
        return HuygensMtfVsFieldOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        image_delta: ConvertableToRealScalarQuantityTy | None = None,
        scan_type: _TY_SCAN_TYPE | _TY_SCAN_TYPE_THEODOLITE | None = None,
        use_pol: bool | None = None,
        remove_vignetting: bool | None = None,
        field_density: int | None = None,
        freq_1: ConvertableToRealScalarQuantityTy | None = None,
        freq_2: ConvertableToRealScalarQuantityTy | None = None,
        freq_3: ConvertableToRealScalarQuantityTy | None = None,
        freq_4: ConvertableToRealScalarQuantityTy | None = None,
        freq_5: ConvertableToRealScalarQuantityTy | None = None,
        freq_6: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Apply settings to the Huygens MTF vs Field analysis.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            Default: None, meaning this setting will not be updated.

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            The scan type to use. Can be "+y", "+x", "-y", "-x" for standard systems, or
            "+Elevation", "+Azimuth", "-Elevation", "-Azimuth" for theodolite systems.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations.

            Default: None, meaning this setting will not be updated.

        remove_vignetting : bool
            Whether vignetting is removed in the calculation.

            Default: None, meaning this setting will not be updated.

        field_density : int
            The field density.

            Default: None, meaning this setting will not be updated.

        freq_1 : :class:`pint.Quantity` | float | int | str
            The first frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_2 : :class:`pint.Quantity` | float | int | str
            The second frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_3 : :class:`pint.Quantity` | float | int | str
            The third frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_4 : :class:`pint.Quantity` | float | int | str
            The fourth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_5 : :class:`pint.Quantity` | float | int | str
            The fifth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_6 : :class:`pint.Quantity` | float | int | str
            The sixth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings_view : :class:`.ConfigSettingsView`
            The settings view object for this analysis.
        """
        return cast(
            ConfigSettingsView,
            super().settings(
                lock,
                **filter_none_to_dict(
                    wave=wave,
                    sampling=sampling,
                    image_delta=image_delta,
                    scan_type=scan_type,
                    use_pol=use_pol,
                    remove_vignetting=remove_vignetting,
                    field_density=field_density,
                    freq_1=freq_1,
                    freq_2=freq_2,
                    freq_3=freq_3,
                    freq_4=freq_4,
                    freq_5=freq_5,
                    freq_6=freq_6,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        image_delta: ConvertableToRealScalarQuantityTy | None = None,
        scan_type: _TY_SCAN_TYPE | _TY_SCAN_TYPE_THEODOLITE | None = None,
        use_pol: bool | None = None,
        remove_vignetting: bool | None = None,
        field_density: int | None = None,
        freq_1: ConvertableToRealScalarQuantityTy | None = None,
        freq_2: ConvertableToRealScalarQuantityTy | None = None,
        freq_3: ConvertableToRealScalarQuantityTy | None = None,
        freq_4: ConvertableToRealScalarQuantityTy | None = None,
        freq_5: ConvertableToRealScalarQuantityTy | None = None,
        freq_6: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Temporarily apply settings to the Huygens MTF vs Field analysis.

        This is a context manager that temporarily applies the specified settings, then
        restores the previous settings when the context exits.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            Default: None, meaning this setting will not be updated.

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            The scan type to use. Can be "+y", "+x", "-y", "-x" for standard systems, or
            "+Elevation", "+Azimuth", "-Elevation", "-Azimuth" for theodolite systems.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations.

            Default: None, meaning this setting will not be updated.

        remove_vignetting : bool
            Whether vignetting is removed in the calculation.

            Default: None, meaning this setting will not be updated.

        field_density : int
            The field density.

            Default: None, meaning this setting will not be updated.

        freq_1 : :class:`pint.Quantity` | float | int | str
            The first frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_2 : :class:`pint.Quantity` | float | int | str
            The second frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_3 : :class:`pint.Quantity` | float | int | str
            The third frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_4 : :class:`pint.Quantity` | float | int | str
            The fourth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_5 : :class:`pint.Quantity` | float | int | str
            The fifth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_6 : :class:`pint.Quantity` | float | int | str
            The sixth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(
                wave=wave,
                sampling=sampling,
                image_delta=image_delta,
                scan_type=scan_type,
                use_pol=use_pol,
                remove_vignetting=remove_vignetting,
                field_density=field_density,
                freq_1=freq_1,
                freq_2=freq_2,
                freq_3=freq_3,
                freq_4=freq_4,
                freq_5=freq_5,
                freq_6=freq_6,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### Geometric MTF #####


class BaseGeometricAnalysis(Analysis[T_Out]):
    """A sequential mode Geometric MTF analysis base class."""

    _setting_metadata = {
        "sampling": _SettingInfo("SampleSize", validator=_validate_sampling, converter=_convert_sampling),
        "multiply_by_diff_lim": _SettingInfo("MultiplyByDiffractionLimit"),
        "scatter_rays": _SettingInfo("ScatterRays"),
    }

    @property
    def sampling(self) -> _TY_SAMPLING:
        """Resolution of ray grid used to sample the pupil."""
        return self.settings_view.sampling

    @sampling.setter
    def sampling(self, value: _TY_SAMPLING):
        self.settings_view.sampling = value

    @property
    def multiply_by_diff_lim(self) -> bool:
        """Whether MTF data will be scaled by diffraction-limited MTF."""
        return self.settings_view.multiply_by_diff_lim

    @multiply_by_diff_lim.setter
    def multiply_by_diff_lim(self, value: bool):
        self.settings_view.multiply_by_diff_lim = value

    @property
    def scatter_rays(self) -> bool:
        """Whether rays will be statistically scattered where appropriate."""
        return self.settings_view.scatter_rays

    @scatter_rays.setter
    def scatter_rays(self, value: bool):
        self.settings_view.scatter_rays = value


class GeometricMtfAnalysis(BaseGeometricAnalysis[GeometricMtfOutput], BaseMtfAnalysis[GeometricMtfOutput]):
    """A sequential mode Geometric MTF analysis."""

    _setting_metadata = {
        **BaseGeometricAnalysis._setting_metadata,
        **BaseMtfAnalysis._setting_metadata,
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Geometric MTF analysis."""
        super().__init__(AnalysisType.GeometricMtf, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        multiply_by_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        scatter_rays: bool | None = None,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> GeometricMtfOutput:
        """Execute the Geometric MTF analysis with the specified settings.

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

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        multiply_by_diff_lim : bool
            Whether MTF data will be scaled by diffraction-limited MTF.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value of this setting is used.

        scatter_rays : bool
            Whether rays will be statistically scattered where appropriate.

            Default: None, such that the current value of this setting is used.

        max_freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.GeometricMtfOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.seq import SeqSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                sampling=sampling,
                multiply_by_diff_lim=multiply_by_diff_lim,
                use_pol=use_pol,
                scatter_rays=scatter_rays,
                max_freq=max_freq,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_field: Field | Literal["all"] = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        meta = GeometricMtfExecMetadata(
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
            used_pol=settings_cache["use_pol"],
            mtf_units=opsys.system_data.units.mtf_units,
            mult_by_diff_lim=settings_cache["multiply_by_diff_lim"],
            scattered_rays=settings_cache["scatter_rays"],
        )
        return GeometricMtfOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        multiply_by_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        scatter_rays: bool | None = None,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Geometric MTF analysis settings.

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

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        multiply_by_diff_lim : bool
            Whether MTF data will be scaled by diffraction-limited MTF.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        scatter_rays : bool
            Whether rays will be statistically scattered where appropriate.

            Default: None, meaning this setting will not be updated.

        max_freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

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
                    sampling=sampling,
                    multiply_by_diff_lim=multiply_by_diff_lim,
                    use_pol=use_pol,
                    scatter_rays=scatter_rays,
                    max_freq=max_freq,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        multiply_by_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        scatter_rays: bool | None = None,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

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

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        multiply_by_diff_lim : bool
            Whether MTF data will be scaled by diffraction-limited MTF.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        scatter_rays : bool
            Whether rays will be statistically scattered where appropriate.

            Default: None, meaning this setting will not be updated.

        max_freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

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
                sampling=sampling,
                multiply_by_diff_lim=multiply_by_diff_lim,
                use_pol=use_pol,
                scatter_rays=scatter_rays,
                max_freq=max_freq,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


class GeometricMtfVsFieldAnalysis(BaseMtfVsFieldAnalysis):
    """A sequential mode Geometric MTF vs Field analysis."""

    _setting_metadata = {
        **BaseMtfVsFieldAnalysis._setting_metadata,
        "multiply_by_diff_lim": _SettingInfo("MultiplyByDiffractionLimit"),
        "scatter_rays": _SettingInfo("ScatterRays"),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Geometric MTF vs Field analysis."""
        super().__init__(AnalysisType.GeometricMtfvsField, opsys, **kwargs)

    @property
    def multiply_by_diff_lim(self) -> bool:
        """Whether MTF data will be scaled by diffraction-limited MTF."""
        return self.settings_view.multiply_by_diff_lim

    @multiply_by_diff_lim.setter
    def multiply_by_diff_lim(self, value: bool):
        self.settings_view.multiply_by_diff_lim = value

    @property
    def scatter_rays(self) -> bool:
        """Whether rays will be statistically scattered where appropriate."""
        return self.settings_view.scatter_rays

    @scatter_rays.setter
    def scatter_rays(self, value: bool):
        self.settings_view.scatter_rays = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        wave: Wavelength | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        multiply_by_diff_lim: bool | None = None,
        scatter_rays: bool | None = None,
        scan_type: _TY_SCAN_TYPE | _TY_SCAN_TYPE_THEODOLITE | None = None,
        use_pol: bool | None = None,
        remove_vignetting: bool | None = None,
        field_density: int | None = None,
        freq_1: ConvertableToRealScalarQuantityTy | None = None,
        freq_2: ConvertableToRealScalarQuantityTy | None = None,
        freq_3: ConvertableToRealScalarQuantityTy | None = None,
        freq_4: ConvertableToRealScalarQuantityTy | None = None,
        freq_5: ConvertableToRealScalarQuantityTy | None = None,
        freq_6: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> GeometricMtfVsFieldOutput:
        """Execute the Geometric MTF vs Field analysis with the specified settings.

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

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        multiply_by_diff_lim : bool
            Whether to multiply the MTF by the diffraction limit.

            Default: None, such that the current value of this setting is used.

        scatter_rays : bool
            Whether to scatter rays in the calculation.

            Default: None, such that the current value of this setting is used.

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            The scan type to use. Can be "+y", "+x", "-y", "-x" for standard systems, or
            "+Elevation", "+Azimuth", "-Elevation", "-Azimuth" for theodolite systems.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value of this setting is used.

        remove_vignetting : bool
            Whether vignetting is removed in the calculation.

            Default: None, such that the current value of this setting is used.

        field_density : int
            The field density, controlling the number of field points sampled.

            Default: None, such that the current value of this setting is used.

        freq_1 : :class:`pint.Quantity` | float | int | str
            The first frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        freq_2 : :class:`pint.Quantity` | float | int | str
            The second frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        freq_3 : :class:`pint.Quantity` | float | int | str
            The third frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        freq_4 : :class:`pint.Quantity` | float | int | str
            The fourth frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        freq_5 : :class:`pint.Quantity` | float | int | str
            The fifth frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        freq_6 : :class:`pint.Quantity` | float | int | str
            The sixth frequency to analyze. Value will be automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.GeometricMtfVsFieldOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.seq import SeqSystem

        if all([freq == 0 for freq in [freq_1, freq_2, freq_3, freq_4, freq_5, freq_6]]):
            raise ValueError("At least one of freq_1 to freq_6 must be non-zero.")

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                wave=wave,
                sampling=sampling,
                multiply_by_diff_lim=multiply_by_diff_lim,
                scatter_rays=scatter_rays,
                scan_type=scan_type,
                use_pol=use_pol,
                freq_1=freq_1,
                freq_2=freq_2,
                freq_3=freq_3,
                freq_4=freq_4,
                freq_5=freq_5,
                freq_6=freq_6,
                remove_vignetting=remove_vignetting,
                field_density=field_density,
            ),
        )

        settings_cache = self.get_last_settings()

        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        max_field_x = max([abs(fld.x.value) for fld in opsys.system_data.fields])
        max_field_y = max([abs(fld.y.value) for fld in opsys.system_data.fields])
        max_field_r = to_quantity(
            max(math.hypot(fld.x.value.m, fld.y.value.m) for fld in opsys.system_data.fields),
            opsys.system_data.fields.units,
        )

        if opsys.system_data.fields.norm == FieldNormType.Radial:
            field_normalization_type = "radial"
        else:
            field_normalization_type = "rectangular"

        meta = GeometricMtfVsFieldExecMetadata(
            **base_meta.asdict(),
            waves=(
                {wav.name: wav.getdata() for wav in opsys.system_data.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
            used_pol=settings_cache["use_pol"],
            scan_type=settings_cache["scan_type"],
            freqs=dict(
                freq_1=settings_cache["freq_1"],
                freq_2=settings_cache["freq_2"],
                freq_3=settings_cache["freq_3"],
                freq_4=settings_cache["freq_4"],
                freq_5=settings_cache["freq_5"],
                freq_6=settings_cache["freq_6"],
            ),
            remove_vignetting=settings_cache["remove_vignetting"],
            field_density=settings_cache["field_density"],
            lens_units=opsys.system_data.units.lens_units,
            field_units=opsys.system_data.fields.units,
            max_field_x=max_field_x,  # pyright: ignore[reportArgumentType]
            max_field_y=max_field_y,  # pyright: ignore[reportArgumentType]
            max_field_r=max_field_r,
            field_normalization_type=field_normalization_type,
            mult_by_diff_lim=settings_cache["multiply_by_diff_lim"],
            scattered_rays=settings_cache["scatter_rays"],
        )
        return GeometricMtfVsFieldOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        multiply_by_diff_lim: bool | None = None,
        scatter_rays: bool | None = None,
        scan_type: _TY_SCAN_TYPE | _TY_SCAN_TYPE_THEODOLITE | None = None,
        use_pol: bool | None = None,
        remove_vignetting: bool | None = None,
        field_density: int | None = None,
        freq_1: ConvertableToRealScalarQuantityTy | None = None,
        freq_2: ConvertableToRealScalarQuantityTy | None = None,
        freq_3: ConvertableToRealScalarQuantityTy | None = None,
        freq_4: ConvertableToRealScalarQuantityTy | None = None,
        freq_5: ConvertableToRealScalarQuantityTy | None = None,
        freq_6: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Apply settings to the Geometric MTF vs Field analysis.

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

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        multiply_by_diff_lim : bool
            Whether to multiply the MTF by the diffraction limit.

            Default: None, meaning this setting will not be updated.

        scatter_rays : bool
            Whether to scatter rays in the calculation.

            Default: None, meaning this setting will not be updated.

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            The scan type to use. Can be "+y", "+x", "-y", "-x" for standard systems, or
            "+Elevation", "+Azimuth", "-Elevation", "-Azimuth" for theodolite systems.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations.

            Default: None, meaning this setting will not be updated.

        remove_vignetting : bool
            Whether vignetting is removed in the calculation.

            Default: None, meaning this setting will not be updated.

        field_density : int
            The field density.

            Default: None, meaning this setting will not be updated.

        freq_1 : :class:`pint.Quantity` | float | int | str
            The first frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_2 : :class:`pint.Quantity` | float | int | str
            The second frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_3 : :class:`pint.Quantity` | float | int | str
            The third frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_4 : :class:`pint.Quantity` | float | int | str
            The fourth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_5 : :class:`pint.Quantity` | float | int | str
            The fifth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_6 : :class:`pint.Quantity` | float | int | str
            The sixth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings_view : :class:`.ConfigSettingsView`
            The settings view object for this analysis.
        """
        return cast(
            ConfigSettingsView,
            super().settings(
                lock,
                **filter_none_to_dict(
                    wave=wave,
                    sampling=sampling,
                    multiply_by_diff_lim=multiply_by_diff_lim,
                    scatter_rays=scatter_rays,
                    scan_type=scan_type,
                    use_pol=use_pol,
                    remove_vignetting=remove_vignetting,
                    field_density=field_density,
                    freq_1=freq_1,
                    freq_2=freq_2,
                    freq_3=freq_3,
                    freq_4=freq_4,
                    freq_5=freq_5,
                    freq_6=freq_6,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        multiply_by_diff_lim: bool | None = None,
        scatter_rays: bool | None = None,
        scan_type: _TY_SCAN_TYPE | _TY_SCAN_TYPE_THEODOLITE | None = None,
        use_pol: bool | None = None,
        remove_vignetting: bool | None = None,
        field_density: int | None = None,
        freq_1: ConvertableToRealScalarQuantityTy | None = None,
        freq_2: ConvertableToRealScalarQuantityTy | None = None,
        freq_3: ConvertableToRealScalarQuantityTy | None = None,
        freq_4: ConvertableToRealScalarQuantityTy | None = None,
        freq_5: ConvertableToRealScalarQuantityTy | None = None,
        freq_6: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Temporarily apply settings to the Geometric MTF vs Field analysis.

        This is a context manager that temporarily applies the specified settings, then
        restores the previous settings when the context exits.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, meaning this setting will not be updated.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        multiply_by_diff_lim : bool
            Whether to multiply the MTF by the diffraction limit.

            Default: None, meaning this setting will not be updated.

        scatter_rays : bool
            Whether to scatter rays in the calculation.

            Default: None, meaning this setting will not be updated.

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            The scan type to use. Can be "+y", "+x", "-y", "-x" for standard systems, or
            "+Elevation", "+Azimuth", "-Elevation", "-Azimuth" for theodolite systems.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations.

            Default: None, meaning this setting will not be updated.

        remove_vignetting : bool
            Whether vignetting is removed in the calculation.

            Default: None, meaning this setting will not be updated.

        field_density : int
            The field density.

            Default: None, meaning this setting will not be updated.

        freq_1 : :class:`pint.Quantity` | float | int | str
            The first frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_2 : :class:`pint.Quantity` | float | int | str
            The second frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_3 : :class:`pint.Quantity` | float | int | str
            The third frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_4 : :class:`pint.Quantity` | float | int | str
            The fourth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_5 : :class:`pint.Quantity` | float | int | str
            The fifth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        freq_6 : :class:`pint.Quantity` | float | int | str
            The sixth frequency to analyze.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(
                wave=wave,
                sampling=sampling,
                multiply_by_diff_lim=multiply_by_diff_lim,
                scatter_rays=scatter_rays,
                scan_type=scan_type,
                use_pol=use_pol,
                remove_vignetting=remove_vignetting,
                field_density=field_density,
                freq_1=freq_1,
                freq_2=freq_2,
                freq_3=freq_3,
                freq_4=freq_4,
                freq_5=freq_5,
                freq_6=freq_6,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


class GeometricThroughFocusMtfAnalysis(BaseGeometricAnalysis, BaseThroughFocusMtfAnalysis):
    """A sequential mode Geometric Through Focus MTF analysis."""

    _setting_metadata = {
        **BaseGeometricAnalysis._setting_metadata,
        **BaseThroughFocusMtfAnalysis._setting_metadata,
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Geometric MTF analysis."""
        super().__init__(AnalysisType.GeometricThroughFocusMtf, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        multiply_by_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        scatter_rays: bool | None = None,
        delta_focus: ConvertableToRealScalarQuantityTy | None = None,
        freq: ConvertableToRealScalarQuantityTy | None = None,
        num_of_steps: int | str | None = None,
        **_,
    ) -> GeometricThroughFocusMtfOutput:
        """Execute the Geometric MTF analysis with the specified settings.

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

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        multiply_by_diff_lim : bool
            Whether MTF data will be scaled by diffraction-limited MTF.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value of this setting is used.

        scatter_rays : bool
            Whether rays will be statistically scattered where appropriate.

            Default: None, such that the current value of this setting is used.

        delta_focus: :class:`pint.Quantity` | float | int | str
            For focal systems, delta focus is the ± Z-axis range of the plot in lens units. For afocal
            systems, delta focus is the ± optical power range of the plot in diopters.

            Default: None, such that the current value of this setting is used.

        freq : :class:`pint.Quantity` | float | int | str
            The frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: None, such that the current value of this setting is used.

        num_of_steps : int | str
            The number of focal planes at which the data is computed. A smooth curve is drawn through the
            computed points. More steps yield higher accuracy and longer computation times. In the text
            output, the 101 points at each selected field point are sampled from the smooth spline curve
            based on the "# Steps" calculated data points.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.GeometricThroughFocusMtfOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.seq import SeqSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                sampling=sampling,
                multiply_by_diff_lim=multiply_by_diff_lim,
                scatter_rays=scatter_rays,
                use_pol=use_pol,
                delta_focus=delta_focus,
                freq=freq,
                num_of_steps=num_of_steps,
            ),
        )
        settings_cache = self.get_last_settings()

        self._prepare_freq_settings_before_run(settings_cache)

        stg_field: Field | Literal["all"] = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        meta = GeometricThroughFocusMtfExecMetadata(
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
            mult_by_diff_lim=settings_cache["multiply_by_diff_lim"],
            used_pol=settings_cache["use_pol"],
            scattered_rays=settings_cache["scatter_rays"],
            delta_focus=settings_cache["delta_focus"],
            freq=settings_cache["freq"],
            num_of_steps=settings_cache["num_of_steps"],
        )
        return GeometricThroughFocusMtfOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        multiply_by_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        scatter_rays: bool | None = None,
        delta_focus: ConvertableToRealScalarQuantityTy | None = None,
        freq: ConvertableToRealScalarQuantityTy | None = None,
        num_of_steps: int | str | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Geometric MTF analysis settings.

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

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        multiply_by_diff_lim : bool
            Whether MTF data will be scaled by diffraction-limited MTF.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        scatter_rays : bool
            Whether rays will be statistically scattered where appropriate.

            Default: None, meaning this setting will not be updated.

        delta_focus: :class:`pint.Quantity` | float | int | str
            For focal systems, delta focus is the ± Z-axis range of the plot in lens units. For afocal
            systems, delta focus is the ± optical power range of the plot in diopters.

            Default: None, meaning this setting will be not updated.

        freq : :class:`pint.Quantity` | float | int | str
            The frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, meaning this setting will be not updated.

        num_of_steps : int | str
            The number of focal planes at which the data is computed. A smooth curve is drawn through the
            computed points. More steps yield higher accuracy and longer computation times. In the text
            output, the 101 points at each selected field point are sampled from the smooth spline curve
            based on the "# Steps" calculated data points.

            Default: None, meaning this setting will be not updated.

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
                    sampling=sampling,
                    multiply_by_diff_lim=multiply_by_diff_lim,
                    use_pol=use_pol,
                    scatter_rays=scatter_rays,
                    delta_focus=delta_focus,
                    freq=freq,
                    num_of_steps=num_of_steps,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        multiply_by_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        scatter_rays: bool | None = None,
        delta_focus: ConvertableToRealScalarQuantityTy | None = None,
        freq: ConvertableToRealScalarQuantityTy | None = None,
        num_of_steps: int | str | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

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

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        multiply_by_diff_lim : bool
            Whether MTF data will be scaled by diffraction-limited MTF.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        scatter_rays : bool
            Whether rays will be statistically scattered where appropriate.

            Default: None, meaning this setting will not be updated.

        delta_focus: :class:`pint.Quantity` | float
            For focal systems, delta focus is the ± Z-axis range of the plot in lens units. For afocal
            systems, delta focus is the ± optical power range of the plot in diopters.

            Default: None, meaning this setting will be not updated.

        freq : :class:`pint.Quantity` | float
            The frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, meaning this setting will be not updated.

        num_of_steps : int | str
            The number of focal planes at which the data is computed. A smooth curve is drawn through the
            computed points. More steps yield higher accuracy and longer computation times. In the text
            output, the 101 points at each selected field point are sampled from the smooth spline curve
            based on the "# Steps" calculated data points.

            Default: None, meaning this setting will be not updated.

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
                sampling=sampling,
                multiply_by_diff_lim=multiply_by_diff_lim,
                use_pol=use_pol,
                scatter_rays=scatter_rays,
                delta_focus=delta_focus,
                freq=freq,
                num_of_steps=num_of_steps,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)
