# pyright: reportReturnType=false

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
    PupilAberrationFanOutput,
    PupilAberrFanExecMetadata,
    RayFanExecMetadata,
    RayFanOutput,
)
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities.misc import filter_none_to_dict
from .analysis import Analysis, T_Out


class BaseFanAnalysis(Analysis[T_Out]):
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


class OpticalPathFanAnalysis(BaseFanAnalysis[OpticalPathFanOutput]):
    """A sequential mode OPD Fan analysis."""

    _setting_metadata = {
        **BaseFanAnalysis._setting_metadata,
        "surf": _SURF_SETTING_INFO,
    }

    def __init__(self, opsys=None, **kwargs):
        """Construct the OPD Fan analysis."""
        super().__init__(AnalysisType.OpticalPathFan, opsys, **kwargs)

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
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str | None = None,
        field: Field | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        **_,
    ) -> OpticalPathFanOutput:
        """Execute the OPD Fan analysis with the specified settings.

        Parameters
        ----------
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

        wave : :class:`.Wavelength` | int | str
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
        from ..opsys.seq import SeqSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]
        stg_field: Field | Literal["all"] = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        meta = OpdFanExecMetadata(
            **base_meta.asdict(),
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
            surf_info=stg_surf.get_basic_info(),
        )
        return OpticalPathFanOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str | None = None,
        field: Field | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        **_,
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

        wave : :class:`.Wavelength` | int | str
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
        surf: Surface | int | str | None = None,
        field: Field | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        **_,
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

        wave : :class:`.Wavelength` | int | str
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
        ) as settings_view:
            yield settings_view


##### Pupil Aberration #####


class PupilAberrationFanAnalysis(BaseFanAnalysis[PupilAberrationFanOutput]):
    """A sequential mode Pupil Aberration Fan analysis."""

    def __init__(self, opsys=None, **kwargs):
        """Construct the OPD Fan analysis."""
        super().__init__(AnalysisType.PupilAberrationFan, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        field: Field | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        **_,
    ) -> PupilAberrationFanOutput:
        """Execute the Pupil Aberration Fan analysis with the specified settings.

        Parameters
        ----------
        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, such that the current value as given by :attr:`.PupilAberrationFanAnalysis.field` is used.

        wave : :class:`.Wavelength` | int | str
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
        out : :class:`.PupilAberrationFanOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.seq import SeqSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_field: Field | Literal["all"] = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        meta = PupilAberrFanExecMetadata(
            **base_meta.asdict(),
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
        )
        return PupilAberrationFanOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        **_,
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

        wave : :class:`.Wavelength` | int | str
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
        field: Field | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        **_,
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

        wave : :class:`.Wavelength` | int | str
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
        ) as settings_view:
            yield settings_view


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


class RayFanAnalysis(BaseFanAnalysis[RayFanOutput]):
    """A sequential mode Ray Aberration Fan analysis."""

    _setting_metadata = {
        **BaseFanAnalysis._setting_metadata,
        "surf": _SURF_SETTING_INFO,
        "tangential": _SettingInfo(
            "Tangential", validator=_validate_aberr_comp_type, converter=_convert_aberr_comp_type
        ),
        "sagittal": _SettingInfo("Sagittal", validator=_validate_aberr_comp_type, converter=_convert_aberr_comp_type),
    }

    def __init__(self, opsys=None, **kwargs):
        """Construct the Ray Fan analysis."""
        super().__init__(AnalysisType.RayFan, opsys, **kwargs)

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
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str | None = None,
        field: Field | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        tangential: _TY_ABERR_COMP_TYPE | None = None,
        sagittal: _TY_ABERR_COMP_TYPE | None = None,
        **_,
    ) -> RayFanOutput:
        """Execute the Ray Aberration Fan analysis with the specified settings.

        Parameters
        ----------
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

        wave : :class:`.Wavelength` | int | str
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
        from ..opsys.seq import SeqSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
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

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]
        stg_field: Field | Literal["all"] = settings_cache["field"]
        stg_wave: Wavelength | Literal["all"] = settings_cache["wave"]

        opsys: SeqSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        meta = RayFanExecMetadata(
            **base_meta.asdict(),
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
            surf_info=stg_surf.get_basic_info(),
            tangential=settings_cache["tangential"],
            sagittal=settings_cache["sagittal"],
        )
        return RayFanOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str | None = None,
        field: Field | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        tangential: _TY_ABERR_COMP_TYPE | None = None,
        sagittal: _TY_ABERR_COMP_TYPE | None = None,
        **_,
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

        wave : :class:`.Wavelength` | int | str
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
        surf: Surface | int | str | None = None,
        field: Field | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        num_rays: int | None = None,
        vignette_pupil: bool | None = None,
        check_aper: bool | None = None,
        tangential: _TY_ABERR_COMP_TYPE | None = None,
        sagittal: _TY_ABERR_COMP_TYPE | None = None,
        **_,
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

        wave : :class:`.Wavelength` | int | str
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
        ) as settings_view:
            yield settings_view
