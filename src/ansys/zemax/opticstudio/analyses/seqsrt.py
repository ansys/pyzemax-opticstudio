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

"""Sequential single ray trace analysis."""

from contextlib import contextmanager
from typing import Iterable, Literal

from .._setting_info import (
    _FieldSettingInfo,
    _SettingInfo,
    _WavelengthSettingInfo,
)
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.seqsrt import SingleRayTraceExecMetadata, SingleRayTraceOutput
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities.misc import filter_none_to_dict
from ..utilities.units import dimensionless_quantity
from .analysis import Analysis

_TY_RAY_TRACE_TYPE = Literal["DirectionCosines", "TangentAngle", "YmUmYcUc"]


def _validate_ray_trace_type(value, *_):
    if isinstance(value, str):
        match value.strip().casefold():
            case "directioncosines":
                return "DirectionCosines"
            case "tangentangle":
                return "TangentAngle"
            case "ymumycuc":
                return "YmUmYcUc"

    raise ValueError(
        f"Invalid ray trace type: {value}. Valid options are 'DirectionCosines', " "'TangentAngle', 'YmUmYcUc'."
    )


def _validate_field(value, opsys, sview):
    if value is None or (isinstance(value, str) and value.casefold() == "arbitrary"):
        return None

    return _FieldSettingInfo("Field", allow_all=False)._validate_field(value, opsys, sview)


def _callback_field(value, sview):
    if value is None:
        sview.owner.TheSettings.UseArbitraryRay()
        return False
    return True


def _convert_field(value, opsys, *_):
    field = _FieldSettingInfo._convert_field(value, opsys, *_)
    if field == "all":
        return None
    return field


def _validate_hxhy(value, *_):
    value = dimensionless_quantity(value)
    if value.m < -1 or value.m > 1:
        raise ValueError("Hx and Hy values are normalized field coordinates, and so must be in the range [-1, 1]")
    return value


def _validate_pxpy(value, *_):
    value = dimensionless_quantity(value)
    if value.m < -1 or value.m > 1:
        raise ValueError("Px and Py values are normalized pupil coordinates, and so must be in the range [-1, 1]")
    return value


class SingleRayTraceAnalysis(Analysis[SingleRayTraceOutput]):
    """A representation of the Sequential Single Ray Trace analysis from the ZOS-API."""

    _setting_metadata = {
        "field": _SettingInfo(
            "Field",
            validator=_validate_field,
            converter=_convert_field,
            callback=_callback_field,
        ),
        "wave": _WavelengthSettingInfo("Wavelength", allow_all=False),
        "use_global": _SettingInfo("UseGlobal"),
        "ray_trace_type": _SettingInfo("Type", validator=_validate_ray_trace_type),
        "hx": _SettingInfo("Hx", validator=_validate_hxhy),
        "hy": _SettingInfo("Hy", validator=_validate_hxhy),
        "px": _SettingInfo("Px", validator=_validate_pxpy),
        "py": _SettingInfo("Py", validator=_validate_pxpy),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None, **kwargs):
        """Construct the Sequential Single Ray Trace analysis."""
        super().__init__(AnalysisType.RayTrace, opsys, **kwargs)

    @property
    def field(self) -> Field | None:
        """The field for which the ray trace will be performed."""
        return self.settings_view.field

    @field.setter
    def field(self, value: Field | int | str | Literal["arbitrary"] | None):
        self.settings_view.field = value

    @property
    def wave(self) -> Wavelength:
        """Wavelength of the ray to trace."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | int | str):
        self.settings_view.wave = value

    @property
    def use_global(self) -> bool:
        """Whether to return global or local ray coordinates."""
        return self.settings_view.use_global

    @use_global.setter
    def use_global(self, value: bool):
        self.settings_view.use_global = value

    @property
    def ray_trace_type(self) -> _TY_RAY_TRACE_TYPE:
        """The type of ray trace to perform."""
        return self.settings_view.ray_trace_type

    @ray_trace_type.setter
    def ray_trace_type(self, value: _TY_RAY_TRACE_TYPE):
        self.settings_view.ray_trace_type = value

    @property
    def hx(self) -> float:
        """The normalized field coordinate in the x-direction for the ray trace, if applicable."""
        return self.settings_view.hx

    @hx.setter
    def hx(self, value: float):
        self.settings_view.hx = value

    @property
    def hy(self) -> float:
        """The normalized field coordinate in the y-direction for the ray trace, if applicable."""
        return self.settings_view.hy

    @hy.setter
    def hy(self, value: float):
        self.settings_view.hy = value

    @property
    def px(self) -> float:
        """The normalized pupil coordinate in the x-direction for the ray trace, if applicable."""
        return self.settings_view.px

    @px.setter
    def px(self, value: float):
        self.settings_view.px = value

    @property
    def py(self) -> float:
        """The normalized pupil coordinate in the y-direction for the ray trace, if applicable."""
        return self.settings_view.py

    @py.setter
    def py(self, value: float):
        self.settings_view.py = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        field: Field | int | str | Literal["arbitrary"] | None = None,
        wave: Wavelength | int | str | None = None,
        use_global: bool | None = None,
        ray_trace_type: _TY_RAY_TRACE_TYPE | None = None,
        hx: float | None = None,
        hy: float | None = None,
        px: float | None = None,
        py: float | None = None,
        **_,
    ) -> SingleRayTraceOutput:
        """Execute the Single Ray Trace analysis with the specified settings.

        Parameters
        ----------
        field : :class:`.Field` | int | str | "arbitrary"
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, a string corresponding
            to a field alias / name, or the literal string "arbitrary" to specify an arbitrary
            field point via hx and hy.

            Default: None, such that the current field setting is used.

        wave : :class:`.Wavelength` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, such that the current wavelength setting is used.

        use_global : bool
            Whether ray coordinates will be given in global (vs local) coordinates.

            Default: None, such that the current setting is used.

        ray_trace_type : {"DirectionCosines", "TangentAngle", "YmUmYcUc"}
            The type of single ray trace calculation to perform.

            Default: None, such that the current setting is used.

        hx, hy : float
            The normalized field point coordinates for an arbitrary field point specification. These are only
            considered if `field` is set to "arbitrary" or None.

            Default: None, such that the current settings are used.

        px, py : float
            The normalized pupil point coordinates. These are only considered if `ray_trace_type` is
            set to "DirectionCosines" or "TangentAngle".

            Default: None, such that the current settings are used.

        Returns
        -------
        out : :class:`.SingleRayTraceOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                use_global=use_global,
                ray_trace_type=ray_trace_type,
                hx=hx,
                hy=hy,
                px=px,
                py=py,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_field: Field | None = settings_cache["field"]
        stg_wave: Wavelength = settings_cache["wave"]

        meta = SingleRayTraceExecMetadata(
            **base_meta.asdict(),
            field=stg_field.getdata() if isinstance(stg_field, Field) else None,
            wavelength=stg_wave.getdata(),
            in_global_coords=settings_cache["use_global"],
            ray_trace_type=settings_cache["ray_trace_type"],
            hx=settings_cache["hx"] if stg_field is None else None,
            hy=settings_cache["hy"] if stg_field is None else None,
            px=settings_cache["px"] if settings_cache["ray_trace_type"] != "YmUmYcUc" else None,
            py=settings_cache["py"] if settings_cache["ray_trace_type"] != "YmUmYcUc" else None,
            lens_units=self.opsys.lens_units,
        )
        return SingleRayTraceOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | int | str | Literal["arbitrary"] | None = None,
        wave: Wavelength | int | str | None = None,
        use_global: bool | None = None,
        ray_trace_type: _TY_RAY_TRACE_TYPE | None = None,
        hx: float | None = None,
        hy: float | None = None,
        px: float | None = None,
        py: float | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Single Ray Trace analysis settings.

        Parameters
        ----------
        field : :class:`.Field` | int | str | "arbitrary"
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, a string corresponding
            to a field alias / name, or the literal string "arbitrary" to specify an arbitrary
            field point via hx and hy.

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, meaning this setting will not be updated.

        use_global : bool
            Whether ray coordinates will be given in global (vs local) coordinates.

            Default: None, meaning this setting will not be updated.

        ray_trace_type : {"DirectionCosines", "TangentAngle", "YmUmYcUc"}
            The type of single ray trace calculation to perform.

            Default: None, meaning this setting will not be updated.

        hx, hy : float
            The normalized field point coordinates for an arbitrary field point specification. These are only
            considered if `field` is set to "arbitrary" or None.

            Default: None, meaning this setting will not be updated.

        px, py : float
            The normalized pupil point coordinates. These are only considered if `ray_trace_type` is
            set to "DirectionCosines" or "TangentAngle".

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        out : :class:`.ConfigSettingsView`
            A view of the analysis settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                use_global=use_global,
                ray_trace_type=ray_trace_type,
                hx=hx,
                hy=hy,
                px=px,
                py=py,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        field: Field | int | str | Literal["arbitrary"] | None = None,
        wave: Wavelength | int | str | None = None,
        use_global: bool | None = None,
        ray_trace_type: _TY_RAY_TRACE_TYPE | None = None,
        hx: float | None = None,
        hy: float | None = None,
        px: float | None = None,
        py: float | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        field : :class:`.Field` | int | str | "arbitrary"
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, a string corresponding
            to a field alias / name, or the literal string "arbitrary" to specify an arbitrary
            field point via hx and hy.

            Default: None, meaning this setting will not be updated.

        wave : :class:`.Wavelength` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, meaning this setting will not be updated.

        use_global : bool
            Whether ray coordinates will be given in global (vs local) coordinates.

            Default: None, meaning this setting will not be updated.

        ray_trace_type : {"DirectionCosines", "TangentAngle", "YmUmYcUc"}
            The type of single ray trace calculation to perform.

            Default: None, meaning this setting will not be updated.

        hx, hy : float
            The normalized field point coordinates for an arbitrary field point specification. These are only
            considered if `field` is set to "arbitrary" or None.

            Default: None, meaning this setting will not be updated.

        px, py : float
            The normalized pupil point coordinates. These are only considered if `ray_trace_type` is
            set to "DirectionCosines" or "TangentAngle".

            Default: None, meaning this setting will not be updated.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                field=field,
                wave=wave,
                use_global=use_global,
                ray_trace_type=ray_trace_type,
                hx=hx,
                hy=hy,
                px=px,
                py=py,
            ),
        ) as settings_view:
            yield settings_view
