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

"""Color aberration type analysis classes."""

from contextlib import contextmanager
from typing import Generator, Iterable, cast

from .._setting_info import _SettingInfo
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.color import (
    ChromaticFocalShiftExecMetadata,
    ChromaticFocalShiftOutput,
    LateralColorExecMetadata,
    LateralColorOutput,
)
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy
from ..utilities.misc import filter_none_to_dict
from .analysis import Analysis


class LateralColorAnalysis(Analysis[LateralColorOutput]):
    """A sequential mode lateral color analysis."""

    _setting_metadata = {
        "all_waves": _SettingInfo("AllWavelengths"),
        "use_real_rays": _SettingInfo("UseRealRays"),
        "include_airy_disk": _SettingInfo("ShowAiryDisk"),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Lateral Color analysis."""
        super().__init__(AnalysisType.LateralColor, opsys, **kwargs)

    @property
    def all_waves(self) -> bool:
        """Whether to compute lateral color for all wavelengths.

        If False, then the difference between the shortest and longest wavelength rays will be used.
        """
        return self.settings_view.all_waves

    @all_waves.setter
    def all_waves(self, value: bool):
        self.settings_view.all_waves = value

    @property
    def use_real_rays(self) -> bool:
        """Whether to use real or paraxial rays."""
        return self.settings_view.use_real_rays

    @use_real_rays.setter
    def use_real_rays(self, value: bool):
        self.settings_view.use_real_rays = value

    @property
    def include_airy_disk(self) -> bool:
        """Whether to include the Airy disk radius in the results data."""
        return self.settings_view.include_airy_disk

    @include_airy_disk.setter
    def include_airy_disk(self, value: bool):
        self.settings_view.include_airy_disk = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        all_waves: bool | None = None,
        use_real_rays: bool | None = None,
        include_airy_disk: bool | None = None,
        **_,
    ) -> LateralColorOutput:
        """Execute the Lateral Color analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        all_waves : bool
            Whether to compute lateral color for all wavelengths. If False, then the difference between the
            shortest and longest wavelength rays will be used.

            Default: None, such that the current value of this setting is used.

        use_real_rays : bool
            Whether to use real or paraxial rays.

            Default: None, such that the current value of this setting is used.

        include_airy_disk : bool
            Whether to include the Airy disk radius in the results data.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.LateralColorOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                all_waves=all_waves,
                use_real_rays=use_real_rays,
                include_airy_disk=include_airy_disk,
            ),
        )

        settings_cache = self.get_last_settings()
        all_waves = settings_cache["all_waves"]
        if settings_cache["all_waves"]:
            mode = "Polychromatic"
            waves = {wav.name: wav.getdata() for wav in self.opsys.system_data.wavelengths}
        else:
            mode = "Shortest-Longest Wavelengths Difference"
            short_wave = self.opsys.system_data.wavelengths.minimum
            long_wave = self.opsys.system_data.wavelengths.maximum
            waves = {wav.name: wav.getdata() for wav in (short_wave, long_wave)}

        meta = LateralColorExecMetadata(
            **base_meta.asdict(),
            mode=mode,
            waves=waves,
            units=(
                self.opsys.system_data.units.afocal_units
                if self.opsys.system_data.is_afocal  # pyright: ignore[reportAttributeAccessIssue]
                else self.opsys.lens_units
            ),
            included_airy=settings_cache["include_airy_disk"],
        )
        return LateralColorOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        all_waves: bool | None = None,
        use_real_rays: bool | None = None,
        include_airy_disk: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Lateral Color analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        all_waves : bool
            Whether to compute lateral color for all wavelengths. If False, then the difference between the
            shortest and longest wavelength rays will be used.

            Default: None, meaning this setting will not be updated.

        use_real_rays : bool
            Whether to use real or paraxial rays.

            Default: None, meaning this setting will not be updated.

        include_airy_disk : bool
            Whether to include the Airy disk radius in the results data.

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
                    all_waves=all_waves,
                    use_real_rays=use_real_rays,
                    include_airy_disk=include_airy_disk,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        all_waves: bool | None = None,
        use_real_rays: bool | None = None,
        include_airy_disk: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        all_waves : bool
            Whether to compute lateral color for all wavelengths. If False, then the difference between the
            shortest and longest wavelength rays will be used.

            Default: None, meaning this setting will not be updated.

        use_real_rays : bool
            Whether to use real or paraxial rays.

            Default: None, meaning this setting will not be updated.

        include_airy_disk : bool
            Whether to include the Airy disk radius in the results data.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(
                all_waves=all_waves,
                use_real_rays=use_real_rays,
                include_airy_disk=include_airy_disk,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


def _validate_pupil_zone(value, *_):
    value = float(value)
    if not (0 <= value <= 1):
        raise ValueError("Pupil zone must be in the range [0, 1].")
    return value


class ChromaticFocalShiftAnalysis(Analysis[ChromaticFocalShiftOutput]):
    """A sequential mode chromatic focal shift analysis."""

    _setting_metadata = {
        "pupil_zone": _SettingInfo("PupilZone", validator=_validate_pupil_zone),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Chromatic Focal Shift analysis."""
        super().__init__(AnalysisType.FocalShiftDiagram, opsys, **kwargs)

    @property
    def pupil_zone(self) -> float:
        """The pupil zone at which to compute the chromatic focal shift."""
        return self.settings_view.pupil_zone

    @pupil_zone.setter
    def pupil_zone(self, value: float):
        self.settings_view.pupil_zone = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        ref_wave: Wavelength | ConvertableToRealScalarQuantityTy | None = None,
        pupil_zone: float | None = None,
        **_,
    ) -> ChromaticFocalShiftOutput:
        """Execute the Chromatic Focal Shift analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        ref_wave : :class:`.Wavelength` | :class:`pint.Quantity` | float | int | str
            The reference wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - a value that converts to a :class:`pint.Quantity` representing a wavelength override, if no
                  units are specified then microns are assumed.

            Default: None, meaning the current primary wavelength value will be used.

        pupil_zone : float
            The normalized radius of the pupil zone to consider for the analysis. Must be in the range [0, 1].

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.ChromaticFocalShiftOutput`
            An object containing the results from the analysis execution.
        """
        ref_wave_data = self.opsys.primary_wavelength.getdata()
        if ref_wave is not None:
            if isinstance(ref_wave, Wavelength):
                ref_wave = ref_wave.wavelength.value
            elif wave := self.opsys.wavelengths.get(ref_wave):  # pyright: ignore[reportArgumentType]
                ref_wave = wave.wavelength.value

            with self.opsys.primary_wavelength.wavelength.temp_value(ref_wave):
                ref_wave_data = self.opsys.primary_wavelength.getdata()
                TheResults, base_meta = self._base_run(
                    show_progress=show_progress,
                    **filter_none_to_dict(pupil_zone=pupil_zone),
                )
        else:
            TheResults, base_meta = self._base_run(
                show_progress=show_progress,
                **filter_none_to_dict(pupil_zone=pupil_zone),
            )

        settings_cache = self.get_last_settings()
        meta = ChromaticFocalShiftExecMetadata(
            **base_meta.asdict(),
            ref_wave=ref_wave_data,
            pupil_zone=settings_cache["pupil_zone"],
            units=self.opsys.lens_units,
        )
        return ChromaticFocalShiftOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        pupil_zone: float | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Chromatic Focal Shift analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        pupil_zone : float
            The normalized radius of the pupil zone to consider for the analysis. Must be in the range [0, 1].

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
                **filter_none_to_dict(pupil_zone=pupil_zone),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        pupil_zone: float | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        pupil_zone : float
            The normalized radius of the pupil zone to consider for the analysis. Must be in the range [0, 1].

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(pupil_zone=pupil_zone),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)
