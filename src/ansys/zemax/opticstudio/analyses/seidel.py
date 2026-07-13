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

"""Sequential seidel coefficients analyses."""

from contextlib import contextmanager
from typing import Iterable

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
        """Construct the Seidel coefficients analysis."""
        super().__init__(AnalysisType.SeidelCoefficients, opsys, **kwargs)

    @property
    def wave(self) -> Wavelength:
        """Wavelength of the ray to trace."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | int | str):
        self.settings_view.wave = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        wave: Wavelength | int | str | None = None,
        **_,
    ) -> SeidelCoefficientsOutput:
        """Execute the Seidel coefficients analysis with the specified settings.

        Parameters
        ----------
        wave : :class:`.Wavelength` | int | str
            Wavelength to use for the calculation.

            Default: None, such that the current wavelength setting is used.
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
        wave: Wavelength | int | str | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Seidel coefficients analysis settings.

        Parameters
        ----------
        wave : :class:`.Wavelength` | int | str
            Wavelength to use for the calculation.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        out : :class:`.ConfigSettingsView`
            A view of the analysis settings.
        """
        return super().settings(lock, **filter_none_to_dict(wave=wave))

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | int | str | None = None,
        **_,
    ):
        """Temporarily specify / retrieve values for the Seidel coefficients analysis settings.

        Parameters
        ----------
        wave : :class:`.Wavelength` | int | str
            Wavelength to use for the calculation.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        out : :class:`.ConfigSettingsView`
            A view of the analysis settings.
        """
        with super().temp_settings(lock, **filter_none_to_dict(wave=wave)) as settings_view:
            yield settings_view
