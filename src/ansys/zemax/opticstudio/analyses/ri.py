# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

# pyright: reportReturnType=false

"""Relative Illumination analysis classes."""

from contextlib import contextmanager
from typing import Iterable, Literal

from .._setting_info import _SettingInfo, _WavelengthSettingInfo
from ..enums.analyses import AnalysisType
from ..enums.fields import FieldNormType, FieldType
from ..results.outputs.analyses.ri import RelativeIlluminationExecMetadata, RelativeIlluminationOutput
from ..sysdata.wavelength import Wavelength, WavelengthData
from ..task import ConfigSettingsView, Task
from ..utilities.misc import filter_none_to_dict
from ..utilities.units import to_quantity
from .analysis import Analysis

_TY_SCAN_TYPE = Literal["+y", "+x", "-y", "-x"]
_TY_SCAN_TYPE_THEODOLITE = Literal["+Elevation", "+Azimuth", "-Elevation", "-Azimuth"]


def _validate_scan_type(value: str, opsys, *_):
    if not isinstance(value, str):
        if opsys.field_type == FieldType.TheodoliteAngle:
            raise ValueError(f"Expected scan_type to be one of: {_TY_SCAN_TYPE_THEODOLITE.__args__}")
        else:
            raise ValueError(f"Expected scan_type to be one of: {_TY_SCAN_TYPE.__args__}")

    value = str(value).lower()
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


def _validate_ray_density(value, *_):
    value = int(value)
    if value < 5 or value > 99:
        raise ValueError("Expected ray_density to be integer in range [5, 99]")
    return value


def _validate_field_density(value, *_):
    value = int(value)
    if value < 5 or value > 100:
        raise ValueError("Expected field_density to be integer in range [5, 100]")
    return value


class RelativeIlluminationAnalysis(Analysis[RelativeIlluminationOutput]):
    """Relative Illumination analysis."""

    _setting_metadata = {
        "wave": _WavelengthSettingInfo("Wavelength", allow_all=False),
        "scan_type": _SettingInfo("ScanType", validator=_validate_scan_type, converter=_convert_scan_type),
        "ray_density": _SettingInfo("RayDensity", validator=_validate_ray_density),
        "field_density": _SettingInfo("FieldDensity", validator=_validate_field_density),
        "used_pol": _SettingInfo("UsePolarization"),
        "remove_vignetting": _SettingInfo("RemoveVignettingFactors"),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None, **kwargs):
        """Initialize the analysis."""
        super().__init__(AnalysisType.RelativeIllumination, opsys=opsys, defer_sview_init=True, **kwargs)

        # We handle this in the plot() function of the output object, so always set to False in the analysis itself.
        self.TheSettings.LogScale = False
        self._initialize(self.TheSettings, has_interface=True, support_cfg_files=True)

    @property
    def wave(self) -> Wavelength:
        """Wavelength to use in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | int | str):
        self.settings_view.wave = value

    @property
    def scan_type(self) -> str:
        """Scan type settings."""
        return self.settings_view.scan_type

    @scan_type.setter
    def scan_type(self, value: str):
        self.settings_view.scan_type = value

    @property
    def ray_density(self) -> int:
        """Ray density settings."""
        return self.settings_view.ray_density

    @ray_density.setter
    def ray_density(self, value: int):
        self.settings_view.ray_density = value

    @property
    def field_density(self) -> int:
        """Number of field points sampled along the scan direction."""
        return self.settings_view.field_density

    @field_density.setter
    def field_density(self, value: int):
        self.settings_view.field_density = value

    @property
    def used_pol(self) -> bool:
        """Whether polarization is considered in the calculation."""
        return self.settings_view.used_pol

    @used_pol.setter
    def used_pol(self, value: bool):
        self.settings_view.used_pol = value

    @property
    def remove_vignetting(self) -> bool:
        """Whether to remove the vignetting factor from the calculation."""
        return self.settings_view.remove_vignetting

    @remove_vignetting.setter
    def remove_vignetting(self, value: bool):
        self.settings_view.remove_vignetting = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        wave: Wavelength | int | str | None = None,
        scan_type: str | None = None,
        ray_density: int | None = None,
        field_density: int | None = None,
        used_pol: bool | None = None,
        remove_vignetting: bool | None = None,
        **_,
    ) -> RelativeIlluminationOutput:
        """Execute the Relative Illumination analysis with the specified settings.

        Parameters
        ----------
        wave : :class:`.Wavelength` | int | str
            Wavelength to use. This can be a :class:`.Wavelength` instance, an integer corresponding
            to the wave number, or a string corresponding to a wavelength alias / name.

            Default: None, such that the current value as given by
            :attr:`.RelativeIlluminationAnalysis.wave` is used.

        scan_type : {"+y", "+x", "-y", "-x"}
            Direction of field scan. For theodolite angle field types, use
            {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"} instead.

            Default: None, such that the current value as given by
            :attr:`.RelativeIlluminationAnalysis.scan_type` is used.

        ray_density : int
            Number of rays traced per field point. Must be an integer in the range [5, 99].

            Default: None, such that the current value as given by
            :attr:`.RelativeIlluminationAnalysis.ray_density` is used.

        field_density : int
            Number of field points sampled along the scan direction. Must be an integer in the range [5, 100].

            Default: None, such that the current value as given by
            :attr:`.RelativeIlluminationAnalysis.field_density` is used.

        used_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value as given by
            :attr:`.RelativeIlluminationAnalysis.used_pol` is used.

        remove_vignetting : bool
            Whether to remove the vignetting factor from the calculation.

            Default: None, such that the current value as given by
            :attr:`.RelativeIlluminationAnalysis.remove_vignetting` is used.

        Returns
        -------
        out : :class:`.RelativeIlluminationOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.seq import SeqSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                wave=wave,
                scan_type=scan_type,
                ray_density=ray_density,
                field_density=field_density,
                used_pol=used_pol,
                remove_vignetting=remove_vignetting,
            ),
        )

        settings_cache = self.get_last_settings()

        stg_wave: WavelengthData = settings_cache["wave"].getdata()

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        if opsys.system_data.fields.norm == FieldNormType.Radial:
            field_normalization_type = "radial"
        else:
            field_normalization_type = "rectangular"
        meta = RelativeIlluminationExecMetadata(
            **base_meta.asdict(),
            wave=stg_wave,
            scan_type=settings_cache["scan_type"],
            ray_density=settings_cache["ray_density"],
            field_density=settings_cache["field_density"],
            used_pol=settings_cache["used_pol"],
            remove_vignetting=settings_cache["remove_vignetting"],
            field_units=opsys.fields.units,
            max_field_x=to_quantity(opsys.fields.maximum_x.x.value, opsys.fields.units),
            max_field_y=to_quantity(opsys.fields.maximum_y.y.value, opsys.fields.units),
            field_normalization_type=field_normalization_type,
        )

        return RelativeIlluminationOutput(TheResults, metadata=meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | int | str | None = None,
        scan_type: str | None = None,
        ray_density: int | None = None,
        field_density: int | None = None,
        used_pol: bool | None = None,
        remove_vignetting: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Relative Illumination analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        wave : :class:`.Wavelength` | int | str
            Wavelength to use. This can be a :class:`.Wavelength` instance, an integer corresponding
            to the wave number, or a string corresponding to a wavelength alias / name.

            Default: None, meaning this setting will not updated.

        scan_type : {"+y", "+x", "-y", "-x"}
            Direction of field scan. For theodolite angle field types, use
            {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"} instead.

            Default: None, meaning this setting will not updated.

        ray_density : int
            Number of rays traced per field point. Must be an integer in the range [5, 99].

            Default: None, meaning this setting will not updated.

        field_density : int
            Number of field points sampled along the scan direction. Must be an integer in the range [5, 100].

            Default: None, meaning this setting will not updated.

        used_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not updated.

        remove_vignetting : bool
            Whether to remove the vignetting factor from the calculation.

            Default: None, meaning this setting will not updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock,
            **filter_none_to_dict(
                wave=wave,
                scan_type=scan_type,
                ray_density=ray_density,
                field_density=field_density,
                used_pol=used_pol,
                remove_vignetting=remove_vignetting,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | int | str | None = None,
        scan_type: str | None = None,
        ray_density: int | None = None,
        field_density: int | None = None,
        used_pol: bool | None = None,
        remove_vignetting: bool | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        wave : :class:`.Wavelength` | int | str
            Wavelength to use. This can be a :class:`.Wavelength` instance, an integer corresponding
            to the wave number, or a string corresponding to a wavelength alias / name.

            Default: None, meaning this setting will not updated.

        scan_type : {"+y", "+x", "-y", "-x"}
            Direction of field scan. For theodolite angle field types, use
            {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"} instead.

            Default: None, meaning this setting will not updated.

        ray_density : int
            Number of rays traced per field point. Must be an integer in the range [5, 99].

            Default: None, meaning this setting will not updated.

        field_density : int
            Number of field points sampled along the scan direction. Must be an integer in the range [5, 100].

            Default: None, meaning this setting will not updated.

        used_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not updated.

        remove_vignetting : bool
            Whether to remove the vignetting factor from the calculation.

            Default: None, meaning this setting will not updated.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(
                wave=wave,
                scan_type=scan_type,
                ray_density=ray_density,
                field_density=field_density,
                used_pol=used_pol,
                remove_vignetting=remove_vignetting,
            ),
        ) as settings_view:
            yield settings_view
