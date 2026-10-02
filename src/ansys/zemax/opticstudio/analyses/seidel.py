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

"""Sequential seidel coefficients analyses."""

from contextlib import contextmanager
from typing import Generator, Iterable, cast

from .._setting_info import _WavelengthSettingInfo
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.seidel import SeidelCoefficientsExecMetadata, SeidelCoefficientsOutput
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities.misc import filter_none_to_dict
from .analysis import Analysis


class SeidelCoefficientsAnalysis(Analysis):
    """A representation of a Seidel coefficients analysis from the ZOS-API."""

    _setting_metadata = {
        "wave": _WavelengthSettingInfo("Wavelength", allow_all=False),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Seidel coefficients analysis."""
        super().__init__(AnalysisType.SeidelCoefficients, opsys, **kwargs)

    @property
    def wave(self) -> Wavelength:
        """Wavelength of the ray to trace."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | str | int):
        self.settings_view.wave = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        wave: Wavelength | str | int | None = None,
        **_,
    ) -> SeidelCoefficientsOutput:
        """Execute the Seidel coefficients analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: None, such that the current value of this setting is used.
        """
        TheResults, base_meta = self._base_run(show_progress=show_progress, **filter_none_to_dict(wave=wave))

        settings_cache = self.get_last_settings()
        stg_wave: Wavelength = settings_cache["wave"]
        opsys = self.opsys.infer_as("seq")

        meta = SeidelCoefficientsExecMetadata(
            **base_meta.asdict(),
            wavelength=stg_wave.getdata(),
            stop_surf_number=opsys.stop_surface.number,
            imag_surf_number=opsys.image_surface.number,
            lens_units=opsys.lens_units,
        )
        return SeidelCoefficientsOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | str | int | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Seidel coefficients analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        return cast(ConfigSettingsView, super().settings(lock, **filter_none_to_dict(wave=wave)))

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | str | int | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Temporarily specify / retrieve values for the Seidel coefficients analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:
                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(lock, **filter_none_to_dict(wave=wave)) as settings_view:
            yield cast(ConfigSettingsView, settings_view)
