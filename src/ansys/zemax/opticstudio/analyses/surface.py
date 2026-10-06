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

"""Surface analysis classes."""

from contextlib import contextmanager
from typing import Generator, Iterable, Literal, cast

from .._setting_info import _SURF_SETTING_INFO, _SettingInfo
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.surface import (
    SurfaceCurvatureCrossExecMetadata,
    SurfaceCurvatureCrossOutput,
    SurfaceCurvatureExecMetadata,
    SurfaceCurvatureOutput,
    SurfacePhaseCrossExecMetadata,
    SurfacePhaseCrossOutput,
    SurfacePhaseExecMetadata,
    SurfacePhaseOutput,
    SurfacePhaseSlopeCrossExecMetadata,
    SurfacePhaseSlopeCrossOutput,
    SurfacePhaseSlopeExecMetadata,
    SurfacePhaseSlopeOutput,
    SurfaceSagCrossExecMetadata,
    SurfaceSagCrossOutput,
    SurfaceSagExecMetadata,
    SurfaceSagOutput,
    SurfaceSlopeCrossExecMetadata,
    SurfaceSlopeCrossOutput,
    SurfaceSlopeExecMetadata,
    SurfaceSlopeOutput,
)
from ..surfaces import Surface
from ..task import ConfigSettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import filter_none_to_dict
from ..utilities.units import to_quantity
from .analysis import Analysis, T_Out

_TY_SAMPLING = Literal[
    "33x33",
    "65x65",
    "129x129",
    "257x257",
    "513x513",
    "1025x1025",
    "2049x2049",
    "4097x4097",
    "8193x8193",
    "16385x16385",
]

_TY_CROSS_SAMPLING = Literal[
    "33",
    "65",
    "129",
    "257",
    "513",
    "1025",
    "2049",
    "4097",
    "8193",
    "16385",
]


def _validate_sampling(value, *_):
    if value not in _TY_SAMPLING.__args__:
        raise ValueError(f"Expected sampling to be one of: {_TY_SAMPLING.__args__}")
    return f"S_{value}"


def _validate_sampling_cross(value, *_):
    if value not in _TY_CROSS_SAMPLING.__args__:
        raise ValueError(f"Expected sampling to be one of: {_TY_CROSS_SAMPLING.__args__}")
    return f"S_{value}"


def _convert_sampling(value: str, *_):
    return value.removeprefix("S_")


_TY_REMOVE_OPITONS = Literal[
    "none",
    "radius",
    "bfs",
    "base_sag",
    "composite_sag",
]

_TY_BFS_OPTIONS = Literal[
    "minimum_volume",
    "minimum_rms",
    "minimum_rms_with_offset",
]

_TY_DATA = Literal[
    "tangential",
    "sagittal",
    "x",
    "y",
    "modulus",
]


def _validate_remove_option(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "none":
                return "None"
            case "radius" | "base_radius" | "base_roc":
                return "BaseROC"
            case "bfs" | "best_fit_sphere":
                return "BestFitSphere"
            case "base_sag":
                return "BaseSag"
            case "composite_sag":
                return "CompositeSag"

    raise ValueError(f"Expected data_type to be one of: {_TY_REMOVE_OPITONS.__args__}")


def _convert_remove_option(value, *_):
    match value:
        case "None":
            return "none"
        case "BaseROC":
            return "radius"
        case "BestFitSphere":
            return "bfs"
        case "BaseSag":
            return "base_sag"
        case "CompositeSag":
            return "composite_sag"


def _validate_bfs(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "vol" | "volume" | "min_volume" | "min_vol" | "minimum_volume":
                return "MinimumVolume"
            case "rms" | "min_rms" | "minimum_rms":
                return "MinimumRMS"
            case "rms_offset" | "min_rms_with_offset" | "minimum_rms_with_offset":
                return "MinimumRMSWithOffset"

    raise ValueError(f"Expected data_type to be one of: {_TY_BFS_OPTIONS.__args__}")


def _convert_bfs(value, *_):
    match value:
        case "MinimumVolume":
            return "minimum_volume"
        case "MinimumRMS":
            return "minimum_rms"
        case "MinimumRMSWithOffset":
            return "minimum_rms_with_offset"


def _validate_sag_slope_type(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "tan" | "tangential" | "tangential_slope":
                return "TangentialSlope"
            case "sag" | "sagittal" | "sagittal_slope":
                return "SagittalSlope"
            case "x" | "x_slope":
                return "XSlope"
            case "y" | "y_slope":
                return "YSlope"
            case "mod" | "modulus" | "slope_modulus":
                return "SlopeModulus"

    raise ValueError(f"Expected data_type to be one of: {_TY_DATA.__args__}")


def _convert_sag_slope_type(value, *_):
    match value:
        case "TangentialSlope":
            return "tangential"
        case "SagittalSlope":
            return "sagittal"
        case "XSlope":
            return "x"
        case "YSlope":
            return "y"
        case "SlopeModulus":
            return "modulus"


def _validate_sag_curvature_type(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "tan" | "tangential" | "tangential_curvature":
                return "TangentialCurvature"
            case "sag" | "sagittal" | "sagittal_curvature":
                return "SagittalCurvature"
            case "x" | "x_curvature":
                return "X_Curvature"
            case "y" | "y_curvature":
                return "Y_Curvature"
            case "mod" | "modulus" | "curvature_modulus":
                return "CurvatureModulus"

    raise ValueError(f"Expected data_type to be one of: {_TY_DATA.__args__}")


def _convert_sag_curvature_type(value, *_):
    match value:
        case "TangentialCurvature":
            return "tangential"
        case "SagittalCurvature":
            return "sagittal"
        case "X_Curvature":
            return "x"
        case "Y_Curvature":
            return "y"
        case "CurvatureModulus":
            return "modulus"


def _validate_phase_slope_type(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "tan" | "tangential" | "phase_slope_tangential":
                return "PhaseSlopeTangential"
            case "sag" | "sagittal" | "phase_slope_sagittal":
                return "PhaseSlopeSagittal"
            case "x" | "phase_slope_x":
                return "PhaseSlopeX"
            case "y" | "phase_slope_y":
                return "PhaseSlopeY"
            case "mod" | "modulus" | "phase_slope_modulus":
                return "PhaseSlopeModulus"

    raise ValueError(f"Expected data_type to be one of: {_TY_DATA.__args__}")


def _convert_phase_slope_type(value, *_):
    match value:
        case "PhaseSlopeTangential":
            return "tangential"
        case "PhaseSlopeSagittal":
            return "sagittal"
        case "PhaseSlopeX":
            return "x"
        case "PhaseSlopeY":
            return "y"
        case "PhaseSlopeModulus":
            return "modulus"


def _validate_angle(value, *_):
    value = to_quantity(value, "deg").m
    return value


def _convert_angle(value, *_):
    return to_quantity(value, "deg")


class BaseSurfaceAnalysis(Analysis[T_Out]):
    """Base class of surface-related analysis."""

    _setting_metadata = {
        "surf": _SURF_SETTING_INFO,
        "sampling": _SettingInfo("Sampling", validator=_validate_sampling, converter=_convert_sampling),
    }

    @property
    def surf(self) -> Surface:
        """Which surface is evaluated."""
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


class BaseSurfaceCrossAnalysis(Analysis[T_Out]):
    """Base class of surface-cross-related analysis."""

    _setting_metadata = {
        "surf": _SURF_SETTING_INFO,
        "sampling": _SettingInfo("Sampling", validator=_validate_sampling_cross, converter=_convert_sampling),
        "angle": _SettingInfo("Angle", validator=_validate_angle, converter=_convert_angle),
    }

    @property
    def surf(self) -> Surface:
        """Which surface is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | str | int):
        self.settings_view.surf = value

    @property
    def sampling(self) -> _TY_CROSS_SAMPLING:
        """Resolution of ray grid used to sample the pupil."""
        return self.settings_view.sampling

    @sampling.setter
    def sampling(self, value: _TY_CROSS_SAMPLING):
        self.settings_view.sampling = value

    @property
    def angle(self) -> RealQuantityTy:
        """Orientation angle in degrees relative to the local x axis for the cross section."""
        return self.settings_view.angle

    @angle.setter
    def angle(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.angle = value


class BaseSurfaceSagAnalysis(Analysis[T_Out]):
    """Base class for Surface Sag analysis types."""

    _setting_metadata = {
        "remove_option": _SettingInfo(
            "RemoveOption", validator=_validate_remove_option, converter=_convert_remove_option
        ),
        "criterion": _SettingInfo("BestFitSphereOption", validator=_validate_bfs, converter=_convert_bfs),
        "consider_off_axis_aperture": _SettingInfo("ConsiderOffAxisAperture"),
        "reversed": _SettingInfo("ReverseDirection"),
    }

    _only_enabled_for = "seq"

    @property
    def remove_option(self) -> str:
        """Which remove option is used."""
        return self.settings_view.remove_option

    @remove_option.setter
    def remove_option(self, value: Literal["none", "radius", "bfs", "base_sag", "composite_sag"]):
        self.settings_view.remove_option = value

    @property
    def criterion(self) -> str:
        """Which best fit sphere option is used."""
        return self.settings_view.criterion

    @criterion.setter
    def criterion(self, value: Literal["min_volume", "rms", "rms_offset"]):
        self.settings_view.criterion = value

    @property
    def consider_off_axis_aperture(self) -> bool:
        """Whether to consider the off-axis aperture."""
        return self.settings_view.consider_off_axis_aperture

    @consider_off_axis_aperture.setter
    def consider_off_axis_aperture(self, value: bool):
        self.settings_view.consider_off_axis_aperture = value

    @property
    def reversed(self) -> bool:
        """Which direction when trying to remove minimum best fit sphere sag, and the criterion is 'Minimum value'."""
        return self.settings_view.reversed

    @reversed.setter
    def reversed(self, value: bool):
        self.settings_view.reversed = value


class BaseSurfacePhaseAnalysis(Analysis[T_Out]):
    """Base class for Surface Phase analysis types."""

    _setting_metadata = {
        "remove_piston": _SettingInfo("RemovePiston"),
        "remove_tilt_x": _SettingInfo("RemoveTiltX"),
        "remove_tilt_y": _SettingInfo("RemoveTiltY"),
        "remove_power": _SettingInfo("RemovePower"),
    }

    _only_enabled_for = "seq"

    @property
    def remove_piston(self) -> bool:
        """Whether to remove piston from the data."""
        return self.settings_view.remove_piston

    @remove_piston.setter
    def remove_piston(self, value: bool):
        self.settings_view.remove_piston = value

    @property
    def remove_tilt_x(self) -> bool:
        """Whether to remove tilt x from the data."""
        return self.settings_view.remove_tilt_x

    @remove_tilt_x.setter
    def remove_tilt_x(self, value: bool):
        self.settings_view.remove_tilt_x = value

    @property
    def remove_tilt_y(self) -> bool:
        """Whether to remove tilt x from the data."""
        return self.settings_view.remove_tilt_y

    @remove_tilt_y.setter
    def remove_tilt_y(self, value: bool):
        self.settings_view.remove_tilt_y = value

    @property
    def remove_power(self) -> bool:
        """Whether to remove power from the data."""
        return self.settings_view.remove_power

    @remove_power.setter
    def remove_power(self, value: bool):
        self.settings_view.remove_power = value


##### Surface Sag #####


class SurfaceSagAnalysis(BaseSurfaceAnalysis[SurfaceSagOutput], BaseSurfaceSagAnalysis[SurfaceSagOutput]):
    """A sequential mode surface sag map analysis."""

    _setting_metadata = {
        **BaseSurfaceAnalysis._setting_metadata,
        **BaseSurfaceSagAnalysis._setting_metadata,
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Surface Sag analysis."""
        super().__init__(AnalysisType.SurfaceSag, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> SurfaceSagOutput:
        """Execute the Surface Sag analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, such that the current value of this setting is used.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, such that the current value of this setting is used.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, such that the current value of this setting is used.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.SurfaceSagOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                sampling=sampling,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]

        meta = SurfaceSagExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_surf.get_basic_info(),
            remove_option=settings_cache["remove_option"],
            criterion=settings_cache["criterion"],
            consider_off_axis_aperture=settings_cache["consider_off_axis_aperture"],
            reversed=settings_cache["reversed"],
            lens_units=self.opsys.lens_units,
        )

        return SurfaceSagOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Surface Sag analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, meaning this setting will not be updated.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, meaning this setting will not be updated.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, meaning this setting will not be updated.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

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
                    sampling=sampling,
                    remove_option=remove_option,
                    criterion=criterion,
                    consider_off_axis_aperture=consider_off_axis_aperture,
                    reversed=reversed,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, meaning this setting will not be updated.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, meaning this setting will not be updated.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, meaning this setting will not be updated.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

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
                sampling=sampling,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### Surface Sag Cross #####


class SurfaceSagCrossAnalysis(
    BaseSurfaceCrossAnalysis[SurfaceSagCrossOutput], BaseSurfaceSagAnalysis[SurfaceSagCrossOutput]
):
    """A sequential mode surface sag map analysis."""

    _setting_metadata = {
        **BaseSurfaceCrossAnalysis._setting_metadata,
        **BaseSurfaceSagAnalysis._setting_metadata,
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Surface Sag Cross analysis."""
        super().__init__(AnalysisType.SurfaceSagCross, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_CROSS_SAMPLING | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> SurfaceSagCrossOutput:
        """Execute the Surface Sag Cross analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        sampling : {"33", "65", "129","257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None, such that the current value of this setting is used.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, such that the current value of this setting is used.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, such that the current value of this setting is used.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, such that the current value of this setting is used.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.SurfaceSagCrossOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                sampling=sampling,
                angle=angle,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]

        meta = SurfaceSagCrossExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_surf.get_basic_info(),
            angle=settings_cache["angle"],
            remove_option=settings_cache["remove_option"],
            criterion=settings_cache["criterion"],
            consider_off_axis_aperture=settings_cache["consider_off_axis_aperture"],
            reversed=settings_cache["reversed"],
            lens_units=self.opsys.lens_units,
        )

        return SurfaceSagCrossOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_CROSS_SAMPLING | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Surface Sag analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33", "65", "129","257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None, meaning this setting will not be updated.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, meaning this setting will not be updated.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, meaning this setting will not be updated.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, meaning this setting will not be updated.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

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
                    sampling=sampling,
                    angle=angle,
                    remove_option=remove_option,
                    criterion=criterion,
                    consider_off_axis_aperture=consider_off_axis_aperture,
                    reversed=reversed,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_CROSS_SAMPLING | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33", "65", "129","257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None, meaning this setting will not be updated.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, meaning this setting will not be updated.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, meaning this setting will not be updated.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, meaning this setting will not be updated.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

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
                sampling=sampling,
                angle=angle,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### Surface Slope #####


class SurfaceSlopeAnalysis(BaseSurfaceAnalysis[SurfaceSlopeOutput], BaseSurfaceSagAnalysis[SurfaceSlopeOutput]):
    """A sequential mode surface slope map analysis."""

    _setting_metadata = {
        **BaseSurfaceAnalysis._setting_metadata,
        **BaseSurfaceSagAnalysis._setting_metadata,
        "data": _SettingInfo("Data", validator=_validate_sag_slope_type, converter=_convert_sag_slope_type),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Surface Slope analysis."""
        super().__init__(AnalysisType.SurfaceSlope, opsys, **kwargs)

    @property
    def data(self) -> _TY_DATA:
        """Data option used for surface slope analysis."""
        return self.settings_view.data

    @data.setter
    def data(self, value: _TY_DATA):
        self.settings_view.data = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        data: _TY_DATA | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> SurfaceSlopeOutput:
        """Execute the Surface Slope analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface slope is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the slope vector.

            Default: None, such that the current value of this setting is used.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, such that the current value of this setting is used.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, such that the current value of this setting is used.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, such that the current value of this setting is used.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.SurfaceSlopeOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                sampling=sampling,
                data=data,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]

        meta = SurfaceSlopeExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_surf.get_basic_info(),
            data=settings_cache["data"],
            remove_option=settings_cache["remove_option"],
            criterion=settings_cache["criterion"],
            consider_off_axis_aperture=settings_cache["consider_off_axis_aperture"],
            reversed=settings_cache["reversed"],
            lens_units=self.opsys.lens_units,
        )

        return SurfaceSlopeOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        data: _TY_DATA | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Surface Slope analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface slope is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the slope vector.

            Default: None, meaning this setting will not be updated.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, meaning this setting will not be updated.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, meaning this setting will not be updated.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, meaning this setting will not be updated.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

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
                    sampling=sampling,
                    data=data,
                    remove_option=remove_option,
                    criterion=criterion,
                    consider_off_axis_aperture=consider_off_axis_aperture,
                    reversed=reversed,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        data: _TY_DATA | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface slope is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the slope vector.

            Default: None, meaning this setting will not be updated.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, meaning this setting will not be updated.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, meaning this setting will not be updated.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, meaning this setting will not be updated.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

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
                sampling=sampling,
                data=data,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### Surface Slope Cross #####
class SurfaceSlopeCrossAnalysis(
    BaseSurfaceCrossAnalysis[SurfaceSlopeCrossOutput], BaseSurfaceSagAnalysis[SurfaceSlopeCrossOutput]
):
    """A sequential mode surface slope cross analysis."""

    _setting_metadata = {
        **BaseSurfaceCrossAnalysis._setting_metadata,
        **BaseSurfaceSagAnalysis._setting_metadata,
        "data": _SettingInfo("Data", validator=_validate_sag_slope_type, converter=_convert_sag_slope_type),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Surface Slope analysis."""
        super().__init__(AnalysisType.SurfaceSlopeCross, opsys, **kwargs)

    @property
    def data(self) -> _TY_DATA:
        """Data option used for surface slope cross analysis."""
        return self.settings_view.data

    @data.setter
    def data(self, value: _TY_DATA):
        self.settings_view.data = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_CROSS_SAMPLING | None = None,
        data: _TY_DATA | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> SurfaceSlopeCrossOutput:
        """Execute the Surface Slope Cross analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface slope is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        sampling : {"33", "65", "129","257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the slope vector.

            Default: None, such that the current value of this setting is used.

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None, such that the current value of this setting is used.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, such that the current value of this setting is used.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, such that the current value of this setting is used.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, such that the current value of this setting is used.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.SurfaceSlopeCrossOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                sampling=sampling,
                data=data,
                angle=angle,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]

        meta = SurfaceSlopeCrossExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_surf.get_basic_info(),
            data=settings_cache["data"],
            angle=settings_cache["angle"],
            remove_option=settings_cache["remove_option"],
            criterion=settings_cache["criterion"],
            consider_off_axis_aperture=settings_cache["consider_off_axis_aperture"],
            reversed=settings_cache["reversed"],
            lens_units=self.opsys.lens_units,
        )

        return SurfaceSlopeCrossOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_CROSS_SAMPLING | None = None,
        data: _TY_DATA | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Surface Slope Cross analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface slope is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33", "65", "129","257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the slope vector.

            Default: None, meaning this setting will not be updated.

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None, meaning this setting will not be updated.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, meaning this setting will not be updated.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, meaning this setting will not be updated.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, meaning this setting will not be updated.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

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
                    sampling=sampling,
                    data=data,
                    angle=angle,
                    remove_option=remove_option,
                    criterion=criterion,
                    consider_off_axis_aperture=consider_off_axis_aperture,
                    reversed=reversed,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_CROSS_SAMPLING | None = None,
        data: _TY_DATA | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface slope is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33", "65", "129","257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the slope vector.

            Default: None, meaning this setting will not be updated.

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None, meaning this setting will not be updated.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, meaning this setting will not be updated.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, meaning this setting will not be updated.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, meaning this setting will not be updated.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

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
                sampling=sampling,
                data=data,
                angle=angle,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### Surface Curvature #####


class SurfaceCurvatureAnalysis(
    BaseSurfaceAnalysis[SurfaceCurvatureOutput], BaseSurfaceSagAnalysis[SurfaceCurvatureOutput]
):
    """A sequential mode surface curvature map analysis."""

    _setting_metadata = {
        **BaseSurfaceAnalysis._setting_metadata,
        **BaseSurfaceSagAnalysis._setting_metadata,
        "data": _SettingInfo("Data", validator=_validate_sag_curvature_type, converter=_convert_sag_curvature_type),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Surface Curvature analysis."""
        super().__init__(AnalysisType.SurfaceCurvature, opsys, **kwargs)

    @property
    def data(self) -> _TY_DATA:
        """Data option used for surface curvature analysis."""
        return self.settings_view.data

    @data.setter
    def data(self, value: _TY_DATA):
        self.settings_view.data = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        data: _TY_DATA | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> SurfaceCurvatureOutput:
        """Execute the Surface Curvature analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface curvature is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the curvature vector.

            Default: None, such that the current value of this setting is used.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, such that the current value of this setting is used.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, such that the current value of this setting is used.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, such that the current value of this setting is used.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.SurfaceCurvatureOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                sampling=sampling,
                data=data,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]

        meta = SurfaceCurvatureExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_surf.get_basic_info(),
            data=settings_cache["data"],
            remove_option=settings_cache["remove_option"],
            criterion=settings_cache["criterion"],
            consider_off_axis_aperture=settings_cache["consider_off_axis_aperture"],
            reversed=settings_cache["reversed"],
            lens_units=self.opsys.lens_units,
        )

        return SurfaceCurvatureOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        data: _TY_DATA | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Surface Curvature analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface curvature is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the curvature vector.

            Default: None, meaning this setting will not be updated.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, meaning this setting will not be updated.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, meaning this setting will not be updated.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, meaning this setting will not be updated.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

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
                    sampling=sampling,
                    data=data,
                    remove_option=remove_option,
                    criterion=criterion,
                    consider_off_axis_aperture=consider_off_axis_aperture,
                    reversed=reversed,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        data: _TY_DATA | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface curvature is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the curvature vector.

            Default: None, meaning this setting will not be updated.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, meaning this setting will not be updated.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, meaning this setting will not be updated.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, meaning this setting will not be updated.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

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
                sampling=sampling,
                data=data,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### Surface Curvature Cross #####


class SurfaceCurvatureCrossAnalysis(
    BaseSurfaceCrossAnalysis[SurfaceCurvatureCrossOutput], BaseSurfaceSagAnalysis[SurfaceCurvatureCrossOutput]
):
    """A sequential mode surface curvature cross analysis."""

    _setting_metadata = {
        **BaseSurfaceCrossAnalysis._setting_metadata,
        **BaseSurfaceSagAnalysis._setting_metadata,
        "data": _SettingInfo("Data", validator=_validate_sag_curvature_type, converter=_convert_sag_curvature_type),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Surface Curvature Cross analysis."""
        super().__init__(AnalysisType.SurfaceCurvatureCross, opsys, **kwargs)

    @property
    def data(self) -> _TY_DATA:
        """Data option used for surface curvature cross analysis."""
        return self.settings_view.data

    @data.setter
    def data(self, value: _TY_DATA):
        self.settings_view.data = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_CROSS_SAMPLING | None = None,
        data: _TY_DATA | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> SurfaceCurvatureCrossOutput:
        """Execute the Surface Curvature Cross analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface curvature is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        sampling : {"33", "65", "129","257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the curvature vector.

            Default: None, such that the current value of this setting is used.

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None, such that the current value of this setting is used.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, such that the current value of this setting is used.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, such that the current value of this setting is used.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, such that the current value of this setting is used.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.SurfaceCurvatureCrossOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                sampling=sampling,
                data=data,
                angle=angle,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]

        meta = SurfaceCurvatureCrossExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_surf.get_basic_info(),
            data=settings_cache["data"],
            angle=settings_cache["angle"],
            remove_option=settings_cache["remove_option"],
            criterion=settings_cache["criterion"],
            consider_off_axis_aperture=settings_cache["consider_off_axis_aperture"],
            reversed=settings_cache["reversed"],
            lens_units=self.opsys.lens_units,
        )

        return SurfaceCurvatureCrossOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_CROSS_SAMPLING | None = None,
        data: _TY_DATA | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Surface Curvature Cross analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface curvature is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33", "65", "129","257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the curvature vector.

            Default: None, meaning this setting will not be updated.

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None, meaning this setting will not be updated.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, meaning this setting will not be updated.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, meaning this setting will not be updated.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, meaning this setting will not be updated.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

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
                    sampling=sampling,
                    data=data,
                    angle=angle,
                    remove_option=remove_option,
                    criterion=criterion,
                    consider_off_axis_aperture=consider_off_axis_aperture,
                    reversed=reversed,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_CROSS_SAMPLING | None = None,
        data: _TY_DATA | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] | None = None,
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] | None = None,
        consider_off_axis_aperture: bool | None = None,
        reversed: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface curvature is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the curvature vector.

            Default: None, meaning this setting will not be updated.

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None, meaning this setting will not be updated.

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface will be subtracted from the
            current sag, and the difference will be reported.

            If "bfs" is selected another option will appear labelled "Criterion" The Criterion section will
            explain the options for Remove Best Fit Sphere.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: None, meaning this setting will not be updated.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" will be used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the Best Fit Sphere will
            be subtracted from the surface.

            Default: None, meaning this setting will not be updated.

        consider_off_axis_aperture : bool
            If True, the plot will consider any apertures defined in the Surface Properties of the surface.
            The coordinate system for the sag computation will have an origin at the vertex of the off-axis part.
            Valid apertures for this option will be: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: None, meaning this setting will not be updated.

        reversed : bool
            This will only be used when the criterion is "minimum_volume".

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
                sampling=sampling,
                data=data,
                angle=angle,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### Surface Phase #####


class SurfacePhaseAnalysis(BaseSurfaceAnalysis[SurfacePhaseOutput], BaseSurfacePhaseAnalysis[SurfacePhaseOutput]):
    """A sequential mode surface phase map analysis."""

    _setting_metadata = {
        **BaseSurfaceAnalysis._setting_metadata,
        **BaseSurfacePhaseAnalysis._setting_metadata,
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Surface Phase analysis."""
        super().__init__(AnalysisType.SurfacePhase, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        remove_piston: bool | None = None,
        remove_tilt_x: bool | None = None,
        remove_tilt_y: bool | None = None,
        remove_power: bool | None = None,
        **_,
    ) -> SurfacePhaseOutput:
        """Execute the Surface Phase analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface phase is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, such that the current value of this setting is used.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, such that the current value of this setting is used.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, such that the current value of this setting is used.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.SurfacePhaseOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                sampling=sampling,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]

        meta = SurfacePhaseExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_surf.get_basic_info(),
            remove_piston=settings_cache["remove_piston"],
            remove_tilt_x=settings_cache["remove_tilt_x"],
            remove_tilt_y=settings_cache["remove_tilt_y"],
            remove_power=settings_cache["remove_power"],
            lens_units=self.opsys.lens_units,
        )

        return SurfacePhaseOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        remove_piston: bool | None = None,
        remove_tilt_x: bool | None = None,
        remove_tilt_y: bool | None = None,
        remove_power: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Surface Phase analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface phase is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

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
                    sampling=sampling,
                    remove_piston=remove_piston,
                    remove_tilt_x=remove_tilt_x,
                    remove_tilt_y=remove_tilt_y,
                    remove_power=remove_power,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        remove_piston: bool | None = None,
        remove_tilt_x: bool | None = None,
        remove_tilt_y: bool | None = None,
        remove_power: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface phase is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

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
                sampling=sampling,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### Surface Phase Cross #####


class SurfacePhaseCrossAnalysis(
    BaseSurfaceCrossAnalysis[SurfacePhaseCrossOutput], BaseSurfacePhaseAnalysis[SurfacePhaseCrossOutput]
):
    """A sequential mode surface phase cross analysis."""

    _setting_metadata = {
        **BaseSurfaceCrossAnalysis._setting_metadata,
        **BaseSurfacePhaseAnalysis._setting_metadata,
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Surface Phase Cross analysis."""
        super().__init__(AnalysisType.SurfacePhaseCross, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_CROSS_SAMPLING | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        remove_piston: bool | None = None,
        remove_tilt_x: bool | None = None,
        remove_tilt_y: bool | None = None,
        remove_power: bool | None = None,
        **_,
    ) -> SurfacePhaseCrossOutput:
        """Execute the Surface Phase Cross analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface phase is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None, such that the current value of this setting is used.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, such that the current value of this setting is
            used.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, such that the current value of this setting is
            used.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, such that the current value of this setting is
            used.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

            Default: None, such that the current value of this setting is
            used.

        Returns
        -------
        out : :class:`.SurfacePhaseCrossOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                sampling=sampling,
                angle=angle,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]

        meta = SurfacePhaseCrossExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_surf.get_basic_info(),
            angle=settings_cache["angle"],
            remove_piston=settings_cache["remove_piston"],
            remove_tilt_x=settings_cache["remove_tilt_x"],
            remove_tilt_y=settings_cache["remove_tilt_y"],
            remove_power=settings_cache["remove_power"],
            lens_units=self.opsys.lens_units,
        )

        return SurfacePhaseCrossOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_CROSS_SAMPLING | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        remove_piston: bool | None = None,
        remove_tilt_x: bool | None = None,
        remove_tilt_y: bool | None = None,
        remove_power: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Surface Phase Cross analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface phase is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        angle: :class:`pint.Quantity` | float
            The direction of the cross section

            Default: None, meaning this setting will not be updated.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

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
                    sampling=sampling,
                    angle=angle,
                    remove_piston=remove_piston,
                    remove_tilt_x=remove_tilt_x,
                    remove_tilt_y=remove_tilt_y,
                    remove_power=remove_power,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_CROSS_SAMPLING | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        remove_piston: bool | None = None,
        remove_tilt_x: bool | None = None,
        remove_tilt_y: bool | None = None,
        remove_power: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface phase is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        angle: :class:`pint.Quantity` | float
            The direction of the cross section

            Default: None, meaning this setting will not be updated.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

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
                sampling=sampling,
                angle=angle,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### Phase Slope #####


class SurfacePhaseSlopeAnalysis(
    BaseSurfaceAnalysis[SurfacePhaseSlopeOutput], BaseSurfacePhaseAnalysis[SurfacePhaseSlopeOutput]
):
    """A sequential mode surface phase slope map analysis."""

    _setting_metadata = {
        **BaseSurfaceAnalysis._setting_metadata,
        **BaseSurfacePhaseAnalysis._setting_metadata,
        "data": _SettingInfo("Data", validator=_validate_phase_slope_type, converter=_convert_phase_slope_type),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Surface Phase Slope analysis."""
        super().__init__(AnalysisType.SurfacePhaseSlope, opsys, **kwargs)

    @property
    def data(self) -> _TY_DATA:
        """Data option used for surface phase slope analysis."""
        return self.settings_view.data

    @data.setter
    def data(self, value: _TY_DATA):
        self.settings_view.data = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        data: _TY_DATA | None = None,
        remove_piston: bool | None = None,
        remove_tilt_x: bool | None = None,
        remove_tilt_y: bool | None = None,
        remove_power: bool | None = None,
        **_,
    ) -> SurfacePhaseSlopeOutput:
        """Execute the Surface Phase Slope analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface phase is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value of this setting is used.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            The data of the surface phase slope.

            Default: None, such that the current value of this setting is used.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, such that the current value of this setting is
            used.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, such that the current value of this setting is
            used.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, such that the current value of this setting is
            used.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

            Default: None, such that the current value of this setting is
            used.

        Returns
        -------
        out : :class:`.SurfacePhaseSlopeOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                sampling=sampling,
                data=data,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]

        meta = SurfacePhaseSlopeExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_surf.get_basic_info(),
            data=settings_cache["data"],
            remove_piston=settings_cache["remove_piston"],
            remove_tilt_x=settings_cache["remove_tilt_x"],
            remove_tilt_y=settings_cache["remove_tilt_y"],
            remove_power=settings_cache["remove_power"],
            lens_units=self.opsys.lens_units,
        )

        return SurfacePhaseSlopeOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        data: _TY_DATA | None = None,
        remove_piston: bool | None = None,
        remove_tilt_x: bool | None = None,
        remove_tilt_y: bool | None = None,
        remove_power: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Surface Phase Slope analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface phase is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            The data of the surface phase slope.

            Default: None, meaning this setting will not be updated.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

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
                    sampling=sampling,
                    data=data,
                    remove_piston=remove_piston,
                    remove_tilt_x=remove_tilt_x,
                    remove_tilt_y=remove_tilt_y,
                    remove_power=remove_power,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_SAMPLING | None = None,
        data: _TY_DATA | None = None,
        remove_piston: bool | None = None,
        remove_tilt_x: bool | None = None,
        remove_tilt_y: bool | None = None,
        remove_power: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface phase is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            The data of the surface phase slope.

            Default: None, meaning this setting will not be updated.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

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
                sampling=sampling,
                data=data,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### Phase Slope Cross #####


class SurfacePhaseSlopeCrossAnalysis(
    BaseSurfaceCrossAnalysis[SurfacePhaseSlopeCrossOutput], BaseSurfacePhaseAnalysis[SurfacePhaseSlopeCrossOutput]
):
    """A sequential mode surface phase slope cross analysis."""

    _setting_metadata = {
        **BaseSurfaceCrossAnalysis._setting_metadata,
        **BaseSurfacePhaseAnalysis._setting_metadata,
        "data": _SettingInfo("Data", validator=_validate_phase_slope_type, converter=_convert_phase_slope_type),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the Surface Phase Slope Cross analysis."""
        super().__init__(AnalysisType.SurfacePhaseSlopeCross, opsys, **kwargs)

    @property
    def data(self) -> _TY_DATA:
        """Data option used for surface phase slope cross analysis."""
        return self.settings_view.data

    @data.setter
    def data(self, value: _TY_DATA):
        self.settings_view.data = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_CROSS_SAMPLING | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        data: _TY_DATA | None = None,
        remove_piston: bool | None = None,
        remove_tilt_x: bool | None = None,
        remove_tilt_y: bool | None = None,
        remove_power: bool | None = None,
        **_,
    ) -> SurfacePhaseSlopeCrossOutput:
        """Execute the Surface Phase Slope Cross analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface phase is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, such that the current value as given by
            :attr:`.SurfacePhaseSlopeCrossAnalysis.sampling` is used.

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            The data of the surface phase slope.

            Default: None, such that the current value of this setting is used.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by
            :attr:`.SurfacePhaseSlopeCrossAnalysis.remove_piston` is used.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by
            :attr:`.SurfacePhaseSlopeCrossAnalysis.remove_tilt_x` is used.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by
            :attr:`.SurfacePhaseSlopeCrossAnalysis.remove_tilt_y` is used.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by
            :attr:`.SurfacePhaseSlopeCrossAnalysis.remove_power` is used.

        Returns
        -------
        out : :class:`.SurfacePhaseSlopeCrossOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                sampling=sampling,
                angle=angle,
                data=data,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]

        meta = SurfacePhaseSlopeCrossExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_surf.get_basic_info(),
            angle=settings_cache["angle"],
            data=settings_cache["data"],
            remove_piston=settings_cache["remove_piston"],
            remove_tilt_x=settings_cache["remove_tilt_x"],
            remove_tilt_y=settings_cache["remove_tilt_y"],
            remove_power=settings_cache["remove_power"],
            lens_units=self.opsys.lens_units,
        )

        return SurfacePhaseSlopeCrossOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_CROSS_SAMPLING | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        data: _TY_DATA | None = None,
        remove_piston: bool | None = None,
        remove_tilt_x: bool | None = None,
        remove_tilt_y: bool | None = None,
        remove_power: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Surface Phase Slope Cross analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface phase is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None, meaning this setting will not be updated.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            The data of the surface phase slope.

            Default: None, meaning this setting will not be updated.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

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
                    sampling=sampling,
                    data=data,
                    angle=angle,
                    remove_piston=remove_piston,
                    remove_tilt_x=remove_tilt_x,
                    remove_tilt_y=remove_tilt_y,
                    remove_power=remove_power,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | str | int | None = None,
        sampling: _TY_CROSS_SAMPLING | None = None,
        angle: ConvertableToRealScalarQuantityTy | None = None,
        data: _TY_DATA | None = None,
        remove_piston: bool | None = None,
        remove_tilt_x: bool | None = None,
        remove_tilt_y: bool | None = None,
        remove_power: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | str | int
            Surface at which the surface phase is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: None, meaning this setting will not be updated.

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None, meaning this setting will not be updated.

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            The data of the surface phase slope.

            Default: None, meaning this setting will not be updated.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not be updated.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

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
                sampling=sampling,
                data=data,
                angle=angle,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)
