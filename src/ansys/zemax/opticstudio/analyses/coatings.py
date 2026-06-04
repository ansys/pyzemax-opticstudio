# pyright: reportReturnType=false

"""Coating RTA analysis classes."""


from contextlib import contextmanager
import logging
from typing import Iterable

from .._setting_info import _SURF_SETTING_INFO, _SettingInfo, _WavelengthSettingInfo
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.coatings import (
    NSCAbsorptionVsAngleOutput,
    NSCAbsorptionVsWavelengthOutput,
    NSCReflectionVsAngleOutput,
    NSCReflectionVsWavelengthOutput,
    NSCRTAAngleExecMetadata,
    NSCRTAWavelengthExecMetadata,
    NSCTransmissionVsAngleOutput,
    NSCTransmissionVsWavelengthOutput,
    SEQAbsorptionVsAngleOutput,
    SEQAbsorptionVsWavelengthOutput,
    SEQReflectionVsAngleOutput,
    SEQReflectionVsWavelengthOutput,
    SEQRTAAngleExecMetadata,
    SEQRTAWavelengthExecMetadata,
    SEQTransmissionVsAngleOutput,
    SEQTransmissionVsWavelengthOutput,
)
from ..surfaces import Surface
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities.misc import filter_none_to_dict
from .analysis import Analysis, T_Out

logger = logging.getLogger(__name__)


def _validate_positive_angle(value, *_):
    value = float(value)
    if value < 0 or value > 90:
        raise ValueError("angle should be in [0, 90]")
    return value


def _validate_angle(value, *_):
    value = float(value)
    if value < -90 or value > 90:
        raise ValueError("angle should be in [-90, 90]")
    return value


def _convert_angle(value, *_):
    return float(value)


def _validate_wave(value, *_):
    value = float(value)
    if value < 0:
        raise ValueError("wavelength should be non-negative")
    return value


def _convert_wave(value, *_):
    return float(value)


class BaseSEQRTAAngleAnalysis(Analysis[T_Out]):
    """Base class for coating RTA analyses."""

    _setting_metadata = {
        "surf": _SURF_SETTING_INFO,
        "wave": _WavelengthSettingInfo("Wavelength", allow_all=False),
        "min_angle": _SettingInfo("MinAngle", validator=_validate_positive_angle, converter=_convert_angle),
        "max_angle": _SettingInfo("MaxAngle", validator=_validate_positive_angle, converter=_convert_angle),
    }

    _only_enabled_for = "seq"

    @property
    def surf(self) -> Surface:
        """Which surface is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | int | str):
        self.settings_view.surf = value

    @property
    def wave(self) -> Wavelength:
        """Wavelength used in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | int | str):
        self.settings_view.wave = value

    @property
    def min_angle(self) -> float:
        """Minimum angle of incidence evaluated."""
        return self.settings_view.min_angle

    @min_angle.setter
    def min_angle(self, value: float):
        self.settings_view.min_angle = value

    @property
    def max_angle(self) -> float:
        """Maximum angle of incidence evaluated."""
        return self.settings_view.max_angle

    @max_angle.setter
    def max_angle(self, value: float):
        self.settings_view.max_angle = value

    @property
    def angle_range(self) -> tuple[float, float]:
        """Range of angles evaluated."""
        return self.min_angle, self.max_angle

    @angle_range.setter
    def angle_range(self, value: tuple[float, float]):
        min_angle, max_angle = value
        self.min_angle = min_angle
        self.max_angle = max_angle

    def _rta_base_run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        min_angle: float | None = None,
        max_angle: float | None = None,
        **_,
    ):
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                wave=wave,
                min_angle=min_angle,
                max_angle=max_angle,
            ),
        )

        settings_cache = self.get_last_settings()

        if settings_cache["min_angle"] > settings_cache["max_angle"]:
            raise ValueError(
                f"min_angle should be less than or equal to max_angle, "
                f"but got min_angle={settings_cache['min_angle']} "
                f"and max_angle={settings_cache['max_angle']}"
            )

        stg_surf: Surface = settings_cache["surf"]
        stg_wave: Wavelength = settings_cache["wave"]

        meta = SEQRTAAngleExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_surf.get_basic_info(),
            wave=stg_wave.getdata(),
        )

        return TheResults, meta, name

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        min_angle: float | None = None,
        max_angle: float | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the analysis is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | int | str
            Wavelength used in the calculation. This can be a :class:`.Wavelength` instance,
            an integer corresponding to the wavelength number, or a string corresponding to a
            wavelength alias / name.

            Default: None, meaning this setting will not be updated.

        min_angle : float
            Minimum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, meaning this setting will not be updated.

        max_angle : float
            Maximum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                surf=surf,
                wave=wave,
                min_angle=min_angle,
                max_angle=max_angle,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        min_angle: float | None = None,
        max_angle: float | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the analysis is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | int | str
            Wavelength used in the calculation. This can be a :class:`.Wavelength` instance,
            an integer corresponding to the wavelength number, or a string corresponding to a
            wavelength alias / name.

            Default: None, meaning this setting will not be updated.

        min_angle : float
            Minimum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, meaning this setting will not be updated.

        max_angle : float
            Maximum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, meaning this setting will not be updated.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                surf=surf,
                wave=wave,
                min_angle=min_angle,
                max_angle=max_angle,
            ),
        ) as settings_view:
            yield settings_view


def _validate_object_id(value, *_):
    value = int(value)
    if value < 1:
        raise ValueError("object_id should be a positive integer")
    return value


def _convert_object_id(value, *_):
    return int(value)


def _validate_face_id(value, *_):
    value = int(value)
    if value < 1:
        raise ValueError("face_id should be a positive integer")
    return value


def _convert_face_id(value, *_):
    return int(value)


class BaseNSCRTAAngleAnalysis(Analysis[T_Out]):
    """Base class for coating RTA analyses."""

    _setting_metadata = {
        "object_id": _SettingInfo("ObjectNumber", validator=_validate_object_id, converter=_convert_object_id),
        "face_id": _SettingInfo("FaceNumber", validator=_validate_face_id, converter=_convert_face_id),
        "wave": _WavelengthSettingInfo("Wavelength", allow_all=False),
        "min_angle": _SettingInfo("MinAngle", validator=_validate_positive_angle, converter=_convert_angle),
        "max_angle": _SettingInfo("MaxAngle", validator=_validate_positive_angle, converter=_convert_angle),
    }

    _only_enabled_for = "nsc"

    @property
    def object_id(self) -> int:
        """Which object is evaluated."""
        return self.settings_view.object_id

    @object_id.setter
    def object_id(self, value: int):
        self.settings_view.object_id = value

    @property
    def face_id(self) -> int:
        """Which face is evaluated."""
        return self.settings_view.face_id

    @face_id.setter
    def face_id(self, value: int):
        self.settings_view.face_id = value

    @property
    def wave(self) -> Wavelength:
        """Wavelength used in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | int | str):
        self.settings_view.wave = value

    @property
    def min_angle(self) -> float:
        """Minimum angle of incidence evaluated."""
        return self.settings_view.min_angle

    @min_angle.setter
    def min_angle(self, value: float):
        self.settings_view.min_angle = value

    @property
    def max_angle(self) -> float:
        """Maximum angle of incidence evaluated."""
        return self.settings_view.max_angle

    @max_angle.setter
    def max_angle(self, value: float):
        self.settings_view.max_angle = value

    @property
    def angle_range(self) -> tuple[float, float]:
        """Range of angles evaluated."""
        return self.min_angle, self.max_angle

    @angle_range.setter
    def angle_range(self, value: tuple[float, float]):
        min_angle, max_angle = value
        self.min_angle = min_angle
        self.max_angle = max_angle

    def _rta_base_run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int | None = None,
        face_id: int | None = None,
        wave: Wavelength | int | str | None = None,
        min_angle: float | None = None,
        max_angle: float | None = None,
        **_,
    ):
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                object_id=object_id,
                face_id=face_id,
                wave=wave,
                min_angle=min_angle,
                max_angle=max_angle,
            ),
        )

        settings_cache = self.get_last_settings()

        if settings_cache["min_angle"] > settings_cache["max_angle"]:
            raise ValueError(
                f"min_angle should be less than or equal to max_angle, "
                f"but got min_angle={settings_cache['min_angle']} "
                f"and max_angle={settings_cache['max_angle']}"
            )

        stg_object: int = settings_cache["object_id"]
        stg_face: int = settings_cache["face_id"]
        stg_wave: Wavelength = settings_cache["wave"]

        meta = NSCRTAAngleExecMetadata(
            **base_meta.asdict(),
            object_id=stg_object,
            face_id=stg_face,
            wave=stg_wave.getdata(),
        )

        return TheResults, meta, name

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        object_id: int | None = None,
        face_id: int | None = None,
        wave: Wavelength | int | str | None = None,
        min_angle: float | None = None,
        max_angle: float | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        object_id : int
            Object at which the analysis is to be evaluated. This can be an integer corresponding
            to the object number.

            Default: None, meaning this setting will not be updated.

        face_id : int
            Face at which the analysis is to be evaluated. This can be an integer corresponding
            to the face number.

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | int | str
            Wavelength used in the calculation. This can be a :class:`.Wavelength` instance,
            an integer corresponding to the wavelength number, or a string corresponding to a
            wavelength alias / name.

            Default: None, meaning this setting will not be updated.

        min_angle : float
            Minimum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, meaning this setting will not be updated.

        max_angle : float
            Maximum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                object_id=object_id,
                face_id=face_id,
                wave=wave,
                min_angle=min_angle,
                max_angle=max_angle,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        object_id: int | None = None,
        face_id: int | None = None,
        wave: Wavelength | int | str | None = None,
        min_angle: float | None = None,
        max_angle: float | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        object_id : int
            Object at which the analysis is to be evaluated. This can be an integer corresponding
            to the object number.

            Default: None, meaning this setting will not be updated.

        face_id : int
            Face at which the analysis is to be evaluated. This can be an integer corresponding
            to the face number.

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | int | str
            Wavelength used in the calculation. This can be a :class:`.Wavelength` instance,
            an integer corresponding to the wavelength number, or a string corresponding to a
            wavelength alias / name.

            Default: None, meaning this setting will not be updated.

        min_angle : float
            Minimum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, meaning this setting will not be updated.

        max_angle : float
            Maximum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, meaning this setting will not be updated.
        """
        try:
            with super().temp_settings(
                lock=lock,
                **filter_none_to_dict(
                    object_id=object_id,
                    face_id=face_id,
                    wave=wave,
                    min_angle=min_angle,
                    max_angle=max_angle,
                ),
            ) as settings_view:
                yield settings_view
        except ValueError:
            logger.warning(
                "The original settings contain invalid values that cannot be set via the API. "
                "Use ZOSAPI original Reset() method instead."
            )

            settings = self.TheAnalysis.GetSettings()
            settings.Reset()


class BaseSEQRTAWavelengthAnalysis(Analysis[T_Out]):
    """Base class for coating RTA analyses."""

    _setting_metadata = {
        "surf": _SURF_SETTING_INFO,
        "min_wave": _SettingInfo("MinWavelength", validator=_validate_wave, converter=_convert_wave),
        "max_wave": _SettingInfo("MaxWavelength", validator=_validate_wave, converter=_convert_wave),
        "angle": _SettingInfo("Angle", validator=_validate_angle, converter=_convert_angle),
    }

    _only_enabled_for = "seq"

    @property
    def surf(self) -> Surface:
        """Which surface is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | int | str):
        self.settings_view.surf = value

    @property
    def min_wave(self) -> float:
        """Minimum wavelength used in the calculation."""
        return self.settings_view.min_wave

    @min_wave.setter
    def min_wave(self, value: float):
        self.settings_view.min_wave = value

    @property
    def max_wave(self) -> float:
        """Maximum wavelength used in the calculation."""
        return self.settings_view.max_wave

    @max_wave.setter
    def max_wave(self, value: float):
        self.settings_view.max_wave = value

    @property
    def angle(self) -> float:
        """Minimum angle of incidence evaluated."""
        return self.settings_view.angle

    @angle.setter
    def angle(self, value: float):
        self.settings_view.angle = value

    @property
    def wave_range(self) -> tuple[float, float]:
        """Range of wavelengths evaluated."""
        return self.min_wave, self.max_wave

    @wave_range.setter
    def wave_range(self, value: tuple[float, float]):
        min_wave, max_wave = value
        self.min_wave = min_wave
        self.max_wave = max_wave

    def _rta_base_run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str | None = None,
        min_wave: float | None = None,
        max_wave: float | None = None,
        angle: float | None = None,
        **_,
    ):
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                min_wave=min_wave,
                max_wave=max_wave,
                angle=angle,
            ),
        )

        settings_cache = self.get_last_settings()

        if settings_cache["min_wave"] > settings_cache["max_wave"]:
            raise ValueError(
                f"min_wave should be less than or equal to max_wave, "
                f"but got min_wave={settings_cache['min_wave']} "
                f"and max_wave={settings_cache['max_wave']}"
            )

        stg_surf: Surface = settings_cache["surf"]

        meta = SEQRTAWavelengthExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_surf.get_basic_info(),
            angle=settings_cache["angle"],
        )

        return TheResults, meta, name

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str | None = None,
        min_wave: float | None = None,
        max_wave: float | None = None,
        angle: float | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the analysis is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not be updated.

        min_wave : float
            Minimum wavelength used in the calculation.

            Default: None, meaning this setting will not be updated.

        max_wave : float
            Maximum wavelength used in the calculation.

            Default: None, meaning this setting will not be updated.

        angle : float
            Angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                surf=surf,
                min_wave=min_wave,
                max_wave=max_wave,
                angle=angle,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str | None = None,
        min_wave: float | None = None,
        max_wave: float | None = None,
        angle: float | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the analysis is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not be updated.

        min_wave : float
            Minimum wavelength used in the calculation.

            Default: None, meaning this setting will not be updated.

        max_wave : float
            Maximum wavelength used in the calculation.

            Default: None, meaning this setting will not be updated.

        angle : float
            Angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, meaning this setting will not be updated.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                surf=surf,
                min_wave=min_wave,
                max_wave=max_wave,
                angle=angle,
            ),
        ) as settings_view:
            yield settings_view


class BaseNSCRTAWavelengthAnalysis(Analysis[T_Out]):
    """Base class for coating RTA analyses."""

    _setting_metadata = {
        "object_id": _SettingInfo("ObjectNumber", validator=_validate_object_id, converter=_convert_object_id),
        "face_id": _SettingInfo("FaceNumber", validator=_validate_face_id, converter=_convert_face_id),
        "min_wave": _SettingInfo("MinWavelength", validator=_validate_wave, converter=_convert_wave),
        "max_wave": _SettingInfo("MaxWavelength", validator=_validate_wave, converter=_convert_wave),
        "angle": _SettingInfo("Angle", validator=_validate_angle, converter=_convert_angle),
    }

    _only_enabled_for = "nsc"

    @property
    def object_id(self) -> int:
        """Object ID for which to compute the reflection vs angle data."""
        return self.settings_view.object_id

    @object_id.setter
    def object_id(self, value: int):
        self.settings_view.object_id = value

    @property
    def face_id(self) -> int:
        """Face ID for which to compute the reflection vs angle data."""
        return self.settings_view.face_id

    @face_id.setter
    def face_id(self, value: int):
        self.settings_view.face_id = value

    @property
    def min_wave(self) -> float:
        """Minimum wavelength used in the calculation."""
        return self.settings_view.min_wave

    @min_wave.setter
    def min_wave(self, value: float):
        self.settings_view.min_wave = value

    @property
    def max_wave(self) -> float:
        """Maximum wavelength used in the calculation."""
        return self.settings_view.max_wave

    @max_wave.setter
    def max_wave(self, value: float):
        self.settings_view.max_wave = value

    @property
    def angle(self) -> float:
        """Minimum angle of incidence evaluated."""
        return self.settings_view.angle

    @angle.setter
    def angle(self, value: float):
        self.settings_view.angle = value

    @property
    def wave_range(self) -> tuple[float, float]:
        """Range of wavelengths evaluated."""
        return self.min_wave, self.max_wave

    @wave_range.setter
    def wave_range(self, value: tuple[float, float]):
        min_wave, max_wave = value
        self.min_wave = min_wave
        self.max_wave = max_wave

    def _rta_base_run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int | None = None,
        face_id: int | None = None,
        min_wave: float | None = None,
        max_wave: float | None = None,
        angle: float | None = None,
        **_,
    ):
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                object_id=object_id,
                face_id=face_id,
                min_wave=min_wave,
                max_wave=max_wave,
                angle=angle,
            ),
        )

        settings_cache = self.get_last_settings()

        if settings_cache["min_wave"] > settings_cache["max_wave"]:
            raise ValueError(
                f"min_wave should be less than or equal to max_wave, "
                f"but got min_wave={settings_cache['min_wave']} "
                f"and max_wave={settings_cache['max_wave']}"
            )

        meta = NSCRTAWavelengthExecMetadata(
            **base_meta.asdict(),
            object_id=settings_cache["object_id"],
            face_id=settings_cache["face_id"],
            angle=settings_cache["angle"],
        )

        return TheResults, meta, name

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        object_id: int | None = None,
        face_id: int | None = None,
        min_wave: float | None = None,
        max_wave: float | None = None,
        angle: float | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        object_id : int
            Object at which the analysis is to be evaluated. This can be an integer corresponding
            to the object number.

            Default: None, meaning this setting will not be updated.

        face_id : int
            Face at which the analysis is to be evaluated. This can be an integer corresponding
            to the face number.

            Default: None, meaning this setting will not be updated.

        min_wave : float
            Minimum wavelength used in the calculation.

            Default: None, meaning this setting will not be updated.

        max_wave : float
            Maximum wavelength used in the calculation.

            Default: None, meaning this setting will not be updated.

        angle : float
            Angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                object_id=object_id,
                face_id=face_id,
                min_wave=min_wave,
                max_wave=max_wave,
                angle=angle,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        object_id: int | None = None,
        face_id: int | None = None,
        min_wave: float | None = None,
        max_wave: float | None = None,
        angle: float | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        object_id : int
            Object at which the analysis is to be evaluated. This can be an integer corresponding
            to the object number.

            Default: None, meaning this setting will not be updated.

        face_id : int
            Face at which the analysis is to be evaluated. This can be an integer corresponding
            to the face number.

            Default: None, meaning this setting will not be updated.

        min_wave : float
            Minimum wavelength used in the calculation.

            Default: None, meaning this setting will not be updated.

        max_wave : float
            Maximum wavelength used in the calculation.

            Default: None, meaning this setting will not be updated.

        angle : float
            Angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, meaning this setting will not be updated.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                object_id=object_id,
                face_id=face_id,
                min_wave=min_wave,
                max_wave=max_wave,
                angle=angle,
            ),
        ) as settings_view:
            yield settings_view


class SEQReflectionVsAngleAnalysis(BaseSEQRTAAngleAnalysis[SEQReflectionVsAngleOutput]):
    """Class for reflection vs angle output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Construct reflection vs angle analysis."""
        super().__init__(AnalysisType.ReflectionvsAngle, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        min_angle: float | None = None,
        max_angle: float | None = None,
        **_,
    ) -> SEQReflectionVsAngleOutput:
        """Execute the Reflection vs Angle analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            Name for this analysis run. Default: None.

        show_progress : bool
            If True, a progress indicator is shown during execution. Default: False.

        surf : :class:`.Surface` | int | str
            Surface at which the analysis is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, such that the current value as given by
            :attr:`.SEQReflectionVsAngleAnalysis.surf` is used.

        wave : :class:`.Wavelength` | int | str
            Wavelength used in the calculation. This can be a :class:`.Wavelength` instance,
            an integer corresponding to the wavelength number, or a string corresponding to a
            wavelength alias / name.

            Default: None, such that the current value as given by
            :attr:`.SEQReflectionVsAngleAnalysis.wave` is used.

        min_angle : float
            Minimum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, such that the current value as given by
            :attr:`.SEQReflectionVsAngleAnalysis.min_angle` is used.

        max_angle : float
            Maximum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, such that the current value as given by
            :attr:`.SEQReflectionVsAngleAnalysis.max_angle` is used.

        Returns
        -------
        out : :class:`.SEQReflectionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            surf=surf,
            wave=wave,
            min_angle=min_angle,
            max_angle=max_angle,
            **_,
        )

        return SEQReflectionVsAngleOutput(TheResults, meta, name=name)


class SEQTransmissionVsAngleAnalysis(BaseSEQRTAAngleAnalysis[SEQTransmissionVsAngleOutput]):
    """Class for transmission vs angle output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Construct transmission vs angle analysis."""
        super().__init__(AnalysisType.TransmissionvsAngle, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        min_angle: float | None = None,
        max_angle: float | None = None,
        **_,
    ) -> SEQTransmissionVsAngleOutput:
        """Execute the Transmission vs Angle analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            Name for this analysis run. Default: None.

        show_progress : bool
            If True, a progress indicator is shown during execution. Default: False.

        surf : :class:`.Surface` | int | str
            Surface at which the analysis is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, such that the current value as given by
            :attr:`.SEQTransmissionVsAngleAnalysis.surf` is used.

        wave : :class:`.Wavelength` | int | str
            Wavelength used in the calculation. This can be a :class:`.Wavelength` instance,
            an integer corresponding to the wavelength number, or a string corresponding to a
            wavelength alias / name.

            Default: None, such that the current value as given by
            :attr:`.SEQTransmissionVsAngleAnalysis.wave` is used.

        min_angle : float
            Minimum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, such that the current value as given by
            :attr:`.SEQTransmissionVsAngleAnalysis.min_angle` is used.

        max_angle : float
            Maximum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, such that the current value as given by
            :attr:`.SEQTransmissionVsAngleAnalysis.max_angle` is used.

        Returns
        -------
        out : :class:`.SEQTransmissionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            surf=surf,
            wave=wave,
            min_angle=min_angle,
            max_angle=max_angle,
            **_,
        )

        return SEQTransmissionVsAngleOutput(TheResults, meta, name=name)


class SEQAbsorptionVsAngleAnalysis(BaseSEQRTAAngleAnalysis[SEQAbsorptionVsAngleOutput]):
    """Class for absorption vs angle output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Construct absorption vs angle analysis."""
        super().__init__(AnalysisType.AbsorptionvsAngle, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        min_angle: float | None = None,
        max_angle: float | None = None,
        **_,
    ) -> SEQAbsorptionVsAngleOutput:
        """Execute the Absorption vs Angle analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            Name for this analysis run. Default: None.

        show_progress : bool
            If True, a progress indicator is shown during execution. Default: False.

        surf : :class:`.Surface` | int | str
            Surface at which the analysis is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, such that the current value as given by
            :attr:`.SEQAbsorptionVsAngleAnalysis.surf` is used.

        wave : :class:`.Wavelength` | int | str
            Wavelength used in the calculation. This can be a :class:`.Wavelength` instance,
            an integer corresponding to the wavelength number, or a string corresponding to a
            wavelength alias / name.

            Default: None, such that the current value as given by
            :attr:`.SEQAbsorptionVsAngleAnalysis.wave` is used.

        min_angle : float
            Minimum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, such that the current value as given by
            :attr:`.SEQAbsorptionVsAngleAnalysis.min_angle` is used.

        max_angle : float
            Maximum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, such that the current value as given by
            :attr:`.SEQAbsorptionVsAngleAnalysis.max_angle` is used.

        Returns
        -------
        out : :class:`.SEQAbsorptionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            surf=surf,
            wave=wave,
            min_angle=min_angle,
            max_angle=max_angle,
            **_,
        )

        return SEQAbsorptionVsAngleOutput(TheResults, meta, name=name)


class SEQReflectionVsWavelengthAnalysis(BaseSEQRTAWavelengthAnalysis[SEQReflectionVsWavelengthOutput]):
    """Class for reflection vs wavelength output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Construct reflection vs wavelength analysis."""
        super().__init__(AnalysisType.ReflectionvsWavelength, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str | None = None,
        min_wave: float | None = None,
        max_wave: float | None = None,
        angle: float | None = None,
        **_,
    ) -> SEQReflectionVsWavelengthOutput:
        """Execute the Reflection vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            Name for this analysis run. Default: None.

        show_progress : bool
            If True, a progress indicator is shown during execution. Default: False.

        surf : :class:`.Surface` | int | str
            Surface at which the analysis is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, such that the current value as given by
            :attr:`.SEQReflectionVsWavelengthAnalysis.surf` is used.

        min_wave : float
            Minimum wavelength in micrometers to evaluate. Must be non-negative.

            Default: None, such that the current value as given by
            :attr:`.SEQReflectionVsWavelengthAnalysis.min_wave` is used.

        max_wave : float
            Maximum wavelength in micrometers to evaluate. Must be non-negative.

            Default: None, such that the current value as given by
            :attr:`.SEQReflectionVsWavelengthAnalysis.max_wave` is used.

        angle : float
            Angle of incidence in degrees to evaluate. Must be in [-90, 90].

            Default: None, such that the current value as given by
            :attr:`.SEQReflectionVsWavelengthAnalysis.angle` is used.

        Returns
        -------
        out : :class:`.SEQReflectionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            surf=surf,
            min_wave=min_wave,
            max_wave=max_wave,
            angle=angle,
            **_,
        )

        return SEQReflectionVsWavelengthOutput(TheResults, meta, name=name)


class SEQTransmissionVsWavelengthAnalysis(BaseSEQRTAWavelengthAnalysis[SEQTransmissionVsWavelengthOutput]):
    """Class for transmission vs wavelength output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Construct transmission vs wavelength analysis."""
        super().__init__(AnalysisType.TransmissionvsWavelength, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str | None = None,
        min_wave: float | None = None,
        max_wave: float | None = None,
        angle: float | None = None,
        **_,
    ) -> SEQTransmissionVsWavelengthOutput:
        """Execute the Transmission vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            Name for this analysis run. Default: None.

        show_progress : bool
            If True, a progress indicator is shown during execution. Default: False.

        surf : :class:`.Surface` | int | str
            Surface at which the analysis is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, such that the current value as given by
            :attr:`.SEQTransmissionVsWavelengthAnalysis.surf` is used.

        min_wave : float
            Minimum wavelength in micrometers to evaluate. Must be non-negative.

            Default: None, such that the current value as given by
            :attr:`.SEQTransmissionVsWavelengthAnalysis.min_wave` is used.

        max_wave : float
            Maximum wavelength in micrometers to evaluate. Must be non-negative.

            Default: None, such that the current value as given by
            :attr:`.SEQTransmissionVsWavelengthAnalysis.max_wave` is used.

        angle : float
            Angle of incidence in degrees to evaluate. Must be in [-90, 90].

            Default: None, such that the current value as given by
            :attr:`.SEQTransmissionVsWavelengthAnalysis.angle` is used.

        Returns
        -------
        out : :class:`.SEQTransmissionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            surf=surf,
            min_wave=min_wave,
            max_wave=max_wave,
            angle=angle,
            **_,
        )

        return SEQTransmissionVsWavelengthOutput(TheResults, meta, name=name)


class SEQAbsorptionVsWavelengthAnalysis(BaseSEQRTAWavelengthAnalysis[SEQAbsorptionVsWavelengthOutput]):
    """Class for absorption vs wavelength output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Construct absorption vs wavelength analysis."""
        super().__init__(AnalysisType.AbsorptionvsWavelength, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str | None = None,
        min_wave: float | None = None,
        max_wave: float | None = None,
        angle: float | None = None,
        **_,
    ) -> SEQAbsorptionVsWavelengthOutput:
        """Execute the Absorption vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            Name for this analysis run. Default: None.

        show_progress : bool
            If True, a progress indicator is shown during execution. Default: False.

        surf : :class:`.Surface` | int | str
            Surface at which the analysis is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, such that the current value as given by
            :attr:`.SEQAbsorptionVsWavelengthAnalysis.surf` is used.

        min_wave : float
            Minimum wavelength in micrometers to evaluate. Must be non-negative.

            Default: None, such that the current value as given by
            :attr:`.SEQAbsorptionVsWavelengthAnalysis.min_wave` is used.

        max_wave : float
            Maximum wavelength in micrometers to evaluate. Must be non-negative.

            Default: None, such that the current value as given by
            :attr:`.SEQAbsorptionVsWavelengthAnalysis.max_wave` is used.

        angle : float
            Angle of incidence in degrees to evaluate. Must be in [-90, 90].

            Default: None, such that the current value as given by
            :attr:`.SEQAbsorptionVsWavelengthAnalysis.angle` is used.

        Returns
        -------
        out : :class:`.SEQAbsorptionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            surf=surf,
            min_wave=min_wave,
            max_wave=max_wave,
            angle=angle,
            **_,
        )

        return SEQAbsorptionVsWavelengthOutput(TheResults, meta, name=name)


class NSCReflectionVsAngleAnalysis(BaseNSCRTAAngleAnalysis[NSCReflectionVsAngleOutput]):
    """Class for reflection vs angle output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Construct reflection vs angle analysis."""
        super().__init__(AnalysisType.ReflectionvsAngle, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int | None = None,
        face_id: int | None = None,
        wave: Wavelength | int | str | None = None,
        min_angle: float | None = None,
        max_angle: float | None = None,
        **_,
    ) -> NSCReflectionVsAngleOutput:
        """Execute the Reflection vs Angle analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            Name for this analysis run. Default: None.

        show_progress : bool
            If True, a progress indicator is shown during execution. Default: False.

        object_id : int | None
            ID of the object at which the analysis is to be evaluated. This can be an integer
            corresponding to the object number.

            Default: None, such that the current value as given by
            :attr:`.NSCReflectionVsAngleAnalysis.object_id` is used.

        face_id : int | None
            ID of the face at which the analysis is to be evaluated. This can be an integer
            corresponding to the face number.

            Default: None, such that the current value as given by
            :attr:`.NSCReflectionVsAngleAnalysis.face_id` is used.

        wave : :class:`.Wavelength` | int | str
            Wavelength used in the calculation. This can be a :class:`.Wavelength` instance,
            an integer corresponding to the wavelength number, or a string corresponding to a
            wavelength alias / name.

            Default: None, such that the current value as given by
            :attr:`.NSCReflectionVsAngleAnalysis.wave` is used.

        min_angle : float
            Minimum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, such that the current value as given by
            :attr:`.NSCReflectionVsAngleAnalysis.min_angle` is used.

        max_angle : float
            Maximum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, such that the current value as given by
            :attr:`.NSCReflectionVsAngleAnalysis.max_angle` is used.

        Returns
        -------
        out : :class:`.NSCReflectionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            object_id=object_id,
            face_id=face_id,
            wave=wave,
            min_angle=min_angle,
            max_angle=max_angle,
            **_,
        )

        return NSCReflectionVsAngleOutput(TheResults, meta, name=name)


class NSCTransmissionVsAngleAnalysis(BaseNSCRTAAngleAnalysis[NSCTransmissionVsAngleOutput]):
    """Class for transmission vs angle output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Construct transmission vs angle analysis."""
        super().__init__(AnalysisType.TransmissionvsAngle, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int | None = None,
        face_id: int | None = None,
        wave: Wavelength | int | str | None = None,
        min_angle: float | None = None,
        max_angle: float | None = None,
        **_,
    ) -> NSCTransmissionVsAngleOutput:
        """Execute the Transmission vs Angle analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            Name for this analysis run. Default: None.

        show_progress : bool
            If True, a progress indicator is shown during execution. Default: False.

        object_id : int | None
            ID of the object at which the analysis is to be evaluated. This can be an integer
            corresponding to the object number.

            Default: None, such that the current value as given by
            :attr:`.NSCTransmissionVsAngleAnalysis.object_id` is used.

        face_id : int | None
            ID of the face at which the analysis is to be evaluated. This can be an integer
            corresponding to the face number.

            Default: None, such that the current value as given by
            :attr:`.NSCTransmissionVsAngleAnalysis.face_id` is used.

        wave : :class:`.Wavelength` | int | str
            Wavelength used in the calculation. This can be a :class:`.Wavelength` instance,
            an integer corresponding to the wavelength number, or a string corresponding to a
            wavelength alias / name.

            Default: None, such that the current value as given by
            :attr:`.NSCTransmissionVsAngleAnalysis.wave` is used.

        min_angle : float
            Minimum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, such that the current value as given by
            :attr:`.NSCTransmissionVsAngleAnalysis.min_angle` is used.

        max_angle : float
            Maximum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, such that the current value as given by
            :attr:`.NSCTransmissionVsAngleAnalysis.max_angle` is used.

        Returns
        -------
        out : :class:`.NSCTransmissionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            object_id=object_id,
            face_id=face_id,
            wave=wave,
            min_angle=min_angle,
            max_angle=max_angle,
            **_,
        )

        return NSCTransmissionVsAngleOutput(TheResults, meta, name=name)


class NSCAbsorptionVsAngleAnalysis(BaseNSCRTAAngleAnalysis[NSCAbsorptionVsAngleOutput]):
    """Class for absorption vs angle output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Construct absorption vs angle analysis."""
        super().__init__(AnalysisType.AbsorptionvsAngle, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int | None = None,
        face_id: int | None = None,
        wave: Wavelength | int | str | None = None,
        min_angle: float | None = None,
        max_angle: float | None = None,
        **_,
    ) -> NSCAbsorptionVsAngleOutput:
        """Execute the Absorption vs Angle analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            Name for this analysis run. Default: None.

        show_progress : bool
            If True, a progress indicator is shown during execution. Default: False.

        object_id : int | None
            ID of the object at which the analysis is to be evaluated. This can be an integer
            corresponding to the object number.

            Default: None, such that the current value as given by
            :attr:`.NSCAbsorptionVsAngleAnalysis.object_id` is used.

        face_id : int | None
            ID of the face at which the analysis is to be evaluated. This can be an integer
            corresponding to the face number.

            Default: None, such that the current value as given by
            :attr:`.NSCAbsorptionVsAngleAnalysis.face_id` is used.

        wave : :class:`.Wavelength` | int | str
            Wavelength used in the calculation. This can be a :class:`.Wavelength` instance,
            an integer corresponding to the wavelength number, or a string corresponding to a
            wavelength alias / name.

            Default: None, such that the current value as given by
            :attr:`.NSCAbsorptionVsAngleAnalysis.wave` is used.

        min_angle : float
            Minimum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, such that the current value as given by
            :attr:`.NSCAbsorptionVsAngleAnalysis.min_angle` is used.

        max_angle : float
            Maximum angle of incidence in degrees to evaluate. Must be in [0, 90].

            Default: None, such that the current value as given by
            :attr:`.NSCAbsorptionVsAngleAnalysis.max_angle` is used.

        Returns
        -------
        out : :class:`.NSCAbsorptionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            object_id=object_id,
            face_id=face_id,
            wave=wave,
            min_angle=min_angle,
            max_angle=max_angle,
            **_,
        )

        return NSCAbsorptionVsAngleOutput(TheResults, meta, name=name)


class NSCReflectionVsWavelengthAnalysis(BaseNSCRTAWavelengthAnalysis[NSCReflectionVsWavelengthOutput]):
    """Class for reflection vs wavelength output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Construct reflection vs wavelength analysis."""
        super().__init__(AnalysisType.ReflectionvsWavelength, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int | None = None,
        face_id: int | None = None,
        min_wave: float | None = None,
        max_wave: float | None = None,
        angle: float | None = None,
        **_,
    ) -> NSCReflectionVsWavelengthOutput:
        """Execute the Reflection vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            Name for this analysis run. Default: None.

        show_progress : bool
            If True, a progress indicator is shown during execution. Default: False.

        object_id : int | None
            ID of the object at which the analysis is to be evaluated. This can be an integer corresponding
            to the object number.

            Default: None, such that the current value as given by
            :attr:`.SEQReflectionVsWavelengthAnalysis.object_id` is used.

        face_id : int | None
            ID of the face at which the analysis is to be evaluated. This can be an integer corresponding
            to the face number.

            Default: None, such that the current value as given by
            :attr:`.SEQReflectionVsWavelengthAnalysis.face_id` is used.

        min_wave : float
            Minimum wavelength in micrometers to evaluate. Must be non-negative.

            Default: None, such that the current value as given by
            :attr:`.SEQReflectionVsWavelengthAnalysis.min_wave` is used.

        max_wave : float
            Maximum wavelength in micrometers to evaluate. Must be non-negative.

            Default: None, such that the current value as given by
            :attr:`.SEQReflectionVsWavelengthAnalysis.max_wave` is used.

        angle : float
            Angle of incidence in degrees to evaluate. Must be in [-90, 90].

            Default: None, such that the current value as given by
            :attr:`.SEQReflectionVsWavelengthAnalysis.angle` is used.

        Returns
        -------
        out : :class:`.NSCReflectionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            object_id=object_id,
            face_id=face_id,
            min_wave=min_wave,
            max_wave=max_wave,
            angle=angle,
            **_,
        )

        return NSCReflectionVsWavelengthOutput(TheResults, meta, name=name)


class NSCTransmissionVsWavelengthAnalysis(BaseNSCRTAWavelengthAnalysis[NSCTransmissionVsWavelengthOutput]):
    """Class for transmission vs wavelength output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Construct transmission vs wavelength analysis."""
        super().__init__(AnalysisType.TransmissionvsWavelength, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int | None = None,
        face_id: int | None = None,
        min_wave: float | None = None,
        max_wave: float | None = None,
        angle: float | None = None,
        **_,
    ) -> NSCTransmissionVsWavelengthOutput:
        """Execute the Transmission vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            Name for this analysis run. Default: None.

        show_progress : bool
            If True, a progress indicator is shown during execution. Default: False.

        object_id : int | None
            ID of the object at which the analysis is to be evaluated. This can be an integer
            corresponding to the object ID.

            Default: None, such that the current value as given by
            :attr:`.SEQTransmissionVsWavelengthAnalysis.object_id` is used.

        face_id : int | None
            ID of the face at which the analysis is to be evaluated. This can be an integer
            corresponding to the face ID.

            Default: None, such that the current value as given by
            :attr:`.SEQTransmissionVsWavelengthAnalysis.face_id` is used.

        min_wave : float
            Minimum wavelength in micrometers to evaluate. Must be non-negative.

            Default: None, such that the current value as given by
            :attr:`.SEQTransmissionVsWavelengthAnalysis.min_wave` is used.

        max_wave : float
            Maximum wavelength in micrometers to evaluate. Must be non-negative.

            Default: None, such that the current value as given by
            :attr:`.SEQTransmissionVsWavelengthAnalysis.max_wave` is used.

        angle : float
            Angle of incidence in degrees to evaluate. Must be in [-90, 90].

            Default: None, such that the current value as given by
            :attr:`.SEQTransmissionVsWavelengthAnalysis.angle` is used.

        Returns
        -------
        out : :class:`.NSCTransmissionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            object_id=object_id,
            face_id=face_id,
            min_wave=min_wave,
            max_wave=max_wave,
            angle=angle,
            **_,
        )

        return NSCTransmissionVsWavelengthOutput(TheResults, meta, name=name)


class NSCAbsorptionVsWavelengthAnalysis(BaseNSCRTAWavelengthAnalysis[NSCAbsorptionVsWavelengthOutput]):
    """Class for absorption vs wavelength output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Construct absorption vs wavelength analysis."""
        super().__init__(AnalysisType.AbsorptionvsWavelength, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        object_id: int | None = None,
        face_id: int | None = None,
        min_wave: float | None = None,
        max_wave: float | None = None,
        angle: float | None = None,
        **_,
    ) -> NSCAbsorptionVsWavelengthOutput:
        """Execute the Absorption vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        name : str | None
            Name for this analysis run. Default: None.

        show_progress : bool
            If True, a progress indicator is shown during execution. Default: False.

        object_id : int | None
            ID of the object at which the analysis is to be evaluated. This can be an integer
            corresponding to the object ID.

            Default: None, such that the current value as given by
            :attr:`.SEQAbsorptionVsWavelengthAnalysis.object_id` is used.

        face_id : int | None
            ID of the face at which the analysis is to be evaluated. This can be an integer
            corresponding to the face ID.

            Default: None, such that the current value as given by
            :attr:`.SEQAbsorptionVsWavelengthAnalysis.face_id` is used.

        min_wave : float
            Minimum wavelength in micrometers to evaluate. Must be non-negative.

            Default: None, such that the current value as given by
            :attr:`.SEQAbsorptionVsWavelengthAnalysis.min_wave` is used.

        max_wave : float
            Maximum wavelength in micrometers to evaluate. Must be non-negative.

            Default: None, such that the current value as given by
            :attr:`.SEQAbsorptionVsWavelengthAnalysis.max_wave` is used.

        angle : float
            Angle of incidence in degrees to evaluate. Must be in [-90, 90].

            Default: None, such that the current value as given by
            :attr:`.SEQAbsorptionVsWavelengthAnalysis.angle` is used.

        Returns
        -------
        out : :class:`.NSCAbsorptionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, meta, name = self._rta_base_run(
            name=name,
            show_progress=show_progress,
            object_id=object_id,
            face_id=face_id,
            min_wave=min_wave,
            max_wave=max_wave,
            angle=angle,
            **_,
        )

        return NSCAbsorptionVsWavelengthOutput(TheResults, meta, name=name)
