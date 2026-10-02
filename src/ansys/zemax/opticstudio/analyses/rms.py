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

"""RMS analysis classes."""

from contextlib import contextmanager
import logging
from typing import Generator, Iterable, Literal, cast

from .._setting_info import (
    _FIELD_SETTING_INFO,
    _SURF_SETTING_INFO,
    _WAVE_SETTING_INFO,
    _convert_lensquantity,
    _FieldSettingInfo,
    _SettingInfo,
    _validate_lensquantity,
    _validate_natural_number,
)
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.rms import (
    RmsFieldExecMetadata,
    RmsFieldMapExecMetadata,
    RmsFieldMapOutput,
    RmsFieldOutput,
    RmsFocusExecMetadata,
    RmsFocusOutput,
    RmsWaveExecMetadata,
    RmsWavelengthOutput,
)
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import filter_none_to_dict
from ..utilities.units import to_quantity
from .analysis import Analysis, T_Out

logger = logging.getLogger(__name__)

_TY_DATA_TYPE = Literal["wavefront", "spot", "xspot", "yspot", "strehl"]
_TY_RAY_DENS_GQ = Literal[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]
_TY_RAY_DENS_RA = Literal[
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
_TY_REFER_TO = Literal["chief", "centroid"]
_TY_METHOD = Literal["gauss_quad", "rect_array"]


def _validate_data_type(value, opsys, sview):
    if isinstance(value, str):
        match value.casefold():
            case "wavefront":
                return "Wavefront"
            case "spot" | "spotradius":
                return "SpotRadius"
            case "xspot" | "spotx":
                return "Spot_X"
            case "yspot" | "spoty":
                return "Spot_Y"
            case "strehl" | "strehlration":
                if hasattr(sview, "wave") and sview.wave == "all":
                    logger.warning(
                        "Switching wave from 'all' to primary in RMS analysis as Strehl Ratio type is being used."
                    )
                    sview.wave = opsys.primary_wavelength
                return "StrehlRation"

    raise ValueError(f"Expected data_type to be one of: {_TY_DATA_TYPE.__args__}")


def _convert_data_type(value, *_):
    match value:
        case "Wavefront":
            return "wavefront"
        case "SpotRadius":
            return "spot"
        case "Spot_X":
            return "xspot"
        case "Spot_Y":
            return "yspot"
        case "StrehlRation":
            return "strehl"


def _validate_ray_density(value, _, sview):
    if sview.method == "gauss_quad":
        if value not in _TY_RAY_DENS_GQ.__args__:
            raise ValueError(f"Expected ray_density to be one of: {_TY_RAY_DENS_GQ.__args__}")
    else:
        if value not in _TY_RAY_DENS_RA.__args__:
            raise ValueError(f"Expected ray_density to be one of: {_TY_RAY_DENS_RA.__args__}")

        buggy_values = ("32x32", "512x512", "16384x16384")
        if value in buggy_values:
            logger.warning(
                "There is a known issue, in the underlying ZOS-API, when attempting to set "
                "the ray density to any of %s. Please be aware that the actual ray density "
                "may not be set correctly when using any of these values.",
                buggy_values,
            )
    return f"RayDens_{value}"


def _convert_ray_density(value, _, sview):
    rd = value.removeprefix("RayDens_")
    if sview.method == "gauss_quad":
        try:
            return int(rd)
        except ValueError:
            # TODO (sjr) Observed some odd behaviour where value here is "128x128"
            #            even though method is GQ. Just returning default for now,
            #            but this might indicate that I need to implement optional
            #            sequences for the order in which different settings are
            #            set and retrieved to avoid these types of issues with
            #            related / dependent settings.
            return 10
    return rd


def _validate_refer_to(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "chief" | "chiefray":
                return "ChiefRay"
            case "centroid":
                return "Centroid"

    raise ValueError(f"Expected refer_to to be one of: {_TY_REFER_TO.__args__}")


def _convert_refer_to(value, *_):
    match value:
        case "ChiefRay":
            return "chief"
        case "Centroid":
            return "centroid"


def _validate_method(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "gauss_quad" | "gaussquad":
                return "GaussQuad"
            case "rect_array" | "rectarray":
                return "RectArray"

    raise ValueError(f"Expected method to be one of: {_TY_METHOD.__args__}")


def _convert_method(value, *_):
    match value:
        case "GaussQuad":
            return "gauss_quad"
        case "RectArray":
            return "rect_array"


class BaseRmsAnalysis(Analysis[T_Out]):
    """Base class for RMS analysis types."""

    _setting_metadata = {
        "data_type": _SettingInfo("Data", validator=_validate_data_type, converter=_convert_data_type),
        "method": _SettingInfo("Method", validator=_validate_method, converter=_convert_method),
        "ray_density": _SettingInfo("RayDensity", validator=_validate_ray_density, converter=_convert_ray_density),
        "refer_to": _SettingInfo("ReferTo", validator=_validate_refer_to, converter=_convert_refer_to),
        "use_pol": _SettingInfo("UsePolarization"),
    }

    _only_enabled_for = "seq"

    @property
    def data_type(self) -> _TY_DATA_TYPE:
        """Type of data to compute."""
        return self.settings_view.data_type

    @data_type.setter
    def data_type(self, value: _TY_DATA_TYPE):
        self.settings_view.data_type = value

    @property
    def ray_density(self) -> _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA:
        """Density / sampling of the ray grid."""
        return self.settings_view.ray_density

    @ray_density.setter
    def ray_density(self, value: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA):
        self.settings_view.ray_density = value

    @property
    def refer_to(self) -> _TY_REFER_TO:
        """The reference point for the calculations."""
        return self.settings_view.refer_to

    @refer_to.setter
    def refer_to(self, value: _TY_REFER_TO):
        self.settings_view.refer_to = value

    @property
    def method(self) -> _TY_METHOD:
        """Method of computation."""
        return self.settings_view.method

    @method.setter
    def method(self, value: _TY_METHOD):
        self.settings_view.method = value

    @property
    def use_pol(self) -> bool:
        """Whether polarization is considered in the calculation."""
        return self.settings_view.use_pol

    @use_pol.setter
    def use_pol(self, value: bool):
        self.settings_view.use_pol = value


##### RMS vs Field #####

_TY_FLD_DENS = Literal[5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100]
_TY_ORIENTATION = Literal["-x", "+x", "-y", "+y"]


def _validate_field_density(value, *_):
    if value not in _TY_FLD_DENS.__args__:
        raise ValueError(f"Expected field_density to be an integer multiple of 5 in [5, 100]")
    return f"FieldDens_{value}"


def _convert_field_density(value, *_):
    return int(value.removeprefix("FieldDens_"))


def _validate_orientation(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "-x" | "minus_x":
                return "Minus_X"
            case "+x" | "plus_x":
                return "Plus_X"
            case "-y" | "minus_y":
                return "Minus_Y"
            case "+y" | "plus_y":
                return "Plus_Y"

    raise ValueError(f"Expected orientation to be one of: {_TY_ORIENTATION.__args__}")


def _convert_orientation(value, *_):
    match value:
        case "Minus_X":
            return "-x"
        case "Plus_X":
            return "+x"
        case "Minus_Y":
            return "-y"
        case "Plus_Y":
            return "+y"


class RmsFieldAnalysis(BaseRmsAnalysis[RmsFieldOutput]):
    """A sequential mode RMS vs Field analysis."""

    _setting_metadata = {
        **BaseRmsAnalysis._setting_metadata,
        "wave": _WAVE_SETTING_INFO,
        "field_density": _SettingInfo(
            "FieldDensity", validator=_validate_field_density, converter=_convert_field_density
        ),
        "orientation": _SettingInfo("Orientation", validator=_validate_orientation, converter=_convert_orientation),
        "remove_vign": _SettingInfo("RemoveVignettingFactors"),
        "show_diff_lim": _SettingInfo("ShowDiffractionLimit"),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the RMS vs Field analysis."""
        super().__init__(AnalysisType.RMSField, opsys, **kwargs)

    @property
    def wave(self) -> Wavelength | Literal["all"]:
        """Wavelength used in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | str | int | Literal["all"]):
        self.settings_view.wave = value

    @property
    def field_density(self) -> _TY_FLD_DENS:
        """Density / sampling of the field values."""
        return self.settings_view.field_density

    @field_density.setter
    def field_density(self, value: _TY_FLD_DENS):
        self.settings_view.field_density = value

    @property
    def orientation(self) -> _TY_ORIENTATION:
        """Direction of field."""
        return self.settings_view.orientation

    @orientation.setter
    def orientation(self, value: _TY_ORIENTATION):
        self.settings_view.orientation = value

    @property
    def remove_vign(self) -> bool:
        """Whether to remove vignetting factors."""
        return self.settings_view.remove_vign

    @remove_vign.setter
    def remove_vign(self, value: bool):
        self.settings_view.remove_vign = value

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
        wave: Wavelength | str | int | Literal["all"] | None = None,
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] | None = None,
        field_density: _TY_FLD_DENS | None = None,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA | None = None,
        refer_to: Literal["chief", "centroid"] | None = None,
        method: Literal["gauss_quad", "rect_array"] | None = None,
        orientation: Literal["-x", "+x", "-y", "+y"] | None = None,
        show_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        remove_vign: bool | None = None,
        **_,
    ) -> RmsFieldOutput:
        """Execute the RMS vs Field analysis with the specified settings.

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

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and `wave` is "all", `wave` will be automatically set to the
            primary wavelength of the system.

            Default: None, such that the current value of this setting is used.

        field_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between zero degrees
            and the maximum field angle.

            Default: None, such that the current value of this setting is used.

        ray_density : str | int
            If the `method` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the `method` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: None, such that the current value of this setting is used.

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: None, such that the current value of this setting is used.

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: None, such that the current value of this setting is used.

        orientation : {"-x", "+x", "-y", "+y"}
            Field direction. Note the data will only be computed to the limits of the defined system fields
            in the selected direction.

            Default: None, such that the current value of this setting is used.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value of this setting is used.

        remove_vign : bool
            Whether to remove vignetting factors.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.RmsFieldOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                wave=wave,
                data_type=data_type,
                method=method,
                field_density=field_density,
                ray_density=ray_density,
                refer_to=refer_to,
                orientation=orientation,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
                remove_vign=remove_vign,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        meta = RmsFieldExecMetadata(
            **base_meta.asdict(),
            data_type=settings_cache["data_type"],
            refer_to=settings_cache["refer_to"],
            includes_diff_lim=settings_cache["show_diff_lim"],
            used_pol=settings_cache["use_pol"],
            waves=(
                {wav.name: wav.getdata() for wav in self.opsys.system_data.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
            orientation=settings_cache["orientation"],
        )
        return RmsFieldOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] | None = None,
        field_density: _TY_FLD_DENS | None = None,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA | None = None,
        refer_to: Literal["chief", "centroid"] | None = None,
        method: Literal["gauss_quad", "rect_array"] | None = None,
        orientation: Literal["-x", "+x", "-y", "+y"] | None = None,
        show_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        remove_vign: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the RMS vs Field analysis settings.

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

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and `wave` is "all", `wave` will be automatically set to the
            primary wavelength of the system.

            Default: None, meaning this setting will not be updated.

        field_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between zero degrees
            and the maximum field angle.

            Default: None, meaning this setting will not be updated.

        ray_density : str | int
            If the `method` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the `method` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: None, meaning this setting will not be updated.

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: None, meaning this setting will not be updated.

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: None, meaning this setting will not be updated.

        orientation : {"-x", "+x", "-y", "+y"}
            Field direction. Note the data will only be computed to the limits of the defined system fields
            in the selected direction.

            Default: None, meaning this setting will not be updated.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        remove_vign : bool
            Whether to remove vignetting factors.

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
                    data_type=data_type,
                    method=method,
                    field_density=field_density,
                    ray_density=ray_density,
                    refer_to=refer_to,
                    orientation=orientation,
                    show_diff_lim=show_diff_lim,
                    use_pol=use_pol,
                    remove_vign=remove_vign,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] | None = None,
        field_density: _TY_FLD_DENS | None = None,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA | None = None,
        refer_to: Literal["chief", "centroid"] | None = None,
        method: Literal["gauss_quad", "rect_array"] | None = None,
        orientation: Literal["-x", "+x", "-y", "+y"] | None = None,
        show_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        remove_vign: bool | None = None,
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

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and `wave` is "all", `wave` will be automatically set to the
            primary wavelength of the system.

            Default: None, meaning this setting will not be updated.

        field_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between zero degrees
            and the maximum field angle.

            Default: None, meaning this setting will not be updated.

        ray_density : str | int
            If the `method` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the `method` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: None, meaning this setting will not be updated.

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: None, meaning this setting will not be updated.

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: None, meaning this setting will not be updated.

        orientation : {"-x", "+x", "-y", "+y"}
            Field direction. Note the data will only be computed to the limits of the defined system fields
            in the selected direction.

            Default: None, meaning this setting will not be updated.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        remove_vign : bool
            Whether to remove vignetting factors.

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
                data_type=data_type,
                method=method,
                field_density=field_density,
                ray_density=ray_density,
                refer_to=refer_to,
                orientation=orientation,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
                remove_vign=remove_vign,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### RMS vs Wavelength #####

_TY_WAVE_DENS = Literal[5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100]


def _validate_wave_density(value, *_):
    if value not in _TY_WAVE_DENS.__args__:
        raise ValueError(f"Expected wave_density to be an integer multiple of 5 in [5, 100]")
    return f"WaveDens_{value}"


def _convert_wave_density(value, *_):
    return int(value.removeprefix("WaveDens_"))


class RmsWavelengthAnalysis(BaseRmsAnalysis[RmsWavelengthOutput]):
    """A sequential mode RMS vs Wavelength analysis."""

    _setting_metadata = {
        **BaseRmsAnalysis._setting_metadata,
        "field": _FIELD_SETTING_INFO,
        "wave_density": _SettingInfo("WaveDensity", validator=_validate_wave_density, converter=_convert_wave_density),
        "show_diff_lim": _SettingInfo("ShowDiffractionLimit"),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the RMS vs Wavelength analysis."""
        super().__init__(AnalysisType.RMSLambdaDiagram, opsys, **kwargs)

    @property
    def field(self) -> Field | Literal["all"]:
        """Field used in the calculation."""
        return self.settings_view.field

    @field.setter
    def field(self, value: Field | str | int | Literal["all"]):
        self.settings_view.field = value

    @property
    def wave_density(self) -> _TY_WAVE_DENS:
        """Density / sampling of the wave values."""
        return self.settings_view.wave_density

    @wave_density.setter
    def wave_density(self, value: _TY_WAVE_DENS):
        self.settings_view.wave_density = value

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
        field: Field | str | int | Literal["all"] | None = None,
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] | None = None,
        wave_density: _TY_WAVE_DENS | None = None,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA | None = None,
        refer_to: Literal["chief", "centroid"] | None = None,
        method: Literal["gauss_quad", "rect_array"] | None = None,
        show_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        **_,
    ) -> RmsWavelengthOutput:
        """Execute the RMS vs Wavelength analysis with the specified settings.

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

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and `wave` is "all", `wave` will be automatically set to the
            primary wavelength of the system.

            Default: None, such that the current value of this setting is used.

        wave_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between the minimum and
            maximum defined system wavelengths (see :attr:`.SystemWavelengths.minimum` and
            :attr:`.SystemWavelengths.maximum`).

            Default: None, such that the current value of this setting is used.

        ray_density : str | int
            If the `method` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the `method` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: None, such that the current value of this setting is used.

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: None, such that the current value of this setting is used.

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: None, such that the current value of this setting is used.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.RmsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.seq import SeqSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                field=field,
                data_type=data_type,
                method=method,
                wave_density=wave_density,
                ray_density=ray_density,
                refer_to=refer_to,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_field: Field | Literal["all"] = settings_cache["field"]

        opsys: SeqSystem = self.opsys  # type: ignore[assignment]
        meta = RmsWaveExecMetadata(
            **base_meta.asdict(),
            data_type=settings_cache["data_type"],
            refer_to=settings_cache["refer_to"],
            includes_diff_lim=settings_cache["show_diff_lim"],
            used_pol=settings_cache["use_pol"],
            fields=(
                {fld.name: fld.getdata() for fld in opsys.system_data.fields}
                if stg_field == "all"
                else {stg_field.name: stg_field.getdata()}
            ),
        )
        return RmsWavelengthOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | Literal["all"] | None = None,
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] | None = None,
        wave_density: _TY_WAVE_DENS | None = None,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA | None = None,
        refer_to: Literal["chief", "centroid"] | None = None,
        method: Literal["gauss_quad", "rect_array"] | None = None,
        show_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the RMS vs Wavelength analysis settings.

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

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and `wave` is "all", `wave` will be automatically set to the
            primary wavelength of the system.

            Default: None, meaning this setting will not be updated.

        wave_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between the minimum and
            maximum defined system wavelengths (see :attr:`.SystemWavelengths.minimum` and
            :attr:`.SystemWavelengths.maximum`).

            Default: None, meaning this setting will not be updated.

        ray_density : str | int
            If the `method` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the `method` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: None, meaning this setting will not be updated.

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: None, meaning this setting will not be updated.

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: None, meaning this setting will not be updated.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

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
                    data_type=data_type,
                    method=method,
                    wave_density=wave_density,
                    ray_density=ray_density,
                    refer_to=refer_to,
                    show_diff_lim=show_diff_lim,
                    use_pol=use_pol,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | str | int | Literal["all"] | None = None,
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] | None = None,
        wave_density: _TY_WAVE_DENS | None = None,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA | None = None,
        refer_to: Literal["chief", "centroid"] | None = None,
        method: Literal["gauss_quad", "rect_array"] | None = None,
        show_diff_lim: bool | None = None,
        use_pol: bool | None = None,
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

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and `wave` is "all", `wave` will be automatically set to the
            primary wavelength of the system.

            Default: None, meaning this setting will not be updated.

        wave_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between the minimum and
            maximum defined system wavelengths (see :attr:`.SystemWavelengths.minimum` and
            :attr:`.SystemWavelengths.maximum`).

            Default: None, meaning this setting will not be updated.

        ray_density : str | int
            If the `method` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the `method` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: None, meaning this setting will not be updated.

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: None, meaning this setting will not be updated.

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: None, meaning this setting will not be updated.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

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
                data_type=data_type,
                method=method,
                wave_density=wave_density,
                ray_density=ray_density,
                refer_to=refer_to,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### RMS vs Focus #####

_TY_FOCUS_DENS = Literal[5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100]


def _validate_focus_density(value, *_):
    if value not in _TY_FOCUS_DENS.__args__:
        raise ValueError(f"Expected focus_density to be an integer multiple of 5 in [5, 100]")
    return f"FocusDens_{value}"


def _convert_focus_density(value, *_):
    return int(value.removeprefix("FocusDens_"))


def _validate_min_focus(value, opsys, *_):
    value = _validate_lensquantity(value, opsys, *_)
    if value > 0:
        raise ValueError("min_focus must be a negative value")
    return value


def _validate_max_focus(value, opsys, *_):
    value = _validate_lensquantity(value, opsys, *_)
    if value < 0:
        raise ValueError("max_focus must be a positive value")
    return value


class RmsFocusAnalysis(BaseRmsAnalysis[RmsFocusOutput]):
    """A sequential mode RMS vs Focus analysis."""

    _setting_metadata = {
        **BaseRmsAnalysis._setting_metadata,
        "wave": _WAVE_SETTING_INFO,
        "focus_density": _SettingInfo(
            "FocusDensity", validator=_validate_focus_density, converter=_convert_focus_density
        ),
        "min_defocus": _SettingInfo("MinimumFocus", validator=_validate_min_focus, converter=_convert_lensquantity),
        "max_defocus": _SettingInfo("MaximumFocus", validator=_validate_max_focus, converter=_convert_lensquantity),
        "show_diff_lim": _SettingInfo("ShowDiffractionLimit"),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the RMS vs Focus analysis."""
        super().__init__(AnalysisType.RMSFocus, opsys, **kwargs)

    @property
    def wave(self) -> Wavelength | Literal["all"]:
        """Wavelength used in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | str | int | Literal["all"]):
        self.settings_view.wave = value

    @property
    def focus_density(self) -> _TY_FOCUS_DENS:
        """Density / sampling of the focus values."""
        return self.settings_view.focus_density

    @focus_density.setter
    def focus_density(self, value: _TY_FOCUS_DENS):
        self.settings_view.focus_density = value

    @property
    def min_defocus(self) -> RealQuantityTy:
        """Minimum value of the defocus."""
        return self.settings_view.min_defocus

    @min_defocus.setter
    def min_defocus(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.min_defocus = value

    @property
    def max_defocus(self) -> RealQuantityTy:
        """Maximum value of the defocus."""
        return self.settings_view.max_defocus

    @max_defocus.setter
    def max_defocus(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.max_defocus = value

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
        wave: Wavelength | str | int | Literal["all"] | None = None,
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] | None = None,
        focus_density: _TY_FOCUS_DENS | None = None,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA | None = None,
        refer_to: Literal["chief", "centroid"] | None = None,
        method: Literal["gauss_quad", "rect_array"] | None = None,
        min_defocus: ConvertableToRealScalarQuantityTy | None = None,
        max_defocus: ConvertableToRealScalarQuantityTy | None = None,
        show_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        **_,
    ) -> RmsFocusOutput:
        """Execute the RMS vs Focus analysis with the specified settings.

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

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and `wave` is "all", `wave` will be automatically set to the
            primary wavelength of the system.

            Default: None, such that the current value of this setting is used.

        focus_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between the minimum and
            maximum defocus.

            Default: None, such that the current value of this setting is used.

        ray_density : str | int
            If the `method` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the `method` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: None, such that the current value of this setting is used.

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: None, such that the current value of this setting is used.

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: None, such that the current value of this setting is used.

        min_defocus : :class:`pint.Quantity` | float | int | str
            Minimum value by which to defocus.

            Default: None, such that the current value of this setting is used.

        max_defocus : :class:`pint.Quantity` | float | int | str
            Maximum value by which to defocus.

            Default: None, such that the current value of this setting is used.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.RmsFocusOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.seq import SeqSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                wave=wave,
                data_type=data_type,
                method=method,
                focus_density=focus_density,
                ray_density=ray_density,
                min_defocus=min_defocus,
                max_defocus=max_defocus,
                refer_to=refer_to,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys: SeqSystem = self.opsys  # type: ignore[assignment]
        meta = RmsFocusExecMetadata(
            **base_meta.asdict(),
            data_type=settings_cache["data_type"],
            refer_to=settings_cache["refer_to"],
            includes_diff_lim=settings_cache["show_diff_lim"],
            used_pol=settings_cache["use_pol"],
            fields={fld.name: fld.getdata() for fld in opsys.system_data.fields},
            waves=(
                {wav.name: wav.getdata() for wav in opsys.system_data.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
            defocus_units=opsys.lens_units,
        )
        return RmsFocusOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] | None = None,
        focus_density: _TY_FOCUS_DENS | None = None,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA | None = None,
        refer_to: Literal["chief", "centroid"] | None = None,
        method: Literal["gauss_quad", "rect_array"] | None = None,
        min_defocus: ConvertableToRealScalarQuantityTy | None = None,
        max_defocus: ConvertableToRealScalarQuantityTy | None = None,
        show_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the RMS vs Focus analysis settings.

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

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and `wave` is "all", `wave` will be automatically set to the
            primary wavelength of the system.

            Default: None, meaning this setting will not be updated.

        focus_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between the minimum and
            maximum defocus.

            Default: None, meaning this setting will not be updated.

        ray_density : str | int
            If the `method` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the `method` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: None, meaning this setting will not be updated.

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: None, meaning this setting will not be updated.

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: None, meaning this setting will not be updated.

        min_defocus : :class:`pint.Quantity` | float | int | str
            Minimum value by which to defocus.

            Default: None, meaning this setting will not be updated.

        max_defocus : :class:`pint.Quantity` | float | int | str
            Maximum value by which to defocus.

            Default: None, meaning this setting will not be updated.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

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
                    wave=wave,
                    data_type=data_type,
                    method=method,
                    focus_density=focus_density,
                    ray_density=ray_density,
                    min_defocus=min_defocus,
                    max_defocus=max_defocus,
                    refer_to=refer_to,
                    show_diff_lim=show_diff_lim,
                    use_pol=use_pol,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] | None = None,
        focus_density: _TY_FOCUS_DENS | None = None,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA | None = None,
        refer_to: Literal["chief", "centroid"] | None = None,
        method: Literal["gauss_quad", "rect_array"] | None = None,
        min_defocus: ConvertableToRealScalarQuantityTy | None = None,
        max_defocus: ConvertableToRealScalarQuantityTy | None = None,
        show_diff_lim: bool | None = None,
        use_pol: bool | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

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

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and `wave` is "all", `wave` will be automatically set to the
            primary wavelength of the system.

            Default: None, meaning this setting will not be updated.

        focus_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between the minimum and
            maximum defocus.

            Default: None, meaning this setting will not be updated.

        ray_density : str | int
            If the `method` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the `method` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: None, meaning this setting will not be updated.

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: None, meaning this setting will not be updated.

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: None, meaning this setting will not be updated.

        min_defocus : :class:`pint.Quantity` | float | int | str
            Minimum value by which to defocus.

            Default: None, meaning this setting will not be updated.

        max_defocus : :class:`pint.Quantity` | float | int | str
            Maximum value by which to defocus.

            Default: None, meaning this setting will not be updated.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                wave=wave,
                data_type=data_type,
                method=method,
                focus_density=focus_density,
                ray_density=ray_density,
                min_defocus=min_defocus,
                max_defocus=max_defocus,
                refer_to=refer_to,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)


##### RMS vs Field #####


def _validate_field_size(value, opsys, *_):
    return to_quantity(value, opsys.fields.units).m


def _convert_field_size(value, opsys, *_):
    return to_quantity(value, opsys.fields.units)


class RmsFieldMapAnalysis(BaseRmsAnalysis[RmsFieldMapOutput]):
    """A sequential mode RMS vs Field Map analysis."""

    _setting_metadata = {
        **BaseRmsAnalysis._setting_metadata,
        "method": _SettingInfo("MethodType", validator=_validate_method, converter=_convert_method),
        "wave": _WAVE_SETTING_INFO,
        "ref_field": _FieldSettingInfo("Field", allow_all=False),
        "surf": _SURF_SETTING_INFO,
        "x_field_size": _SettingInfo("X_FieldSize", validator=_validate_field_size, converter=_convert_field_size),
        "y_field_size": _SettingInfo("Y_FieldSize", validator=_validate_field_size, converter=_convert_field_size),
        "x_field_sampling": _SettingInfo("X_FieldSampling", validator=_validate_natural_number),
        "y_field_sampling": _SettingInfo("Y_FieldSampling", validator=_validate_natural_number),
        "remove_vign": _SettingInfo("RemoveVignettingFactors"),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize the RMS vs Field Map analysis."""
        super().__init__(AnalysisType.RMSFieldMap, opsys, **kwargs)

    @property
    def wave(self) -> Wavelength | Literal["all"]:
        """Wavelength used in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | str | int | Literal["all"]):
        self.settings_view.wave = value

    @property
    def ref_field(self) -> Field:
        """Reference field used for the calculation."""
        return self.settings_view.ref_field

    @ref_field.setter
    def ref_field(self, value: Field | str | int):
        self.settings_view.ref_field = value

    @property
    def surf(self) -> Surface:
        """Surface at which RMS data are evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | str | int):
        self.settings_view.surf = value

    @property
    def x_field_size(self) -> RealQuantityTy:
        """Half-width of the field in the X direction."""
        return self.settings_view.x_field_size

    @x_field_size.setter
    def x_field_size(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.x_field_size = value

    @property
    def y_field_size(self) -> RealQuantityTy:
        """Half-width of the field in the Y direction."""
        return self.settings_view.y_field_size

    @y_field_size.setter
    def y_field_size(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.y_field_size = value

    @property
    def x_field_sampling(self) -> int:
        """Number of field samples in the X direction."""
        return self.settings_view.x_field_sampling

    @x_field_sampling.setter
    def x_field_sampling(self, value: int):
        self.settings_view.x_field_sampling = value

    @property
    def y_field_sampling(self) -> int:
        """Number of field samples in the Y direction."""
        return self.settings_view.y_field_sampling

    @y_field_sampling.setter
    def y_field_sampling(self, value: int):
        self.settings_view.y_field_sampling = value

    @property
    def remove_vign(self) -> bool:
        """Whether to remove vignetting factors."""
        return self.settings_view.remove_vign

    @remove_vign.setter
    def remove_vign(self, value: bool):
        self.settings_view.remove_vign = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        ref_field: Field | str | int | None = None,
        surf: Surface | str | int | None = None,
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] | None = None,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA | None = None,
        x_field_size: ConvertableToRealScalarQuantityTy | None = None,
        y_field_size: ConvertableToRealScalarQuantityTy | None = None,
        x_field_sampling: int | None = None,
        y_field_sampling: int | None = None,
        refer_to: Literal["chief", "centroid"] | None = None,
        method: Literal["gauss_quad", "rect_array"] | None = None,
        use_pol: bool | None = None,
        remove_vign: bool | None = None,
        **_,
    ) -> RmsFieldMapOutput:
        """Execute the RMS vs Field analysis with the specified settings.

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

        ref_field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: None, such that the current value of this setting is used.

        surf : :class:`.Surface` | str | int
            Surface at which the RMS metric is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and `wave` is "all", `wave` will be automatically set to the
            primary wavelength of the system.

            Default: None, such that the current value of this setting is used.

        ray_density : str | int
            If the `method` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the `method` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: None, such that the current value of this setting is used.

        x_field_size : :class:`pint.Quantity` | float | int | str
            Half-width of the field in the X direction.

            Default: None, such that the current value of this setting is used.

        y_field_size : :class:`pint.Quantity` | float | int | str
            Half-width of the field in the Y direction.

            Default: None, such that the current value of this setting is used.

        x_field_sampling : int
            Number of field samples in the X direction.

            Default: None, such that the current value of this setting is used.

        y_field_sampling : int
            Number of field samples in the Y direction.

            Default: None, such that the current value of this setting is used.

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: None, such that the current value of this setting is used.

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value of this setting is used.

        remove_vign : bool
            Whether to remove vignetting factors.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.RmsFieldMapOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                wave=wave,
                ref_field=ref_field,
                data_type=data_type,
                method=method,
                ray_density=ray_density,
                refer_to=refer_to,
                use_pol=use_pol,
                remove_vign=remove_vign,
                surf=surf,
                x_field_size=x_field_size,
                y_field_size=y_field_size,
                x_field_sampling=x_field_sampling,
                y_field_sampling=y_field_sampling,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]
        stg_ref_field: Field = settings_cache["ref_field"]

        meta = RmsFieldMapExecMetadata(
            **base_meta.asdict(),
            data_type=settings_cache["data_type"],
            refer_to=settings_cache["refer_to"],
            used_pol=settings_cache["use_pol"],
            waves=(
                {wav.name: wav.getdata() for wav in self.opsys.system_data.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
            ref_field={stg_ref_field.name: stg_ref_field.getdata()},
            field_units=self.opsys.fields.units,
        )
        return RmsFieldMapOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        ref_field: Field | str | int | None = None,
        surf: Surface | str | int | None = None,
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] | None = None,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA | None = None,
        x_field_size: ConvertableToRealScalarQuantityTy | None = None,
        y_field_size: ConvertableToRealScalarQuantityTy | None = None,
        x_field_sampling: int | None = None,
        y_field_sampling: int | None = None,
        refer_to: Literal["chief", "centroid"] | None = None,
        method: Literal["gauss_quad", "rect_array"] | None = None,
        use_pol: bool | None = None,
        remove_vign: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the RMS vs Field analysis settings.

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

        ref_field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        surf : :class:`.Surface` | str | int
            Surface at which the RMS metric is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and `wave` is "all", `wave` will be automatically set to the
            primary wavelength of the system.

            Default: None, meaning this setting will not be updated.

        ray_density : str | int
            If the `method` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the `method` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: None, meaning this setting will not be updated.

        x_field_size : :class:`pint.Quantity` | float | int | str
            Half-width of the field in the X direction.

            Default: None, meaning this setting will not be updated.

        y_field_size : :class:`pint.Quantity` | float | int | str
            Half-width of the field in the Y direction.

            Default: None, meaning this setting will not be updated.

        x_field_sampling : int
            Number of field samples in the X direction.

            Default: None, meaning this setting will not be updated.

        y_field_sampling : int
            Number of field samples in the Y direction.

            Default: None, meaning this setting will not be updated.

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: None, meaning this setting will not be updated.

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        remove_vign : bool
            Whether to remove vignetting factors.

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
                    ref_field=ref_field,
                    data_type=data_type,
                    method=method,
                    ray_density=ray_density,
                    refer_to=refer_to,
                    use_pol=use_pol,
                    remove_vign=remove_vign,
                    surf=surf,
                    x_field_size=x_field_size,
                    y_field_size=y_field_size,
                    x_field_sampling=x_field_sampling,
                    y_field_sampling=y_field_sampling,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | str | int | Literal["all"] | None = None,
        ref_field: Field | str | int | None = None,
        surf: Surface | str | int | None = None,
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] | None = None,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA | None = None,
        refer_to: Literal["chief", "centroid"] | None = None,
        method: Literal["gauss_quad", "rect_array"] | None = None,
        use_pol: bool | None = None,
        remove_vign: bool | None = None,
        x_field_size: ConvertableToRealScalarQuantityTy | None = None,
        y_field_size: ConvertableToRealScalarQuantityTy | None = None,
        x_field_sampling: int | None = None,
        y_field_sampling: int | None = None,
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

        ref_field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:
                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: None, meaning this setting will not be updated.

        surf : :class:`.Surface` | str | int
            Surface at which the RMS metric is to be evaluated.

            This can be given as:
                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting will not be updated.

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and `wave` is "all", `wave` will be automatically set to the
            primary wavelength of the system.

            Default: None, meaning this setting will not be updated.

        ray_density : str | int
            If the `method` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the `method` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: None, meaning this setting will not be updated.

        x_field_size : :class:`pint.Quantity` | float | int | str
            Half-width of the field in the X direction.

            Default: None, meaning this setting will not be updated.

        y_field_size : :class:`pint.Quantity` | float | int | str
            Half-width of the field in the Y direction.

            Default: None, meaning this setting will not be updated.

        x_field_sampling : int
            Number of field samples in the X direction.

            Default: None, meaning this setting will not be updated.

        y_field_sampling : int
            Number of field samples in the Y direction.

            Default: None, meaning this setting will not be updated.

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: None, meaning this setting will not be updated.

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: None, meaning this setting will not be updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not be updated.

        remove_vign : bool
            Whether to remove vignetting factors.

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
                ref_field=ref_field,
                data_type=data_type,
                method=method,
                ray_density=ray_density,
                refer_to=refer_to,
                use_pol=use_pol,
                remove_vign=remove_vign,
                surf=surf,
                x_field_size=x_field_size,
                y_field_size=y_field_size,
                x_field_sampling=x_field_sampling,
                y_field_sampling=y_field_sampling,
            ),
        ) as settings_view:
            yield cast(ConfigSettingsView, settings_view)
