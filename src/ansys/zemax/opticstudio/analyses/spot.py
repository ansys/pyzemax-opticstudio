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

"""Spot diagram analysis classes."""

from contextlib import contextmanager
import logging
from typing import Iterable, Literal

import numpy as np

from .. import Unit
from .._setting_info import (
    _FIELD_SETTING_INFO,
    _SURF_SETTING_INFO,
    _WAVE_SETTING_INFO,
    _SettingInfo,
)
from ..enums.analyses import AnalysisType
from ..env import tighten_log_level
from ..results.outputs.analyses.spot import StandardSpotExecMetadata, StandardSpotOutput
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities.misc import filter_none_to_dict, timed_op
from .analysis import Analysis

logger = logging.getLogger(__name__)

_TY_PATTERN = Literal["square", "hexapolar", "dithered"]
_TY_REFER_TO = Literal["chief", "centroid", "middle", "vertex"]


def _validate_ray_density(value, *_):
    value = int(value)
    if value < 3 or value > 200:
        raise ValueError("Expected ray_density to be integer in range [3, 200]")
    return value


def _validate_pattern(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "square":
                return "Square"
            case "hexapolar":
                return "Hexapolar"
            case "dithered":
                return "Dithered"

    raise ValueError(f"Expected pattern to be one of: {_TY_PATTERN.__args__}")


def _convert_pattern(value, *_):
    return value.lower()


def _validate_refer_to(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "chief" | "chiefray":
                return "ChiefRay"
            case "centroid":
                return "Centroid"
            case "middle":
                return "Middle"
            case "vertex":
                return "Vertex"

    raise ValueError(f"Expected refer to to be one of: {_TY_REFER_TO.__args__}")


def _convert_refer_to(value, *_):
    match value:
        case "ChiefRay":
            return "chief"
        case _:
            return value.lower()


class StandardSpotAnalysis(Analysis[StandardSpotOutput]):
    """A sequential standard spot analysis."""

    _setting_metadata = {
        "surf": _SURF_SETTING_INFO,
        "field": _FIELD_SETTING_INFO,
        "wave": _WAVE_SETTING_INFO,
        "ray_density": _SettingInfo("RayDensity", validator=_validate_ray_density),
        "pattern": _SettingInfo("Pattern", validator=_validate_pattern, converter=_convert_pattern),
        "refer_to": _SettingInfo("ReferTo", validator=_validate_refer_to, converter=_convert_refer_to),
        "use_direction_cosines": _SettingInfo("DirectionCosines"),
        "use_pol": _SettingInfo("UsePolarization"),
        "scatter_rays": _SettingInfo("ScatterRays"),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None, **kwargs):
        """Construct the Standard Spot analysis."""
        super().__init__(AnalysisType.StandardSpot, opsys, **kwargs)

    @property
    def surf(self) -> Surface:
        """Surface at which the spot is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | int | str):
        self.settings_view.surf = value

    @property
    def field(self) -> Field:
        """Field used in the calculation."""
        return self.settings_view.field

    @field.setter
    def field(self, value: Field | int | str):
        self.settings_view.field = value

    @property
    def wave(self) -> Wavelength:
        """Wavelength used in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | int | str):
        self.settings_view.wave = value

    @property
    def ray_density(self) -> int:
        """Density / sampling of the ray grid."""
        return self.settings_view.ray_density

    @ray_density.setter
    def ray_density(self, value: int):
        self.settings_view.ray_density = value

    @property
    def pattern(self) -> _TY_PATTERN:
        """The pattern of rays as they appear in a pupil plane."""
        return self.settings_view.pattern

    @pattern.setter
    def pattern(self, value: _TY_PATTERN):
        self.settings_view.pattern = value

    @property
    def refer_to(self) -> _TY_REFER_TO:
        """The reference point for the calculations."""
        return self.settings_view.refer_to

    @refer_to.setter
    def refer_to(self, value: _TY_REFER_TO):
        self.settings_view.refer_to = value

    @property
    def use_pol(self) -> bool:
        """Whether polarization is considered in the calculation."""
        return self.settings_view.use_pol

    @use_pol.setter
    def use_pol(self, value: bool):
        self.settings_view.use_pol = value

    @property
    def use_direction_cosines(self) -> bool:
        """Whether to compute ray direction cosines instead of spatial coordinates."""
        return self.settings_view.use_direction_cosines

    @use_direction_cosines.setter
    def use_direction_cosines(self, value: bool):
        self.settings_view.use_direction_cosines = value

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
        surf: Surface | int | str | None = None,
        field: Field | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        ray_density: int | None = None,
        pattern: _TY_PATTERN | None = None,
        refer_to: _TY_REFER_TO | None = None,
        use_direction_cosines: bool | None = None,
        use_pol: bool | None = None,
        scatter_rays: bool | None = None,
        **_,
    ) -> StandardSpotOutput:
        """Execute the Standard Spot analysis with the specified settings.

        Parameters
        ----------
        surf : :class:`.Surface` | int | str
            Surface at which the spot is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, such that the current value as given by :attr:`.StandardSpotAnalysis.surf` is used.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, such that the current value as given by :attr:`.StandardSpotAnalysis.field` is used.

        wave : :class:`.Wavelength` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, such that the current value as given by :attr:`.StandardSpotAnalysis.wave` is used.

        ray_density : int
            Density / sampling of the ray grid.

            Default: None, such that the current value as given by :attr:`.StandardSpotAnalysis.ray_density` is used.

        pattern : {"square", "hexapolar", "dithered"}
            The pattern of rays as they appear in a pupil plane.

            Default: None, such that the current value as given by :attr:`.StandardSpotAnalysis.pattern` is used.

        refer_to : {"chief", "centroid", "middle", "vertex"}
            The reference point for the calculations.

            Default: None, such that the current value as given by :attr:`.StandardSpotAnalysis.refer_to` is used.

        use_direction_cosines : bool
            Whether to compute ray direction cosines instead of spatial coordinates.

            Default: None, such that the current value as given by :attr:`.StandardSpotAnalysis.use_direction_cosines`
            is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value as given by :attr:`.StandardSpotAnalysis.use_pol` is used.

        scatter_rays : bool
            Whether rays will be statistically scattered where appropriate.

            Default: None, such that the current value as given by :attr:`.StandardSpotAnalysis.scatter_rays` is used.

        Returns
        -------
        out : :class:`.StandardSpotOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                field=field,
                wave=wave,
                ray_density=ray_density,
                pattern=pattern,
                refer_to=refer_to,
                use_direction_cosines=use_direction_cosines,
                use_pol=use_pol,
                scatter_rays=scatter_rays,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]
        stg_field: Field | Literal["all"] = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys = self.opsys.infer_as("seq")
        meta = StandardSpotExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_surf.get_basic_info(),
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
            refer_to=settings_cache["refer_to"],
            used_dir_cosines=settings_cache["use_direction_cosines"],
            used_pol=settings_cache["use_pol"],
            spatial_units=Unit("um"),
            lens_units=opsys.lens_units,
        )

        logger.info(
            "In the underlying ZOS-API, the spot analysis does not directly provide ray data, so a batch ray "
            "trace is being automatically executed in order to pass these data onto the results output object "
            "for user access."
        )

        def _delegate_batch_ray_trace():
            with tighten_log_level("WARNING"):
                stg_ray_density: int = settings_cache["ray_density"]
                stg_pattern: _TY_PATTERN = settings_cache["pattern"]
                match stg_pattern:
                    case "dithered":
                        num_rays = stg_ray_density**2
                        r = np.random.rand(num_rays)
                        theta = 2 * np.pi * np.random.rand(num_rays)
                        px = r * np.cos(theta)
                        py = r * np.sin(theta)
                    case "square":
                        px, py = np.mgrid[-1 : 1 : stg_ray_density * 1j, -1 : 1 : stg_ray_density * 1j]
                        px = px.flatten()
                        py = py.flatten()
                    case "hexapolar":
                        num_rings = stg_ray_density
                        rings = np.arange(1, num_rings + 1)
                        rays_per_ring = 6 * rings
                        radii = rings / num_rings
                        angles = np.concatenate([np.linspace(0, 2 * np.pi, n, endpoint=False) for n in rays_per_ring])
                        repeated_radii = np.repeat(radii, rays_per_ring)
                        px = repeated_radii * np.cos(angles)
                        py = repeated_radii * np.sin(angles)

                return {
                    field_name: opsys.tools.run_batch_ray_trace(
                        pupil=True,
                        polarization=meta.used_pol,
                        wave=stg_wave,
                        field=field_name,
                        end_surf=stg_surf,
                        px=px,
                        py=py,
                    )
                    for field_name in meta.fields
                }

        dur, trace_results = timed_op(_delegate_batch_ray_trace)
        logger.info(f"Finished executing batch ray trace for spot analysis in {dur:.3f~#P}.")
        object.__setattr__(meta, "exec_time", meta.exec_time + dur)

        return StandardSpotOutput(TheResults, meta, batch_trace_results=trace_results, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str | None = None,
        field: Field | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        ray_density: int | None = None,
        pattern: _TY_PATTERN | None = None,
        refer_to: _TY_REFER_TO | None = None,
        use_direction_cosines: bool | None = None,
        use_pol: bool | None = None,
        scatter_rays: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Standard Spot analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the spot is to be evaluated. This can be a :class:`.Surface`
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

        ray_density : int
            Density / sampling of the ray grid.

            Default: None, meaning this setting will not updated.

        pattern : {"square", "hexapolar", "dithered"}
            The pattern of rays as they appear in a pupil plane.

            Default: None, meaning this setting will not updated.

        refer_to : {"chief", "centroid", "middle", "vertex"}
            The reference point for the calculations.

            Default: None, meaning this setting will not updated.

        use_direction_cosines : bool
            Whether to compute ray direction cosines instead of spatial coordinates.

            Default: None, meaning this setting will not updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not updated.

        scatter_rays : bool
            Whether rays will be statistically scattered where appropriate.

            Default: None, meaning this setting will not updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                surf=surf,
                field=field,
                wave=wave,
                ray_density=ray_density,
                pattern=pattern,
                refer_to=refer_to,
                use_direction_cosines=use_direction_cosines,
                use_pol=use_pol,
                scatter_rays=scatter_rays,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str | None = None,
        field: Field | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        ray_density: int | None = None,
        pattern: _TY_PATTERN | None = None,
        refer_to: _TY_REFER_TO | None = None,
        use_direction_cosines: bool | None = None,
        use_pol: bool | None = None,
        scatter_rays: bool | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the spot is to be evaluated. This can be a :class:`.Surface`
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

        ray_density : int
            Density / sampling of the ray grid.

            Default: None, meaning this setting will not updated.

        pattern : {"square", "hexapolar", "dithered"}
            The pattern of rays as they appear in a pupil plane.

            Default: None, meaning this setting will not updated.

        refer_to : {"chief", "centroid", "middle", "vertex"}
            The reference point for the calculations.

            Default: None, meaning this setting will not updated.

        use_direction_cosines : bool
            Whether to compute ray direction cosines instead of spatial coordinates.

            Default: None, meaning this setting will not updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not updated.

        scatter_rays : bool
            Whether rays will be statistically scattered where appropriate.

            Default: None, meaning this setting will not updated.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                surf=surf,
                field=field,
                wave=wave,
                ray_density=ray_density,
                pattern=pattern,
                refer_to=refer_to,
                use_direction_cosines=use_direction_cosines,
                use_pol=use_pol,
                scatter_rays=scatter_rays,
            ),
        ) as settings_view:
            yield settings_view
