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

"""Coating RTA analysis classes."""


from contextlib import contextmanager
import logging
from typing import Generator, Iterable, cast

from .._setting_info import _SURF_SETTING_INFO, _SettingInfo, _WavelengthSettingInfo
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.coatings import (
    SEQAbsorptionVsAngleOutput,
    SEQAbsorptionVsWavelengthOutput,
    SEQReflectionVsAngleOutput,
    SEQReflectionVsWavelengthOutput,
    SEQRTAAngleExecMetadata,
    SEQRTAWavelengthExecMetadata,
    SEQTransmissionVsAngleOutput,
    SEQTransmissionVsWavelengthOutput,
)
from ..surfaces import Surface
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import filter_none_to_dict
from ..utilities.units import to_quantity
from .analysis import Analysis, T_Out

logger = logging.getLogger(__name__)


def _validate_positive_angle(value, *_):
    value = to_quantity(value, "deg").m
    if value < 0 or value > 90:
        raise ValueError("min_angle and max_angle should be in [0, 90] degrees")
    return float(value)


def _validate_angle(value, *_):
    value = to_quantity(value, "deg").m
    if value < -90 or value > 90:
        raise ValueError("angle should be in [-90, 90] degrees")
    return float(value)


def _convert_angle(value, *_):
    return to_quantity(float(value), "deg")


def _validate_wave(value, *_):
    value = to_quantity(value, "um").m
    if value < 0:
        raise ValueError("wavelength cannot be negative!")
    return float(value)


def _convert_wave(value, *_):
    return to_quantity(float(value), "um")


class BaseSEQRTAAngleAnalysis(Analysis[T_Out]):
    """Base class for coating RTA analyses."""

    _setting_metadata = {
        "surf": _SURF_SETTING_INFO,
        "wave": _WavelengthSettingInfo("Wavelength", allow_all=False),
        "min_angle": _SettingInfo("MinAngle", validator=_validate_positive_angle, converter=_convert_angle),
        "max_angle": _SettingInfo("MaxAngle", validator=_validate_positive_angle, converter=_convert_angle),
    }

    _only_enabled_for = "seq"

    @property
    def surf(self) -> Surface:
        """Surface at which the coating data are evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | str | int):
        self.settings_view.surf = value

    @property
    def wave(self) -> Wavelength:
        """Wavelength used in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | str | int):
        self.settings_view.wave = value

    @property
    def min_angle(self) -> RealQuantityTy:
        """Minimum angle of incidence evaluated."""
        return self.settings_view.min_angle

    @min_angle.setter
    def min_angle(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.min_angle = value

    @property
    def max_angle(self) -> RealQuantityTy:
        """Maximum angle of incidence evaluated."""
        return self.settings_view.max_angle

    @max_angle.setter
    def max_angle(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.max_angle = value

    @property
    def angle_range(self) -> tuple[RealQuantityTy, RealQuantityTy]:
        """Range of angles evaluated."""
        return self.min_angle, self.max_angle

    @angle_range.setter
    def angle_range(self, value: tuple[ConvertableToRealScalarQuantityTy, ConvertableToRealScalarQuantityTy]):
        min_angle, max_angle = value
        self.min_angle = min_angle
        self.max_angle = max_angle

    def _rta_base_run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        min_angle: ConvertableToRealScalarQuantityTy | None = None,
        max_angle: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ):
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                wave=wave,
                min_angle=min_angle,
                max_angle=max_angle,
            ),
        )

        settings_cache = self.get_last_settings()

        if settings_cache["min_angle"] > settings_cache["max_angle"]:
            raise ValueError(
                f"min_angle should be less than or equal to max_angle, "
                f"but got min_angle={settings_cache['min_angle']} "
                f"and max_angle={settings_cache['max_angle']}"
            )

        stg_surf: Surface = settings_cache["surf"]
        stg_wave: Wavelength = settings_cache["wave"]

        meta = SEQRTAAngleExecMetadata(
            **base_meta.asdict(),
            coating=stg_surf.coating.value,
            surf_info=stg_surf.get_basic_info(),
            wave=stg_wave.getdata(),
        )

        return TheResults, meta, name

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        min_angle: ConvertableToRealScalarQuantityTy | None = None,
        max_angle: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the coating data vs angle is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting is not updated.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: None, meaning this setting is not updated.

        min_angle : :class:`pint.Quantity` | float | int | str
            Minimum angle for which to compute coating data vs angle.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, meaning this setting is not updated.

        max_angle : :class:`pint.Quantity` | float | int | str
            Maximum angle for which to compute coating data vs angle.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, meaning this setting is not updated.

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
                    wave=wave,
                    min_angle=min_angle,
                    max_angle=max_angle,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        min_angle: ConvertableToRealScalarQuantityTy | None = None,
        max_angle: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the coating data vs angle is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting is not updated.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: None, meaning this setting is not updated.

        min_angle : :class:`pint.Quantity` | float | int | str
            Minimum angle for which to compute coating data vs angle.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, meaning this setting is not updated.

        max_angle : :class:`pint.Quantity` | float | int | str
            Maximum angle for which to compute coating data vs angle.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, meaning this setting is not updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                surf=surf,
                wave=wave,
                min_angle=min_angle,
                max_angle=max_angle,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


class BaseSEQRTAWavelengthAnalysis(Analysis[T_Out]):
    """Base class for coating RTA analyses."""

    _setting_metadata = {
        "surf": _SURF_SETTING_INFO,
        "min_wave": _SettingInfo("MinWavelength", validator=_validate_wave, converter=_convert_wave),
        "max_wave": _SettingInfo("MaxWavelength", validator=_validate_wave, converter=_convert_wave),
        "angle": _SettingInfo("Angle", validator=_validate_angle, converter=_convert_angle),
    }

    _only_enabled_for = "seq"

    @property
    def surf(self) -> Surface:
        """Surface at which the coating data are evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | str | int):
        self.settings_view.surf = value

    @property
    def min_wave(self) -> RealQuantityTy:
        """Minimum wavelength used in the calculation."""
        return self.settings_view.min_wave

    @min_wave.setter
    def min_wave(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.min_wave = value

    @property
    def max_wave(self) -> RealQuantityTy:
        """Maximum wavelength used in the calculation."""
        return self.settings_view.max_wave

    @max_wave.setter
    def max_wave(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.max_wave = value

    @property
    def angle(self) -> RealQuantityTy:
        """Angle of incidence at which the coating data are evaluated."""
        return self.settings_view.angle

    @angle.setter
    def angle(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.angle = value

    @property
    def wave_range(self) -> tuple[RealQuantityTy, RealQuantityTy]:
        """Range of wavelengths evaluated."""
        return self.min_wave, self.max_wave

    @wave_range.setter
    def wave_range(self, value: tuple[ConvertableToRealScalarQuantityTy, ConvertableToRealScalarQuantityTy]):
        min_wave, max_wave = value
        self.min_wave = min_wave
        self.max_wave = max_wave

    def _rta_base_run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        min_wave: ConvertableToRealScalarQuantityTy | None = None,
        max_wave: ConvertableToRealScalarQuantityTy | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ):
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                min_wave=min_wave,
                max_wave=max_wave,
                angle=angle,
            ),
        )

        settings_cache = self.get_last_settings()

        if settings_cache["min_wave"] > settings_cache["max_wave"]:
            raise ValueError(
                f"min_wave should be less than or equal to max_wave, "
                f"but got min_wave={settings_cache['min_wave']} "
                f"and max_wave={settings_cache['max_wave']}"
            )

        stg_surf: Surface = settings_cache["surf"]

        meta = SEQRTAWavelengthExecMetadata(
            **base_meta.asdict(),
            coating=stg_surf.coating.value,
            surf_info=stg_surf.get_basic_info(),
            angle=settings_cache["angle"],
        )

        return TheResults, meta, name

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        min_wave: ConvertableToRealScalarQuantityTy | None = None,
        max_wave: ConvertableToRealScalarQuantityTy | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the coating data vs wavelength is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting is not updated.

        min_wave : :class:`pint.Quantity` | float | int | str
            Minimum wavelength for which to compute coating data vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: None, meaning this setting is not updated.

        max_wave : :class:`pint.Quantity` | float | int | str
            Maximum wavelength for which to compute coating data vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: None, meaning this setting is not updated.

        angle : :class:`pint.Quantity` | float | int | str
            Angle of incidence at which to evaluate the coating data vs wavelength data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, meaning this setting is not updated.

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
                    min_wave=min_wave,
                    max_wave=max_wave,
                    angle=angle,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        min_wave: ConvertableToRealScalarQuantityTy | None = None,
        max_wave: ConvertableToRealScalarQuantityTy | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the coating data vs wavelength is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting is not updated.

        min_wave : :class:`pint.Quantity` | float | int | str
            Minimum wavelength for which to compute coating data vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: None, meaning this setting is not updated.

        max_wave : :class:`pint.Quantity` | float | int | str
            Maximum wavelength for which to compute coating data vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: None, meaning this setting is not updated.

        angle : :class:`pint.Quantity` | float | int | str
            Angle of incidence at which to evaluate the coating data vs wavelength data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, meaning this setting is not updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                surf=surf,
                min_wave=min_wave,
                max_wave=max_wave,
                angle=angle,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


class SEQReflectionVsAngleAnalysis(BaseSEQRTAAngleAnalysis[SEQReflectionVsAngleOutput]):
    """Class for reflection vs angle output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Initialize reflection vs angle analysis."""
        super().__init__(AnalysisType.ReflectionvsAngle, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        min_angle: ConvertableToRealScalarQuantityTy | None = None,
        max_angle: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> SEQReflectionVsAngleOutput:
        """Execute the Reflection vs Angle analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating reflection vs angle is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: None, such that the current value of this setting is used.

        min_angle : :class:`pint.Quantity` | float | int | str
            Minimum angle for which to compute reflection vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, such that the current value of this setting is used.

        max_angle : :class:`pint.Quantity` | float | int | str
            Maximum angle for which to compute reflection vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.SEQReflectionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            surf=surf,
            wave=wave,
            min_angle=min_angle,
            max_angle=max_angle,
            **_,
        )

        return SEQReflectionVsAngleOutput(TheResults, meta, name=name)


class SEQTransmissionVsAngleAnalysis(BaseSEQRTAAngleAnalysis[SEQTransmissionVsAngleOutput]):
    """Class for transmission vs angle output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Initialize transmission vs angle analysis."""
        super().__init__(AnalysisType.TransmissionvsAngle, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        min_angle: ConvertableToRealScalarQuantityTy | None = None,
        max_angle: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> SEQTransmissionVsAngleOutput:
        """Execute the Transmission vs Angle analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating transmission vs angle is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: None, such that the current value of this setting is used.

        min_angle : :class:`pint.Quantity` | float | int | str
            Minimum angle for which to compute transmission vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, such that the current value of this setting is used.

        max_angle : :class:`pint.Quantity` | float | int | str
            Maximum angle for which to compute transmission vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.SEQTransmissionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            surf=surf,
            wave=wave,
            min_angle=min_angle,
            max_angle=max_angle,
            **_,
        )

        return SEQTransmissionVsAngleOutput(TheResults, meta, name=name)


class SEQAbsorptionVsAngleAnalysis(BaseSEQRTAAngleAnalysis[SEQAbsorptionVsAngleOutput]):
    """Class for absorption vs angle output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Initialize absorption vs angle analysis."""
        super().__init__(AnalysisType.AbsorptionvsAngle, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        min_angle: ConvertableToRealScalarQuantityTy | None = None,
        max_angle: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> SEQAbsorptionVsAngleOutput:
        """Execute the Absorption vs Angle analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating absorption vs angle is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: None, such that the current value of this setting is used.

        min_angle : :class:`pint.Quantity` | float | int | str
            Minimum angle for which to compute absorption vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, such that the current value of this setting is used.

        max_angle : :class:`pint.Quantity` | float | int | str
            Maximum angle for which to compute absorption vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.SEQAbsorptionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            surf=surf,
            wave=wave,
            min_angle=min_angle,
            max_angle=max_angle,
            **_,
        )

        return SEQAbsorptionVsAngleOutput(TheResults, meta, name=name)


class SEQReflectionVsWavelengthAnalysis(BaseSEQRTAWavelengthAnalysis[SEQReflectionVsWavelengthOutput]):
    """Class for reflection vs wavelength output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Initialize reflection vs wavelength analysis."""
        super().__init__(AnalysisType.ReflectionvsWavelength, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        min_wave: ConvertableToRealScalarQuantityTy | None = None,
        max_wave: ConvertableToRealScalarQuantityTy | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> SEQReflectionVsWavelengthOutput:
        """Execute the Reflection vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating reflection vs wavelength is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        min_wave : :class:`pint.Quantity` | float | int | str
            Minimum wavelength for which to compute reflection vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: None, such that the current value of this setting is used.

        max_wave : :class:`pint.Quantity` | float | int | str
            Maximum wavelength for which to compute reflection vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: None, such that the current value of this setting is used.

        angle : :class:`pint.Quantity` | float | int | str
            Angle of incidence at which to evaluate the reflection vs wavelength data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.SEQReflectionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            surf=surf,
            min_wave=min_wave,
            max_wave=max_wave,
            angle=angle,
            **_,
        )

        return SEQReflectionVsWavelengthOutput(TheResults, meta, name=name)


class SEQTransmissionVsWavelengthAnalysis(BaseSEQRTAWavelengthAnalysis[SEQTransmissionVsWavelengthOutput]):
    """Class for transmission vs wavelength output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Initialize transmission vs wavelength analysis."""
        super().__init__(AnalysisType.TransmissionvsWavelength, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        min_wave: ConvertableToRealScalarQuantityTy | None = None,
        max_wave: ConvertableToRealScalarQuantityTy | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> SEQTransmissionVsWavelengthOutput:
        """Execute the Transmission vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating transmission vs wavelength is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        min_wave : :class:`pint.Quantity` | float | int | str
            Minimum wavelength for which to compute transmission vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: None, such that the current value of this setting is used.

        max_wave : :class:`pint.Quantity` | float | int | str
            Maximum wavelength for which to compute transmission vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: None, such that the current value of this setting is used.

        angle : :class:`pint.Quantity` | float | int | str
            Angle of incidence at which to evaluate the transmission vs wavelength data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.SEQTransmissionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            surf=surf,
            min_wave=min_wave,
            max_wave=max_wave,
            angle=angle,
            **_,
        )

        return SEQTransmissionVsWavelengthOutput(TheResults, meta, name=name)


class SEQAbsorptionVsWavelengthAnalysis(BaseSEQRTAWavelengthAnalysis[SEQAbsorptionVsWavelengthOutput]):
    """Class for absorption vs wavelength output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Initialize absorption vs wavelength analysis."""
        super().__init__(AnalysisType.AbsorptionvsWavelength, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        min_wave: ConvertableToRealScalarQuantityTy | None = None,
        max_wave: ConvertableToRealScalarQuantityTy | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> SEQAbsorptionVsWavelengthOutput:
        """Execute the Absorption vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating absorption vs wavelength is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        min_wave : :class:`pint.Quantity` | float | int | str
            Minimum wavelength for which to compute absorption vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: None, such that the current value of this setting is used.

        max_wave : :class:`pint.Quantity` | float | int | str
            Maximum wavelength for which to compute absorption vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: None, such that the current value of this setting is used.

        angle : :class:`pint.Quantity` | float | int | str
            Angle of incidence at which to evaluate the absorption vs wavelength data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.SEQAbsorptionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            surf=surf,
            min_wave=min_wave,
            max_wave=max_wave,
            angle=angle,
            **_,
        )

        return SEQAbsorptionVsWavelengthOutput(TheResults, meta, name=name)
