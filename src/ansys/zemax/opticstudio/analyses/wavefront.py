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

"""Wavefront analysis classes."""

from contextlib import contextmanager
from typing import Iterable, Literal

import numpy as np

from .._setting_info import (
    _SURF_SETTING_INFO,
    _FieldSettingInfo,
    _SettingInfo,
    _WavelengthSettingInfo,
)
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.wavefront import WavefrontMapExecMetadata, WavefrontMapOutput
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities.misc import filter_none_to_dict
from .analysis import Analysis

_TY_POLARIZATION = Literal["ex", "ey", "ez"]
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


def _validate_polarization(value, *_):
    if not value:
        return "None"

    if isinstance(value, str):
        match value.casefold():
            case "ex":
                return "Ex"
            case "ey":
                return "Ey"
            case "ez":
                return "Ez"

    raise ValueError(f"Expected polarization to be None or one of: {_TY_POLARIZATION.__args__}")


def _convert_polarization(value, *_):
    match value:
        case "None":
            return None
        case "Ex":
            return "ex"
        case "Ey":
            return "ey"
        case "Ez":
            return "ez"


def _validate_subaper_xy(value, *_):
    value = float(value)
    if value < -1 or value > 1:
        raise ValueError("Sub-aperture x, y values must be in [-1, 1].")

    return value


def _validate_subaper_r(value, *_):
    value = float(value)
    if value < 0 or value > 1:
        raise ValueError("Sub-aperture radius value must be in [0, 1].")

    return value


class WavefrontMapAnalysis(Analysis[WavefrontMapOutput]):
    """A sequential mode wavefront error map analysis."""

    _setting_metadata = {
        "surf": _SURF_SETTING_INFO,
        "field": _FieldSettingInfo("Field", allow_all=False),
        "wave": _WavelengthSettingInfo("Wavelength", allow_all=False),
        "sampling": _SettingInfo("Sampling", validator=_validate_sampling, converter=_convert_sampling),
        "polarization": _SettingInfo("Polarization", validator=_validate_polarization, converter=_convert_polarization),
        "ref_to_primary": _SettingInfo("ReferenceToPrimary"),
        "use_exit_pupil": _SettingInfo("UseExitPupil"),
        "remove_tilt": _SettingInfo("RemoveTilt"),
        "subaper_x": _SettingInfo("Subaperture_X", validator=_validate_subaper_xy),
        "subaper_y": _SettingInfo("Subaperture_Y", validator=_validate_subaper_xy),
        "subaper_r": _SettingInfo("Subaperture_R", validator=_validate_subaper_r),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None, **kwargs):
        """Construct the wavefront map analysis."""
        super().__init__(AnalysisType.WavefrontMap, opsys, **kwargs)

    @property
    def surf(self) -> Surface:
        """Surface at which the wavefront is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | int | str):
        self.settings_view.surf = value

    @property
    def field(self) -> Field:
        """Field used in the calculation."""
        return self.settings_view.field

    @field.setter
    def field(self, value: Wavelength | int | str):
        self.settings_view.field = value

    @property
    def wave(self) -> Wavelength:
        """Wavelength used in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | int | str):
        self.settings_view.wave = value

    @property
    def sampling(self) -> _TY_SAMPLING:
        """Resolution of ray grid used to sample the pupil."""
        return self.settings_view.sampling

    @sampling.setter
    def sampling(self, value: _TY_SAMPLING):
        self.settings_view.sampling = value

    @property
    def polarization(self) -> _TY_POLARIZATION | None:
        r"""Type of polarization to consider in the calculations.

        If `None`, then polarization is ignored.

        If any of "ex", "ey" or "ez" are selected, then the phase due to polarization
        effects for the specific electric field component is added to the optical path
        difference.

        .. note::

            If the polarization phase exceeds one wave, the wavefront map may display
            abrupt changes of :math:`2\pi` because no phase "unwrapping" is performed.
        """
        return self.settings_view.polarization

    @polarization.setter
    def polarization(self, value: _TY_POLARIZATION | None):
        self.settings_view.polarization = value

    @property
    def ref_to_primary(self) -> bool:
        """Whether to use the primary wavelength reference sphere.

        If false, the wavefront aberration is referenced to the sphere for the wavelength
        being used (i.e., :attr:`.WavefrontMapAnalysis.wave`).

        Otherwise, the primary wavelength reference sphere will be used instead.
        """
        return self.settings_view.ref_to_primary

    @ref_to_primary.setter
    def ref_to_primary(self, value: bool):
        self.settings_view.ref_to_primary = value

    @property
    def use_exit_pupil(self) -> bool:
        """Whether to distort the shape of the pupil to show approximate shape of exit pupil."""
        return self.settings_view.use_exit_pupil

    @use_exit_pupil.setter
    def use_exit_pupil(self, value: bool):
        self.settings_view.use_exit_pupil = value

    @property
    def remove_tilt(self) -> bool:
        """Whether to remove linear x and y tilt from the data."""
        return self.settings_view.remove_tilt

    @remove_tilt.setter
    def remove_tilt(self, value: bool):
        self.settings_view.remove_tilt = value

    @property
    def subaper_x(self) -> float:
        """The x value of a possible sub-aperture origin."""
        return self.settings_view.subaper_x

    @subaper_x.setter
    def subaper_x(self, value: float):
        self.settings_view.subaper_x = value

    @property
    def subaper_y(self) -> float:
        """The y value of a possible sub-aperture origin."""
        return self.settings_view.subaper_y

    @subaper_y.setter
    def subaper_y(self, value: float):
        self.settings_view.subaper_y = value

    @property
    def subaper_r(self) -> float:
        """The normalized radius of a possible sub-aperture origin."""
        return self.settings_view.subaper_r

    @subaper_r.setter
    def subaper_r(self, value: float):
        self.settings_view.subaper_r = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str | None = None,
        field: Field | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        sampling: _TY_SAMPLING | None = None,
        polarization: _TY_POLARIZATION | None = None,
        ref_to_primary: bool | None = None,
        use_exit_pupil: bool | None = None,
        remove_tilt: bool | None = None,
        subaper_x: float | None = None,
        subaper_y: float | None = None,
        subaper_r: float | None = None,
        **_,
    ) -> WavefrontMapOutput:
        """Execute the Wavefront Map analysis with the specified settings.

        Parameters
        ----------
        surf : :class:`.Surface` | int | str
            Surface at which the PSF is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, such that the current value as given by :attr:`.WavefrontMapAnalysis.surf` is used.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, such that the current value as given by :attr:`.WavefrontMapAnalysis.field` is used.

        wave : :class:`.Wavelength` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, such that the current value as given by :attr:`.WavefrontMapAnalysis.wave` is used.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value as given by :attr:`.WavefrontMapAnalysis.sampling` is used.

        polarization : {"ex", "ey", "ez"}
            Type of polarization to consider in the calculations.

            Default: None, such that the current value as given by :attr:`.WavefrontMapAnalysis.polarization` is used.

        ref_to_primary : bool
            Whether to use the primary wavelength reference sphere.

            Default: None, such that the current value as given by :attr:`.WavefrontMapAnalysis.ref_to_primary` is used.

        use_exit_pupil : bool
            Whether to distort the shape of the pupil to show approximate shape of exit pupil.

            Default: None, such that the current value as given by :attr:`.WavefrontMapAnalysis.use_exit_pupil` is used.

        remove_tilt : bool
            Whether to remove linear x and y tilt from the data.

            Default: None, such that the current value as given by :attr:`.WavefrontMapAnalysis.remove_tilt` is used.

        subaper_x : float
            The x value of a sub-aperture origin.

            Default: None, such that the current value as given by :attr:`.WavefrontMapAnalysis.subaper_x` is used.

        subaper_y : float
            The y value of a sub-aperture origin.

            Default: None, such that the current value as given by :attr:`.WavefrontMapAnalysis.subaper_y` is used.

        subaper_r : float
            The normalized radius value of a sub-aperture origin.

            Default: None, such that the current value as given by :attr:`.WavefrontMapAnalysis.subaper_r` is used.

        Returns
        -------
        out : :class:`.WavefrontMapOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                field=field,
                wave=wave,
                sampling=sampling,
                polarization=polarization,
                ref_to_primary=ref_to_primary,
                use_exit_pupil=use_exit_pupil,
                remove_tilt=remove_tilt,
                subaper_x=subaper_x,
                subaper_y=subaper_y,
                subaper_r=subaper_r,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]
        stg_field: Field = settings_cache["field"]
        stg_wave: Wavelength = settings_cache["wave"]

        ref_wave = self.opsys.primary_wavelength if settings_cache["ref_to_primary"] else stg_wave

        stg_sx: float = settings_cache["subaper_x"]
        stg_sy: float = settings_cache["subaper_y"]
        stg_sr: float = settings_cache["subaper_r"]

        meta = WavefrontMapExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_surf.get_basic_info(),
            field={stg_field.name: stg_field.getdata()},
            wave={stg_wave.name: stg_wave.getdata()},
            polarization=settings_cache["polarization"],
            ref_wave={ref_wave.name: ref_wave.getdata()},
            used_exit_pupil=settings_cache["use_exit_pupil"],
            removed_tilt=settings_cache["remove_tilt"],
            subaper_xyr=np.array([stg_sx, stg_sy, stg_sr]),
        )
        return WavefrontMapOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str | None = None,
        field: Field | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        sampling: _TY_SAMPLING | None = None,
        polarization: _TY_POLARIZATION | None = None,
        ref_to_primary: bool | None = None,
        use_exit_pupil: bool | None = None,
        remove_tilt: bool | None = None,
        subaper_x: float | None = None,
        subaper_y: float | None = None,
        subaper_r: float | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Wavefront Map analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the PSF is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, meaning this setting will not updated.

        wave : :class:`.Wavelength` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, meaning this setting will not updated.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not updated.

        polarization : {"ex", "ey", "ez"}
            Type of polarization to consider in the calculations.

            Default: None, meaning this setting will not updated.

        ref_to_primary : bool
            Whether to use the primary wavelength reference sphere.

            Default: None, meaning this setting will not updated.

        use_exit_pupil : bool
            Whether to distort the shape of the pupil to show approximate shape of exit pupil.

            Default: None, meaning this setting will not updated.

        remove_tilt : bool
            Whether to remove linear x and y tilt from the data.

            Default: None, meaning this setting will not updated.

        subaper_x : float
            The x value of a sub-aperture origin.

            Default: None, meaning this setting will not updated.

        subaper_y : float
            The y value of a sub-aperture origin.

            Default: None, meaning this setting will not updated.

        subaper_r : float
            The normalized radius value of a sub-aperture origin.

            Default: None, meaning this setting will not updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock,
            **filter_none_to_dict(
                surf=surf,
                field=field,
                wave=wave,
                sampling=sampling,
                polarization=polarization,
                ref_to_primary=ref_to_primary,
                use_exit_pupil=use_exit_pupil,
                remove_tilt=remove_tilt,
                subaper_x=subaper_x,
                subaper_y=subaper_y,
                subaper_r=subaper_r,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str | None = None,
        field: Field | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        sampling: _TY_SAMPLING | None = None,
        polarization: _TY_POLARIZATION | None = None,
        ref_to_primary: bool | None = None,
        use_exit_pupil: bool | None = None,
        remove_tilt: bool | None = None,
        subaper_x: float | None = None,
        subaper_y: float | None = None,
        subaper_r: float | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the PSF is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, meaning this setting will not updated.

        wave : :class:`.Wavelength` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, meaning this setting will not updated.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not updated.

        polarization : {"ex", "ey", "ez"}
            Type of polarization to consider in the calculations.

            Default: None, meaning this setting will not updated.

        ref_to_primary : bool
            Whether to use the primary wavelength reference sphere.

            Default: None, meaning this setting will not updated.

        use_exit_pupil : bool
            Whether to distort the shape of the pupil to show approximate shape of exit pupil.

            Default: None, meaning this setting will not updated.

        remove_tilt : bool
            Whether to remove linear x and y tilt from the data.

            Default: None, meaning this setting will not updated.

        subaper_x : float
            The x value of a sub-aperture origin.

            Default: None, meaning this setting will not updated.

        subaper_y : float
            The y value of a sub-aperture origin.

            Default: None, meaning this setting will not updated.

        subaper_r : float
            The normalized radius value of a sub-aperture origin.

            Default: None, meaning this setting will not updated.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(
                surf=surf,
                field=field,
                wave=wave,
                sampling=sampling,
                polarization=polarization,
                ref_to_primary=ref_to_primary,
                use_exit_pupil=use_exit_pupil,
                remove_tilt=remove_tilt,
                subaper_x=subaper_x,
                subaper_y=subaper_y,
                subaper_r=subaper_r,
            ),
        ) as settings_view:
            yield settings_view
