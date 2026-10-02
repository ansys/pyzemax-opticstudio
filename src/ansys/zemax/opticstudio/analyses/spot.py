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

"""Spot diagram analysis classes."""

from contextlib import contextmanager
import logging
from typing import Generator, Iterable, Literal, cast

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
    def surf(self, value: Surface | str | int):
        self.settings_view.surf = value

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
        surf: Surface | str | int | None = None,
        field: Field | str | int | Literal["all"] | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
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
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the Spot analysis is to be evaluated.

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

        ray_density : int
            Density / sampling of the ray grid.

            Default: None, such that the current value of this setting is used.

        pattern : {"square", "hexapolar", "dithered"}
            The pattern of rays as they appear in a pupil plane.

            Default: None, such that the current value of this setting is used.

        refer_to : {"chief", "centroid", "middle", "vertex"}
            The reference point for the calculations.

            Default: None, such that the current value of this setting is used.

        use_direction_cosines : bool
            Whether to compute ray direction cosines instead of spatial coordinates.

            Default: None, such that the current value of this setting
            is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value of this setting is used.

        scatter_rays : bool
            Whether rays will be statistically scattered where appropriate.

            Default: None, such that the current value of this setting is used.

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
        surf: Surface | str | int | None = None,
        field: Field | str | int | Literal["all"] | None = None,
        wave: Wavelength | str | int | Literal["all"] | None = None,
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

        surf : :class:`.Surface` | str | int
            Surface at which the Spot analysis is to be evaluated.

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

        ray_density : int
            Density / sampling of the ray grid.

            Default: None, meaning this setting will not be updated.

        pattern : {"square", "hexapolar", "dithered"}
            The pattern of rays as they appear in a pupil plane.

            Default: None, meaning this setting will not be updated.

        refer_to : {"chief", "centroid", "middle", "vertex"}
            The reference point for the calculations.

            Default: None, meaning this setting will not be updated.

        use_direction_cosines : bool
            Whether to compute ray direction cosines instead of spatial coordinates.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        scatter_rays : bool
            Whether rays will be statistically scattered where appropriate.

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
                    ray_density=ray_density,
                    pattern=pattern,
                    refer_to=refer_to,
                    use_direction_cosines=use_direction_cosines,
                    use_pol=use_pol,
                    scatter_rays=scatter_rays,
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
        ray_density: int | None = None,
        pattern: _TY_PATTERN | None = None,
        refer_to: _TY_REFER_TO | None = None,
        use_direction_cosines: bool | None = None,
        use_pol: bool | None = None,
        scatter_rays: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the Spot analysis is to be evaluated.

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

        ray_density : int
            Density / sampling of the ray grid.

            Default: None, meaning this setting will not be updated.

        pattern : {"square", "hexapolar", "dithered"}
            The pattern of rays as they appear in a pupil plane.

            Default: None, meaning this setting will not be updated.

        refer_to : {"chief", "centroid", "middle", "vertex"}
            The reference point for the calculations.

            Default: None, meaning this setting will not be updated.

        use_direction_cosines : bool
            Whether to compute ray direction cosines instead of spatial coordinates.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        scatter_rays : bool
            Whether rays will be statistically scattered where appropriate.

            Default: None, meaning this setting will not be updated.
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
            yield cast(ConfigSettingsView, settings_view)
