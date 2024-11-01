"""RMS analysis classes."""

from contextlib import contextmanager
import logging
from typing import Iterable, Literal

from .._setting_info import _WAVE_SETTING_INFO, _SettingInfo
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.rms import RmsFieldOutput, _RmsFieldExecMetadata
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView
from ..utilities.misc import filter_none_to_dict
from .analysis import Analysis

logger = logging.getLogger(__name__)

_TY_DATA_TYPE = Literal["wavefront", "spot", "xspot", "yspot", "strehl"]
_TY_FLD_DENS = Literal[5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 100]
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
_TY_ORIENTATION = Literal["-x", "+x", "-y", "+y"]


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
                if sview.wave == "all":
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


def _validate_field_density(value, *_):
    if value not in _TY_FLD_DENS.__args__:
        raise ValueError(f"Expected field_density to be an integer multiple of 5 in [5, 100]")
    return f"FieldDens_{value}"


def _convert_field_density(value, *_):
    return int(value.removeprefix("FieldDens_"))


def _validate_ray_density(value, _, sview):
    if sview.method == "gauss_quad":
        if value not in _TY_RAY_DENS_GQ.__args__:
            raise ValueError(f"Expected ray_density to be one of: {_TY_RAY_DENS_GQ.__args__}")
    else:
        if value not in _TY_RAY_DENS_RA.__args__:
            raise ValueError(f"Expected ray_density to be one of: {_TY_RAY_DENS_RA.__args__}")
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


class RmsFieldAnalysis(Analysis):
    """A sequential mode RMS vs Field analysis."""

    _setting_metadata = {
        "wave": _WAVE_SETTING_INFO,
        "data_type": _SettingInfo(
            "Data", validator=_validate_data_type, converter=_convert_data_type
        ),
        "field_density": _SettingInfo(
            "FieldDensity", validator=_validate_field_density, converter=_convert_field_density
        ),
        "method": _SettingInfo("Method", validator=_validate_method, converter=_convert_method),
        "ray_density": _SettingInfo(
            "RayDensity", validator=_validate_ray_density, converter=_convert_ray_density
        ),
        "refer_to": _SettingInfo(
            "ReferTo", validator=_validate_refer_to, converter=_convert_refer_to
        ),
        "orientation": _SettingInfo(
            "Orientation", validator=_validate_orientation, converter=_convert_orientation
        ),
        "show_diff_lim": _SettingInfo("ShowDiffractionLimit"),
        "use_pol": _SettingInfo("UsePolarization"),
        "remove_vign": _SettingInfo("RemoveVignettingFactors"),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None):
        """Construct the RMS vs Field analysis."""
        super().__init__(AnalysisType.RMSField, opsys)

    @property
    def wave(self) -> Wavelength:
        """Wavelength used in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | int | str):
        self.settings_view.wave = value

    @property
    def data_type(self) -> _TY_DATA_TYPE:
        """Type of data to compute."""
        return self.settings_view.data_type

    @data_type.setter
    def data_type(self, value: _TY_DATA_TYPE):
        self.settings_view.data_type = value

    @property
    def field_density(self) -> _TY_FLD_DENS:
        """Density / sampling of the field values."""
        return self.settings_view.field_density

    @field_density.setter
    def field_density(self, value: _TY_FLD_DENS):
        self.settings_view.field_density = value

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
    def orientation(self) -> _TY_ORIENTATION:
        """Direction of field."""
        return self.settings_view.orientation

    @orientation.setter
    def orientation(self, value: _TY_ORIENTATION):
        self.settings_view.orientation = value

    @property
    def show_diff_lim(self) -> bool:
        """Whether diffraction limited data will be computed."""
        return self.settings_view.show_diff_lim

    @show_diff_lim.setter
    def show_diff_lim(self, value: bool):
        self.settings_view.show_diff_lim = value

    @property
    def use_pol(self) -> bool:
        """Whether polarization is considered in the calculation."""
        return self.settings_view.use_pol

    @use_pol.setter
    def use_pol(self, value: bool):
        self.settings_view.use_pol = value

    @property
    def remove_vign(self) -> bool:
        """Whether to remove vignetting factors."""
        return self.settings_view.remove_vign

    @remove_vign.setter
    def remove_vign(self, value: bool):
        self.settings_view.remove_vign = value

    def run(
        self,
        key: str = None,
        label: str = None,
        show_progress: bool = False,
        wave: Wavelength | int | str = None,
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] = None,
        field_density: _TY_FLD_DENS = None,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA = None,
        refer_to: Literal["chief", "centroid"] = None,
        method: Literal["gauss_quad", "rect_array"] = None,
        orientation: Literal["-x", "+x", "-y", "+y"] = None,
        show_diff_lim: bool = None,
        use_pol: bool = None,
        remove_vign: bool = None,
    ) -> RmsFieldOutput:
        """Execute the RMS vs Field analysis with the specified settings.

        Parameters
        ----------
        key : str | None
            See :meth:`.Task.run`.

        label : str | None
            See :meth:`.Task.run`.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, such that the current value as given by :attr:`.RmsFieldAnalysis.wave` is used.

        data_type : Literal["wavefront", "spot", "xspot", "yspot", "strehl"]
            Type of RMS data to compute.

            If "strehl" is specified, and `wave` is "all", `wave` will be automatically set to the
            primary wavelength of the system.

            Default: None, such that the current value as given by :attr:`.RmsFieldAnalysis.data_type` is used.

        field_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between zero degrees
            and the maximum field angle.

            Default: None, such that the current value as given by :attr:`.RmsFieldAnalysis.field_density` is used.

        ray_density : str | int
            If the `method` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the `method` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: None, such that the current value as given by :attr:`.RmsFieldAnalysis.ray_density` is used.

        refer_to : Literal["chief", "centroid"]
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: None, such that the current value as given by :attr:`.RmsFieldAnalysis.refer_to` is used.

        method : Literal["gauss_quad", "rect_array"]
            Either Gaussian Quadrature or Rectangular Array.

            Default: None, such that the current value as given by :attr:`.RmsFieldAnalysis.method` is used.

        orientation : Literal["-x", "+x", "-y", "+y"]
            Field direction. Note the data will only be computed to the limits of the defined system fields
            in the selected direction.

            Default: None, such that the current value as given by :attr:`.RmsFieldAnalysis.orientation` is used.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: None, such that the current value as given by :attr:`.RmsFieldAnalysis.show_diff_lim` is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value as given by :attr:`.RmsFieldAnalysis.use_pol` is used.

        remove_vign : bool
            Whether to remove vignetting factors.

            Default: None, such that the current value as given by :attr:`.RmsFieldAnalysis.remove_vign` is used.

        Returns
        -------
        out : :class:`.RmsFieldOutput`
            An object containing the results from the analysis execution.
        """
        settings_cache = {
            "wave": None,
            "data_type": None,
            "refer_to": None,
            "orientation": None,
            "show_diff_lim": None,
            "use_pol": None,
        }
        TheResults = self._base_run(
            show_progress=show_progress,
            settings_cache=settings_cache,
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

        wave: Wavelength | Literal["all"] = settings_cache["wave"]
        data_type: _TY_DATA_TYPE = settings_cache["data_type"]
        refer_to: _TY_REFER_TO = settings_cache["refer_to"]
        orientation: _TY_ORIENTATION = settings_cache["orientation"]
        show_diff_lim = settings_cache["show_diff_lim"]
        use_pol = settings_cache["use_pol"]

        if wave == "all":
            waves = tuple(self.opsys.system_data.wavelengths)
        else:
            waves = (wave,)

        meta = _RmsFieldExecMetadata(
            waves=waves,
            data_type=data_type,
            refer_to=refer_to,
            orientation=orientation,
            includes_diff_lim=show_diff_lim,
            used_pol=use_pol,
        )
        return RmsFieldOutput(TheResults, meta, key=key, label=label)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | int | str = None,
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] = None,
        field_density: _TY_FLD_DENS = None,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA = None,
        refer_to: Literal["chief", "centroid"] = None,
        method: Literal["gauss_quad", "rect_array"] = None,
        orientation: Literal["-x", "+x", "-y", "+y"] = None,
        show_diff_lim: bool = None,
        use_pol: bool = None,
        remove_vign: bool = None,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the RMS vs Field analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, meaning this setting will not updated.

        data_type : Literal["wavefront", "spot", "xspot", "yspot", "strehl"]
            Type of RMS data to compute.

            If "strehl" is specified, and `wave` is "all", `wave` will be automatically set to the
            primary wavelength of the system.

            Default: None, meaning this setting will not updated.

        field_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between zero degrees
            and the maximum field angle.

            Default: None, meaning this setting will not updated.

        ray_density : str | int
            If the `method` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the `method` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: None, meaning this setting will not updated.

        refer_to : Literal["chief", "centroid"]
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: None, meaning this setting will not updated.

        method : Literal["gauss_quad", "rect_array"]
            Either Gaussian Quadrature or Rectangular Array.

            Default: None, meaning this setting will not updated.

        orientation : Literal["-x", "+x", "-y", "+y"]
            Field direction. Note the data will only be computed to the limits of the defined system fields
            in the selected direction.

            Default: None, meaning this setting will not updated.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: None, meaning this setting will not updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not updated.

        remove_vign : bool
            Whether to remove vignetting factors.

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

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | int | str = None,
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] = None,
        field_density: _TY_FLD_DENS = None,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA = None,
        refer_to: Literal["chief", "centroid"] = None,
        method: Literal["gauss_quad", "rect_array"] = None,
        orientation: Literal["-x", "+x", "-y", "+y"] = None,
        show_diff_lim: bool = None,
        use_pol: bool = None,
        remove_vign: bool = None,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, meaning this setting will not updated.

        data_type : Literal["wavefront", "spot", "xspot", "yspot", "strehl"]
            Type of RMS data to compute.

            If "strehl" is specified, and `wave` is "all", `wave` will be automatically set to the
            primary wavelength of the system.

            Default: None, meaning this setting will not updated.

        field_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between zero degrees
            and the maximum field angle.

            Default: None, meaning this setting will not updated.

        ray_density : str | int
            If the `method` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the `method` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: None, meaning this setting will not updated.

        refer_to : Literal["chief", "centroid"]
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: None, meaning this setting will not updated.

        method : Literal["gauss_quad", "rect_array"]
            Either Gaussian Quadrature or Rectangular Array.

            Default: None, meaning this setting will not updated.

        orientation : Literal["-x", "+x", "-y", "+y"]
            Field direction. Note the data will only be computed to the limits of the defined system fields
            in the selected direction.

            Default: None, meaning this setting will not updated.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: None, meaning this setting will not updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not updated.

        remove_vign : bool
            Whether to remove vignetting factors.

            Default: None, meaning this setting will not updated.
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
        ):
            yield
