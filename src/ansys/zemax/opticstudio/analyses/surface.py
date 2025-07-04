"""Surface analysis classes."""

from contextlib import contextmanager
from typing import Iterable, Literal

from .. import Quantity, ureg
from .._setting_info import _SURF_SETTING_INFO, _SettingInfo
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.surface import (
    SurfacePhaseCrossExecMetadata,
    SurfacePhaseCrossOutput,
    SurfacePhaseExecMetadata,
    SurfacePhaseOutput,
    SurfacePhaseSlopeCrossExecMetadata,
    SurfacePhaseSlopeCrossOutput,
    SurfacePhaseSlopeExecMetadata,
    SurfacePhaseSlopeOutput,
)
from ..surfaces import Surface
from ..task import ConfigSettingsView, Task
from ..utilities.misc import filter_none_to_dict
from ..utilities.units import to_quantity
from .analysis import Analysis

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


_TY_PHASE_SLOPE_DATA = Literal[
    "tangential",
    "sagittal",
    "x",
    "y",
    "modulus",
]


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

    raise ValueError(f"Expected data_type to be one of: {_TY_PHASE_SLOPE_DATA.__args__}")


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
    value = to_quantity(value, ureg("deg")).m
    return value


def _convert_angle(value, *_):
    return to_quantity(value, ureg("deg"))


class BaseSurfaceAnalysis(Analysis):
    """Base class of surface-related analysis."""

    _setting_metadata = {
        "surf": _SURF_SETTING_INFO,
        "sampling": _SettingInfo(
            "Sampling", validator=_validate_sampling, converter=_convert_sampling
        ),
    }

    @property
    def surf(self) -> Surface:
        """Which surface is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | int | str):
        self.settings_view.surf = value

    @property
    def sampling(self) -> _TY_SAMPLING:
        """Resolution of ray grid used to sample the pupil."""
        return self.settings_view.sampling

    @sampling.setter
    def sampling(self, value: _TY_SAMPLING):
        self.settings_view.sampling = value


class BaseSurfaceCrossAnalysis(Analysis):
    """Base class of surface-cross-related analysis."""

    _setting_metadata = {
        "surf": _SURF_SETTING_INFO,
        "sampling": _SettingInfo(
            "Sampling", validator=_validate_sampling_cross, converter=_convert_sampling
        ),
        "angle": _SettingInfo("Angle", validator=_validate_angle, converter=_convert_angle),
    }

    @property
    def surf(self) -> Surface:
        """Which surface is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | int | str):
        self.settings_view.surf = value

    @property
    def sampling(self) -> _TY_CROSS_SAMPLING:
        """Resolution of ray grid used to sample the pupil."""
        return self.settings_view.sampling

    @sampling.setter
    def sampling(self, value: _TY_CROSS_SAMPLING):
        self.settings_view.sampling = value

    @property
    def angle(self) -> Quantity:
        """Orientation angle in degrees relative to the local x axis for the cross section."""
        return self.settings_view.angle

    @angle.setter
    def angle(self, value: Quantity | float):
        self.settings_view.angle = to_quantity(value, ureg("deg"))


class BaseSurfacePhaseAnalysis(Analysis):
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


##### Surface Phase #####


class SurfacePhaseAnalysis(BaseSurfaceAnalysis, BaseSurfacePhaseAnalysis):
    """A sequential mode surface phase map analysis."""

    _setting_metadata = {
        **BaseSurfaceAnalysis._setting_metadata,
        **BaseSurfacePhaseAnalysis._setting_metadata,
    }

    def __init__(self, opsys=None):
        """Construct the Surface Phase analysis."""
        super().__init__(AnalysisType.SurfacePhase, opsys)

    @Task._wraps_run
    def run(
        self,
        name: str = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str = None,
        sampling: _TY_SAMPLING = None,
        remove_piston: bool = None,
        remove_tilt_x: bool = None,
        remove_tilt_y: bool = None,
        remove_power: bool = None,
    ):
        """Execute the Surface Phase analysis with the specified settings.

        Parameters
        ----------
        surf : :class:`.Surface` | int | str
            Surface at which the Phase is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseAnalysis.surf` is used.

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385".

            Default: None, such that the current value as given by :attr:`.SurfacePhaseAnalysis.sampling` is used.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseAnalysis.remove_piston` is used.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseAnalysis.remove_tilt_x` is used.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseAnalysis.remove_tilt_y` is used.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseAnalysis.remove_power` is used.


        Returns
        -------
        out : :class:`.SurfacePhaseOutput`
            An object containing the results from the analysis execution.
        """
        settings_cache = {
            "surf": None,
            "remove_piston": None,
            "remove_tilt_x": None,
            "remove_tilt_y": None,
            "remove_power": None,
        }

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            settings_cache=settings_cache,
            **filter_none_to_dict(
                surf=surf,
                sampling=sampling,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            ),
        )

        surf: Surface = settings_cache["surf"]

        meta = SurfacePhaseExecMetadata(
            **base_meta.asdict(),
            surf_info=surf.get_basic_info(),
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
        surf: Surface | int | str = None,
        sampling: _TY_SAMPLING = None,
        remove_piston: bool = None,
        remove_tilt_x: bool = None,
        remove_tilt_y: bool = None,
        remove_power: bool = None,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Surface Phase analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the Phase is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated.

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385".

            Default: None, meaning this setting will not updated.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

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
                sampling=sampling,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str = None,
        sampling: _TY_SAMPLING = None,
        remove_piston: bool = None,
        remove_tilt_x: bool = None,
        remove_tilt_y: bool = None,
        remove_power: bool = None,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the Phase is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated.

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385".

            Default: None, meaning this setting will not updated.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.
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
        ):
            yield


##### Surface Phase Cross #####
class SurfacePhaseCrossAnalysis(BaseSurfaceCrossAnalysis, BaseSurfacePhaseAnalysis):
    """A sequential mode surface phase cross map analysis."""

    _setting_metadata = {
        **BaseSurfaceCrossAnalysis._setting_metadata,
        **BaseSurfacePhaseAnalysis._setting_metadata,
    }

    def __init__(self, opsys=None):
        """Construct the Surface Phase Cross analysis."""
        super().__init__(AnalysisType.SurfacePhaseCross, opsys)

    @Task._wraps_run
    def run(
        self,
        name: str = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str = None,
        sampling: _TY_CROSS_SAMPLING = None,
        angle: Quantity | float = None,
        remove_piston: bool = None,
        remove_tilt_x: bool = None,
        remove_tilt_y: bool = None,
        remove_power: bool = None,
    ):
        """Execute the Surface Phase Slope analysis with the specified settings.

        Parameters
        ----------
        surf : :class:`.Surface` | int | str
            Surface at which the Phase is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.surf` is used.

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "33", "65", "129",
            "257", "513", "1025", "2049", "4097", "8193", "16385".

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.sampling` is used.

        angle : :class:`pint.Quantity` | float
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.remove_piston` is
            used.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.remove_tilt_x` is
            used.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.remove_tilt_y` is
            used.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.remove_power` is
            used.


        Returns
        -------
        out : :class:`.SurfacePhaseOutput`
            An object containing the results from the analysis execution.
        """
        settings_cache = {
            "surf": None,
            "angle": None,
            "remove_piston": None,
            "remove_tilt_x": None,
            "remove_tilt_y": None,
            "remove_power": None,
        }

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            settings_cache=settings_cache,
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

        surf: Surface = settings_cache["surf"]

        meta = SurfacePhaseCrossExecMetadata(
            **base_meta.asdict(),
            surf_info=surf.get_basic_info(),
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
        surf: Surface | int | str = None,
        sampling: _TY_CROSS_SAMPLING = None,
        angle: Quantity | float = None,
        remove_piston: bool = None,
        remove_tilt_x: bool = None,
        remove_tilt_y: bool = None,
        remove_power: bool = None,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Surface Phase analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the Phase is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated.

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "33", "65", "129",
            "257", "513", "1025", "2049", "4097", "8193", "16385".

            Default: None, meaning this setting will not updated.

        angle: :class:`pint.Quantity` | float
            The direction of the cross section

            Default: 0.0

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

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
                sampling=sampling,
                angle=angle,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str = None,
        sampling: _TY_CROSS_SAMPLING = None,
        angle: Quantity | float = None,
        remove_piston: bool = None,
        remove_tilt_x: bool = None,
        remove_tilt_y: bool = None,
        remove_power: bool = None,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the Phase is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated.

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "33", "65", "129",
            "257", "513", "1025", "2049", "4097", "8193", "16385".

            Default: None, meaning this setting will not updated.

        angle: :class:`pint.Quantity` | float
            The direction of the cross section

            Default: None

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.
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
        ):
            yield


##### Phase Slope #####
class SurfacePhaseSlopeAnalysis(BaseSurfaceAnalysis, BaseSurfacePhaseAnalysis):
    """A sequential mode surface phase slope map analysis."""

    _setting_metadata = {
        **BaseSurfaceAnalysis._setting_metadata,
        **BaseSurfacePhaseAnalysis._setting_metadata,
        "data": _SettingInfo(
            "Data", validator=_validate_phase_slope_type, converter=_convert_phase_slope_type
        ),
    }

    def __init__(self, opsys=None):
        """Construct the Surface Phase Slope analysis."""
        super().__init__(AnalysisType.SurfacePhaseSlope, opsys)

    @property
    def data(self):
        """Data option used for surface phase slope analysis."""
        return self.settings_view.data

    @data.setter
    def data(self, value):
        self.settings_view.data = value

    @Task._wraps_run
    def run(
        self,
        name: str = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str = None,
        sampling: _TY_SAMPLING = None,
        data: _TY_PHASE_SLOPE_DATA = None,
        remove_piston: bool = None,
        remove_tilt_x: bool = None,
        remove_tilt_y: bool = None,
        remove_power: bool = None,
    ):
        """Execute the Surface Phase Slope analysis with the specified settings.

        Parameters
        ----------
        surf : :class:`.Surface` | int | str
            Surface at which the Phase is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.surf` is used.

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385".

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.sampling` is used.

        data : str
            The data of the surface slope. Can be any of: "tangential", "sagittal", "x", "y", "modulus",

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.data` is used.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.remove_piston` is
            used.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.remove_tilt_x` is
            used.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.remove_tilt_y` is
            used.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.remove_power` is
            used.


        Returns
        -------
        out : :class:`.SurfacePhaseOutput`
            An object containing the results from the analysis execution.
        """
        settings_cache = {
            "surf": None,
            "data": None,
            "remove_piston": None,
            "remove_tilt_x": None,
            "remove_tilt_y": None,
            "remove_power": None,
        }

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            settings_cache=settings_cache,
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

        surf: Surface = settings_cache["surf"]

        meta = SurfacePhaseSlopeExecMetadata(
            **base_meta.asdict(),
            surf_info=surf.get_basic_info(),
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
        surf: Surface | int | str = None,
        sampling: _TY_SAMPLING = None,
        data: _TY_PHASE_SLOPE_DATA = None,
        remove_piston: bool = None,
        remove_tilt_x: bool = None,
        remove_tilt_y: bool = None,
        remove_power: bool = None,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Surface Phase analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the Phase is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated.

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385".

            Default: None, meaning this setting will not updated.

        data : str
            The data of the surface slope. Can be any of: "tangential", "sagittal", "x", "y", "modulus",

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.data` is used.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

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
                sampling=sampling,
                data=data,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str = None,
        sampling: _TY_SAMPLING = None,
        data: _TY_PHASE_SLOPE_DATA = None,
        remove_piston: bool = None,
        remove_tilt_x: bool = None,
        remove_tilt_y: bool = None,
        remove_power: bool = None,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the Phase is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated.

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "33x33", "65x65", "129x129",
            "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385".

            Default: None, meaning this setting will not updated.

        data : str
            The data of the surface slope. Can be any of: "tangential", "sagittal", "x", "y", "modulus",

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.data` is used.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.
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
        ):
            yield


##### Phase Slope Cross #####
class SurfacePhaseSlopeCrossAnalysis(BaseSurfaceCrossAnalysis, BaseSurfacePhaseAnalysis):
    """A sequential mode surface phase slope cross analysis."""

    _setting_metadata = {
        **BaseSurfaceCrossAnalysis._setting_metadata,
        **BaseSurfacePhaseAnalysis._setting_metadata,
        "data": _SettingInfo(
            "Data", validator=_validate_phase_slope_type, converter=_convert_phase_slope_type
        ),
    }

    def __init__(self, opsys=None):
        """Construct the Surface Phase Slope Cross analysis."""
        super().__init__(AnalysisType.SurfacePhaseSlopeCross, opsys)

    @property
    def data(self):
        """Data option used for surface phase slope cross analysis."""
        return self.settings_view.data

    @data.setter
    def data(self, value):
        self.settings_view.data = value

    @Task._wraps_run
    def run(
        self,
        name: str = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str = None,
        sampling: _TY_CROSS_SAMPLING = None,
        angle: Quantity | float = None,
        data: _TY_PHASE_SLOPE_DATA = None,
        remove_piston: bool = None,
        remove_tilt_x: bool = None,
        remove_tilt_y: bool = None,
        remove_power: bool = None,
    ):
        """Execute the Surface Phase Slope Cross analysis with the specified settings.

        Parameters
        ----------
        surf : :class:`.Surface` | int | str
            Surface at which the Phase is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.surf` is used.

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "33", "65", "129",
            "257", "513", "1025", "2049", "4097", "8193", "16385".

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.sampling` is used.

        angle : :class:`pint.Quantity` | float
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None

        data : str
            The data of the surface slope. Can be any of: "tangential", "sagittal", "x", "y", "modulus",

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.data` is used.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.remove_piston` is
            used.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.remove_tilt_x` is
            used.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.remove_tilt_y` is
            used.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.remove_power` is
            used.


        Returns
        -------
        out : :class:`.SurfacePhaseOutput`
            An object containing the results from the analysis execution.
        """
        settings_cache = {
            "surf": None,
            "data": None,
            "angle": None,
            "remove_piston": None,
            "remove_tilt_x": None,
            "remove_tilt_y": None,
            "remove_power": None,
        }

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            settings_cache=settings_cache,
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

        surf: Surface = settings_cache["surf"]

        meta = SurfacePhaseSlopeCrossExecMetadata(
            **base_meta.asdict(),
            surf_info=surf.get_basic_info(),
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
        surf: Surface | int | str = None,
        sampling: _TY_CROSS_SAMPLING = None,
        angle: Quantity | float = None,
        data: _TY_PHASE_SLOPE_DATA = None,
        remove_piston: bool = None,
        remove_tilt_x: bool = None,
        remove_tilt_y: bool = None,
        remove_power: bool = None,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Surface Phase analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the Phase is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated.

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "33", "65", "129",
            "257", "513", "1025", "2049", "4097", "8193", "16385".

            Default: None, meaning this setting will not updated.

        angle : :class:`pint.Quantity` | float
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None

        data : str
            The data of the surface slope. Can be any of: "tangential", "sagittal", "x", "y", "modulus",

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.data` is used.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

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
                sampling=sampling,
                data=data,
                angle=angle,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str = None,
        sampling: _TY_CROSS_SAMPLING = None,
        angle: Quantity | float = None,
        data: _TY_PHASE_SLOPE_DATA = None,
        remove_piston: bool = None,
        remove_tilt_x: bool = None,
        remove_tilt_y: bool = None,
        remove_power: bool = None,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the Phase is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated.

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "33", "65", "129",
            "257", "513", "1025", "2049", "4097", "8193", "16385".

            Default: None, meaning this setting will not updated.

        angle : :class:`pint.Quantity` | float
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: None

        data : str
            The data of the surface slope. Can be any of: "tangential", "sagittal", "x", "y", "modulus",

            Default: None, such that the current value as given by :attr:`.SurfacePhaseSlopeAnalysis.data` is used.

        remove_piston : bool
            Remove the Piston, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_tilt_x : bool
            Remove the Tilt X, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_tilt_y : bool
            Remove the Tilt Y, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.

        remove_power : bool
            Remove the Power, which is calculated using a Zernike decomposition.

            Default: None, meaning this setting will not updated.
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
        ):
            yield
