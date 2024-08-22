"""RMS analysis classes."""

from contextlib import contextmanager
from typing import Iterable, Literal

from .._setting_info import _WAVE_SETTING_INFO, _SettingInfo
from ..enums.analyses import AnalysisType
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView
from ..utilities.misc import filter_none_to_dict
from .analysis import Analysis

_TY_DATA_TYPE = Literal["wavefront", "spot", "xspot", "yspot", "strehl"]
_TY_FLD_DENS = Literal[5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 100]
_TY_RAY_DENS = Literal[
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


def _validate_data_type(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "wavefront":
                return "Wavefront"
            case "spot" | "spotradius":
                return "SpotRadius"
            case "xspot" | "spotx":
                return "SpotX"
            case "yspot" | "spoty":
                return "SpotY"
            case "strehl" | "strehlration":
                return "StrehlRation"

    raise ValueError(f"Expected data_type to be one of: {_TY_DATA_TYPE.__args__}")


def _convert_data_type(value, *_):
    match value:
        case "Wavefront":
            return "wavefront"
        case "SpotRadius":
            return "spot"
        case "SpotX":
            return "xspot"
        case "SpotY":
            return "yspot"
        case "StrehlRation":
            return "strehl"


def _validate_field_density(value, *_):
    if value not in _TY_FLD_DENS.__args__:
        raise ValueError(f"Expected field_density to be an integer multiple of 5 in [5, 100]")
    return f"FieldDens_{value}"


def _convert_field_density(value, *_):
    return int(value.removeprefix("FieldDens_"))


def _validate_ray_density(value, *_):
    if value not in _TY_RAY_DENS.__args__:
        raise ValueError(f"Expected ray_density to be one of: {_TY_RAY_DENS.__args__}")
    return f"RayDens_{value}"


def _convert_ray_density(value, *_):
    return value.removeprefix("RayDens_")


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
        "ray_density": _SettingInfo(
            "RayDensity", validator=_validate_ray_density, converter=_convert_ray_density
        ),
        "refer_to": _SettingInfo(
            "ReferTo", validator=_validate_refer_to, converter=_convert_refer_to
        ),
        "method": _SettingInfo("Method", validator=_validate_method, converter=_convert_method),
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
    def ray_density(self) -> _TY_RAY_DENS:
        """Density / sampling of the ray grid."""
        return self.settings_view.ray_density

    @ray_density.setter
    def ray_density(self, value: _TY_RAY_DENS):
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
        ray_density: _TY_RAY_DENS = None,
        refer_to: Literal["chief", "centroid"] = None,
        method: Literal["gauss_quad", "rect_array"] = None,
        orientation: Literal["-x", "+x", "-y", "+y"] = None,
        show_diff_lim: bool = None,
        use_pol: bool = None,
        remove_vign: bool = None,
    ):
        """Execute the RMS vs Field analysis with the specified settings.

        Any settings specified here will be reset to their values prior to this method call
        on completion. To keep setting values, use the :meth:`.RmsFieldAnalysis.settings`
        method, or the corresponding properties of this class.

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

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: None, such that the current value as given by :attr:`.RmsFieldAnalysis.show_diff_lim` is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value as given by :attr:`.RmsFieldAnalysis.use_pol` is used.
        """
        return super().run(
            key,
            label,
            show_progress=show_progress,
            **filter_none_to_dict(
                wave=wave,
                data_type=data_type,
                field_density=field_density,
                ray_density=ray_density,
                refer_to=refer_to,
                method=method,
                orientation=orientation,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
                remove_vign=remove_vign,
            ),
        )

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        wave: Wavelength | int | str = None,
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] = None,
        field_density: _TY_FLD_DENS = None,
        ray_density: _TY_RAY_DENS = None,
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

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: None, meaning this setting will not updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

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
                field_density=field_density,
                ray_density=ray_density,
                refer_to=refer_to,
                method=method,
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
        ray_density: _TY_RAY_DENS = None,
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

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: None, meaning this setting will not updated.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not updated.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(
                wave=wave,
                data_type=data_type,
                field_density=field_density,
                ray_density=ray_density,
                refer_to=refer_to,
                method=method,
                orientation=orientation,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
                remove_vign=remove_vign,
            ),
        ):
            yield
