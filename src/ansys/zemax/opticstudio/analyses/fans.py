"""Aberration fan analysis classes."""

from contextlib import contextmanager
from typing import Iterable, Literal

from .._setting_info import (
    _FIELD_SETTING_INFO,
    _SURF_SETTING_INFO,
    _WAVE_SETTING_INFO,
    _SettingInfo,
)
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.fans import (
    OpdFanExecMetadata,
    OpticalPathFanOutput,
    PupilAbberationFanOutput,
    PupilAberrFanExecMetadata,
    RayFanExecMetadata,
    RayFanOutput,
)
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities.misc import filter_none_to_dict
from .analysis import Analysis


class BaseFanAnalysis(Analysis):
    """Base class for aberration fan analysis types."""

    _setting_metadata = {
        "field": _FIELD_SETTING_INFO,
        "wave": _WAVE_SETTING_INFO,
        "num_rays": _SettingInfo("NumberOfRays"),
        "vignette_pupil": _SettingInfo("VignettedPupil"),
        "check_aper": _SettingInfo("CheckApertures"),
    }

    _only_enabled_for = "seq"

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
    def num_rays(self) -> int:
        """Number of rays traced per quadrant."""
        return self.settings_view.num_rays

    @num_rays.setter
    def num_rays(self, value: int):
        self.settings_view.num_rays = value

    @property
    def vignette_pupil(self) -> bool:
        """Whether the pupil data will be scaled to the unvignetted pupil."""
        return self.settings_view.vignette_pupil

    @vignette_pupil.setter
    def vignette_pupil(self, value: bool):
        self.settings_view.vignette_pupil = value

    @property
    def check_aper(self) -> bool:
        """Whether to check if rays pass all surface apertures."""
        return self.settings_view.check_aper

    @check_aper.setter
    def check_aper(self, value: bool):
        self.settings_view.check_aper = value


##### Optical Path Difference #####


class OpticalPathFanAnalysis(BaseFanAnalysis):
    """A sequential mode OPD Fan analysis."""

    _setting_metadata = {
        **BaseFanAnalysis._setting_metadata,
        "surf": _SURF_SETTING_INFO,
    }

    def __init__(self, opsys=None):
        """Construct the OPD Fan analysis."""
        super().__init__(AnalysisType.OpticalPathFan, opsys)

    @property
    def surf(self) -> Surface:
        """Surface at which OPD is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | int | str):
        self.settings_view.surf = value

    @Task._wraps_run
    def run(
        self,
        key: str = None,
        label: str = None,
        show_progress: bool = False,
        surf: Surface | int | str = None,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        num_rays: int = None,
        vignette_pupil: bool = None,
        check_aper: bool = None,
    ) -> OpticalPathFanOutput:
        """Execute the OPD Fan analysis with the specified settings.

        Parameters
        ----------
        key : str | None
            See :meth:`.Task.run`.

        label : str | None
            See :meth:`.Task.run`.

        surf : :class:`.Surface` | int | str
            Surface at which the OPD is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, such that the current value as given by :attr:`.OpticalPathFanAnalysis.surf` is used.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, such that the current value as given by :attr:`.OpticalPathFanAnalysis.field` is used.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, such that the current value as given by :attr:`.OpticalPathFanAnalysis.wave` is used.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, such that the current value as given by :attr:`.OpticalPathFanAnalysis.num_rays` is used.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, such that the current value as given by :attr:`.OpticalPathFanAnalysis.vignette_pupil`
            is used.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: None, such that the current value as given by :attr:`.OpticalPathFanAnalysis.check_aper` is used.

        Returns
        -------
        out : :class:`.OpticalPathFanOutput`
            An object containing the results from the analysis execution.
        """
        settings_cache = {"surf": None, "field": None, "wave": None}
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            settings_cache=settings_cache,
            **filter_none_to_dict(
                surf=surf,
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
            ),
        )

        surf: Surface = settings_cache["surf"]
        field: Field | Literal["all"] = settings_cache["field"]
        wave: Wavelength | Literal["all"] = settings_cache["wave"]

        meta = OpdFanExecMetadata(
            **base_meta.asdict(),
            fields=(
                {fld.name: fld.getdata() for fld in self.opsys.system_data.fields}
                if field == "all"
                else {field.name: field.getdata()}
            ),
            waves=(
                {wav.name: wav.getdata() for wav in self.opsys.system_data.wavelengths}
                if wave == "all"
                else {wave.name: wave.getdata()}
            ),
            surf_info=surf.get_basic_info(),
        )
        return OpticalPathFanOutput(TheResults, meta, key=key, label=label)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str = None,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        num_rays: int = None,
        vignette_pupil: bool = None,
        check_aper: bool = None,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the OPD Fan analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the OPD is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, meaning this setting will not updated.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, meaning this setting will not updated.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, meaning this setting will not updated.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, meaning this setting will not updated.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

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
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str = None,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        num_rays: int = None,
        vignette_pupil: bool = None,
        check_aper: bool = None,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the OPD is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, meaning this setting will not updated.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, meaning this setting will not updated.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, meaning this setting will not updated.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, meaning this setting will not updated.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: None, meaning this setting will not updated.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                surf=surf,
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
            ),
        ):
            yield


##### Pupil Aberration #####


class PupilAberrationFanAnalysis(BaseFanAnalysis):
    """A sequential mode Pupil Aberration Fan analysis."""

    def __init__(self, opsys=None):
        """Construct the OPD Fan analysis."""
        super().__init__(AnalysisType.PupilAberrationFan, opsys)

    @Task._wraps_run
    def run(
        self,
        key: str = None,
        label: str = None,
        show_progress: bool = False,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        num_rays: int = None,
        vignette_pupil: bool = None,
        check_aper: bool = None,
    ) -> PupilAbberationFanOutput:
        """Execute the Pupil Aberration Fan analysis with the specified settings.

        Parameters
        ----------
        key : str | None
            See :meth:`.Task.run`.

        label : str | None
            See :meth:`.Task.run`.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, such that the current value as given by :attr:`.PupilAberrationFanAnalysis.field` is used.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, such that the current value as given by :attr:`.PupilAberrationFanAnalysis.wave` is used.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, such that the current value as given by :attr:`.PupilAberrationFanAnalysis.num_rays`
            is used.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, such that the current value as given by :attr:`.PupilAberrationFanAnalysis.vignette_pupil`
            is used.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: None, such that the current value as given by :attr:`.PupilAberrationFanAnalysis.check_aper`
            is used.

        Returns
        -------
        out : :class:`.PupilAbberationFanOutput`
            An object containing the results from the analysis execution.
        """
        settings_cache = {"field": None, "wave": None}
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            settings_cache=settings_cache,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
            ),
        )

        field: Field | Literal["all"] = settings_cache["field"]
        wave: Wavelength | Literal["all"] = settings_cache["wave"]

        meta = PupilAberrFanExecMetadata(
            **base_meta.asdict(),
            fields=(
                {fld.name: fld.getdata() for fld in self.opsys.system_data.fields}
                if field == "all"
                else {field.name: field.getdata()}
            ),
            waves=(
                {wav.name: wav.getdata() for wav in self.opsys.system_data.wavelengths}
                if wave == "all"
                else {wave.name: wave.getdata()}
            ),
        )
        return PupilAbberationFanOutput(TheResults, meta, key=key, label=label)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        num_rays: int = None,
        vignette_pupil: bool = None,
        check_aper: bool = None,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Pupil Aberration Fan analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, meaning this setting will not updated.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, meaning this setting will not updated.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, meaning this setting will not updated.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, meaning this setting will not updated.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: None, meaning this setting will not updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        num_rays: int = None,
        vignette_pupil: bool = None,
        check_aper: bool = None,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, meaning this setting will not updated.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, meaning this setting will not updated.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, meaning this setting will not updated.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, meaning this setting will not updated.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: None, meaning this setting will not updated.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
            ),
        ):
            yield


##### Ray Aberration #####

_TY_ABERR_COMP_TYPE = Literal["x", "y"]


def _validate_aberr_comp_type(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "x" | "aberration_x":
                return "Aberration_X"
            case "y" | "aberration_y":
                return "Aberration_Y"

    raise ValueError(f"Expected aberration component to be one of: {_TY_ABERR_COMP_TYPE.__args__}")


def _convert_aberr_comp_type(value, *_):
    match value:
        case "Aberration_X":
            return "x"
        case "Aberration_Y":
            return "y"


class RayFanAnalysis(BaseFanAnalysis):
    """A sequential mode Ray Aberration Fan analysis."""

    _setting_metadata = {
        **BaseFanAnalysis._setting_metadata,
        "surf": _SURF_SETTING_INFO,
        "tangential": _SettingInfo(
            "Tangential", validator=_validate_aberr_comp_type, converter=_convert_aberr_comp_type
        ),
        "sagittal": _SettingInfo(
            "Sagittal", validator=_validate_aberr_comp_type, converter=_convert_aberr_comp_type
        ),
    }

    def __init__(self, opsys=None):
        """Construct the Ray Fan analysis."""
        super().__init__(AnalysisType.RayFan, opsys)

    @property
    def surf(self) -> Surface:
        """Surface at which Ray Fan is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | int | str):
        self.settings_view.surf = value

    @property
    def tangential(self) -> _TY_ABERR_COMP_TYPE:
        """Tangential fan aberration component."""
        return self.settings_view.tangential

    @tangential.setter
    def tangential(self, value: _TY_ABERR_COMP_TYPE):
        self.settings_view.tangential = value

    @property
    def sagittal(self) -> _TY_ABERR_COMP_TYPE:
        """Sagittal fan aberration component."""
        return self.settings_view.sagittal

    @sagittal.setter
    def sagittal(self, value: _TY_ABERR_COMP_TYPE):
        self.settings_view.sagittal = value

    @Task._wraps_run
    def run(
        self,
        key: str = None,
        label: str = None,
        show_progress: bool = False,
        surf: Surface | int | str = None,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        num_rays: int = None,
        vignette_pupil: bool = None,
        check_aper: bool = None,
        tangential: _TY_ABERR_COMP_TYPE = None,
        sagittal: _TY_ABERR_COMP_TYPE = None,
    ) -> RayFanOutput:
        """Execute the Ray Aberration Fan analysis with the specified settings.

        Parameters
        ----------
        key : str | None
            See :meth:`.Task.run`.

        label : str | None
            See :meth:`.Task.run`.

        surf : :class:`.Surface` | int | str
            Surface at which the fan is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, such that the current value as given by :attr:`.RayFanAnalysis.surf` is used.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, such that the current value as given by :attr:`.RayFanAnalysis.field` is used.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, such that the current value as given by :attr:`.RayFanAnalysis.wave` is used.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, such that the current value as given by :attr:`.RayFanAnalysis.num_rays` is used.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, such that the current value as given by :attr:`.RayFanAnalysis.vignette_pupil`
            is used.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: None, such that the current value as given by :attr:`.RayFanAnalysis.check_aper` is used.

        tangential : Literal["x", "y"]
            Tangential fan aberration component.

            Default: None, such that the current value as given by :attr:`.RayFanAnalysis.tangential` is used.

        sagittal : Literal["x", "y"]
            Sagittal fan aberration component.

            Default: None, such that the current value as given by :attr:`.RayFanAnalysis.sagittal` is used.

        Returns
        -------
        out : :class:`.RayFanOutput`
            An object containing the results from the analysis execution.
        """
        settings_cache = {
            "surf": None,
            "field": None,
            "wave": None,
            "tangential": None,
            "sagittal": None,
        }
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            settings_cache=settings_cache,
            **filter_none_to_dict(
                surf=surf,
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
                tangential=tangential,
                sagittal=sagittal,
            ),
        )

        surf: Surface = settings_cache["surf"]
        field: Field | Literal["all"] = settings_cache["field"]
        wave: Wavelength | Literal["all"] = settings_cache["wave"]

        meta = RayFanExecMetadata(
            **base_meta.asdict(),
            fields=(
                {fld.name: fld.getdata() for fld in self.opsys.system_data.fields}
                if field == "all"
                else {field.name: field.getdata()}
            ),
            waves=(
                {wav.name: wav.getdata() for wav in self.opsys.system_data.wavelengths}
                if wave == "all"
                else {wave.name: wave.getdata()}
            ),
            surf_info=surf.get_basic_info(),
            tangential=settings_cache["tangential"],
            sagittal=settings_cache["sagittal"],
        )
        return RayFanOutput(TheResults, meta, key=key, label=label)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str = None,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        num_rays: int = None,
        vignette_pupil: bool = None,
        check_aper: bool = None,
        tangential: _TY_ABERR_COMP_TYPE = None,
        sagittal: _TY_ABERR_COMP_TYPE = None,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Ray Aberration Fan analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the fan is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, meaning this setting will not updated.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, meaning this setting will not updated.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, meaning this setting will not updated.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, meaning this setting will not updated.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: None, meaning this setting will not updated.

        tangential : Literal["x", "y"]
            Tangential fan aberration component.

            Default: None, meaning this setting will not updated.

        sagittal : Literal["x", "y"]
            Sagittal fan aberration component.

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
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
                tangential=tangential,
                sagittal=sagittal,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str = None,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        num_rays: int = None,
        vignette_pupil: bool = None,
        check_aper: bool = None,
        tangential: _TY_ABERR_COMP_TYPE = None,
        sagittal: _TY_ABERR_COMP_TYPE = None,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        surf : :class:`.Surface` | int | str
            Surface at which the fan is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, meaning this setting will not updated.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, meaning this setting will not updated.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: None, meaning this setting will not updated.

        vignette_pupil : bool
            Whether the pupil data will be scaled to the unvignetted pupil.

            Default: None, meaning this setting will not updated.

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: None, meaning this setting will not updated.

        tangential : Literal["x", "y"]
            Tangential fan aberration component.

            Default: None, meaning this setting will not updated.

        sagittal : Literal["x", "y"]
            Sagittal fan aberration component.

            Default: None, meaning this setting will not updated.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                surf=surf,
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
                tangential=tangential,
                sagittal=sagittal,
            ),
        ):
            yield
