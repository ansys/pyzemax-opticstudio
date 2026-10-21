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

"""NSC ray trace tool related classes."""

import logging
import math
from typing import Any, Literal, cast

import numpy as np

from .. import Quantity
from .._setting_info import _FieldSettingInfo, _WavelengthSettingInfo
from ..enums.tools import ToolType
from ..enums.tracing import BatchRayTraceMode
from ..env import logdetail
from ..results.outputs.tools.seq_ray_trace import (
    BatchRayInterceptDataBasic,
    BatchRayInterceptDataPolarized,
    BatchRayTraceExecMetadata,
    BatchRayTraceResults,
)
from ..surfaces.surface import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import Task
from ..utilities._type_aliases import (
    ComplexArrayTy,
    ComplexMaybeArrayTy,
    DoubleArrayQuantityTy,
    RealFlexTy,
    RealMaybeArrayTy,
    RealQuantityMaybeArrayTy,
)
from ..utilities.misc import filter_none_to_dict
from ..utilities.net import get_zosapi_symbol
from ..utilities.units import dimensionless_quantity, lens_quantity
from .tool import Tool

logger = logging.getLogger(__name__)


class BatchRayTraceBase(Tool):
    """Batch ray trace tool base class."""

    _only_enabled_for = "seq"

    def __init__(self, opsys=None):
        """Initialize the batch ray trace tool with default settings."""
        super().__init__(ToolType.BatchRayTrace, opsys)
        self.__trace_type: Literal["real", "paraxial"] = "real"

        self.__end_surf: Surface = self.opsys.image_surface

        self.__wave: Wavelength | Literal["all"] = self.opsys.primary_wavelength

    @property
    def ray_trace_type(self) -> Literal["real", "paraxial"]:
        """The type of rays to trace for the batch ray trace."""
        return self.__trace_type

    @ray_trace_type.setter
    def ray_trace_type(self, value: Literal["real", "paraxial"]):
        if value not in ("real", "paraxial"):
            raise ValueError("ray_trace_type must be either 'real' or 'paraxial'")
        self.__trace_type = value

    @property
    def end_surf(self) -> Surface:
        """The ending surface for the batch ray trace."""
        return self.__end_surf

    @property
    def wave(self) -> Wavelength | Literal["all"]:
        """The wavelength for the batch ray trace."""
        return self.__wave

    @wave.setter
    def wave(self, value: Wavelength | str | int | Literal["all"]):
        self.__wave = _WavelengthSettingInfo("Wave")._validate_wave(value, self.opsys)


class BatchRayTracePupilBase(BatchRayTraceBase):
    """Batch ray trace tool base class for batch ray traces that use normalized pupil coordinates."""

    def __init__(self, opsys=None):
        """Initialize the batch ray trace tool with default settings."""
        super().__init__(opsys)

        self.__field: Field | None = self.opsys.fields[1]
        self.__hx: RealMaybeArrayTy | None = None
        self.__hy: RealMaybeArrayTy | None = None
        self.__px: RealMaybeArrayTy = 0.0
        self.__py: RealMaybeArrayTy = 0.0

    @property
    def start_surf(self) -> Surface:
        """The starting surface, which is always the object surface for this batch ray trace."""
        return self.opsys.infer_as("seq").object_surface

    @property
    def field(self) -> Field | None:
        """The field for which the ray trace is performed, if applicable."""
        return self.__field

    @field.setter
    def field(self, value: Field | str | int | None):
        if value is None or (isinstance(value, int) and value == -1):
            self.__field = None
        else:
            fsi = _FieldSettingInfo("Field", allow_all=False)
            self.__field = cast(Field, fsi._validate_field(value, self.opsys))
            self.hx = None
            self.hy = None

    @property
    def hx(self) -> RealMaybeArrayTy | None:
        """The normalized object height in X for the batch ray trace, if applicable."""
        return self.__hx

    @hx.setter
    def hx(self, value: RealMaybeArrayTy | None):
        if value is None:
            self.__hx = None
        else:
            hx = dimensionless_quantity(value).m
            if np.any(hx < -1) or np.any(hx > 1):
                raise ValueError("hx values are normalized field coordinates, and so must be in the range [-1, 1]")
            self.__hx = cast(RealMaybeArrayTy, hx)
            self.field = None

    @property
    def hy(self) -> RealMaybeArrayTy | None:
        """The normalized object height in Y for the batch ray trace, if applicable."""
        return self.__hy

    @hy.setter
    def hy(self, value: RealMaybeArrayTy | None):
        if value is None:
            self.__hy = None
        else:
            hy = dimensionless_quantity(value).m
            if np.any(hy < -1) or np.any(hy > 1):
                raise ValueError("hy values are normalized field coordinates, and so must be in the range [-1, 1]")
            self.__hy = cast(RealMaybeArrayTy, hy)
            self.field = None

    @property
    def px(self) -> RealMaybeArrayTy:
        """The normalized object height in X for the batch ray trace."""
        return self.__px

    @px.setter
    def px(self, value: RealMaybeArrayTy):
        px = dimensionless_quantity(value).m
        if np.any(px < -1) or np.any(px > 1):
            raise ValueError("px values are normalized pupil coordinates, and so must be in the range [-1, 1]")
        self.__px = cast(RealMaybeArrayTy, px)

    @property
    def py(self) -> RealMaybeArrayTy:
        """The normalized object height in Y for the batch ray trace."""
        return self.__py

    @py.setter
    def py(self, value: RealMaybeArrayTy):
        py = dimensionless_quantity(value).m
        if np.any(py < -1) or np.any(py > 1):
            raise ValueError("py values are normalized pupil coordinates, and so must be in the range [-1, 1]")
        self.__py = cast(RealMaybeArrayTy, py)

    def _process_object_pupil_settings(self, settings: dict[str, Any]):
        opsys = self.opsys.infer_as("seq")
        _get_setting = lambda key: settings.get(key, getattr(self, key))

        stg_field: Field | str | int | None = _get_setting("field")
        if isinstance(stg_field, (str, int)):
            stg_field = opsys.fields[stg_field] if stg_field != -1 else None
        hx_: RealMaybeArrayTy | None = _get_setting("hx")
        hy_: RealMaybeArrayTy | None = _get_setting("hy")
        if stg_field is None and (hx_ is None or hy_ is None):
            raise ValueError("Either 'field' or both 'hx' and 'hy' must be specified.")
        if stg_field is not None and (hx_ is not None or hy_ is not None):
            raise ValueError("Both 'field' and 'hx'/'hy' cannot be specified together.")
        if (hx_ is not None and hy_ is None) or (hx_ is None and hy_ is not None):
            raise ValueError("Both 'hx' and 'hy' must be specified together.")

        if stg_field is not None:
            max_x = opsys.fields.maximum_x.x.value.m
            max_y = opsys.fields.maximum_y.y.value.m
            hx_ = stg_field.x.value.m / max_x if max_x != 0 else 0.0
            hy_ = stg_field.y.value.m / max_y if max_y != 0 else 0.0

        assert hx_ is not None and hy_ is not None
        hx = np.atleast_1d(hx_)
        hy = np.atleast_1d(hy_)
        if hx.shape != hy.shape:
            raise ValueError(f"hx and hy must have the same shape, but got {hx.shape} and {hy.shape}")

        # Handle the normalized pupil coordinates (px, py), which are required for this mode

        px_: RealMaybeArrayTy | None = _get_setting("px")
        py_: RealMaybeArrayTy | None = _get_setting("py")
        if px_ is None or py_ is None:
            raise ValueError("Both 'px' and 'py' must be specified.")
        px = np.atleast_1d(px_)
        py = np.atleast_1d(py_)
        if px.shape != py.shape:
            raise ValueError(f"px and py must have the same shape, but got {px.shape} and {py.shape}")

        return hx, hy, px, py


class BatchRayTracePupilUnpolarized(BatchRayTracePupilBase):
    """Batch ray trace tool for non-polarized light using normalized pupil targets."""

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        ray_trace_type: Literal["real", "paraxial"] | None = None,
        wave: Wavelength | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        hx: RealMaybeArrayTy | None = None,
        hy: RealMaybeArrayTy | None = None,
        px: RealMaybeArrayTy | None = None,
        py: RealMaybeArrayTy | None = None,
        **_,
    ) -> BatchRayTraceResults[BatchRayInterceptDataBasic]:
        """Run the batch ray trace with the specified settings, overriding any corresponding instance settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the ray trace progress.

            Default: False

        ray_trace_type : {"real", "paraxial"} | None
            The type of rays to trace for the batch ray trace.

            Default: None, such that the current value of this setting is used.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength(s) to use for the batch ray trace.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, such that the current value of this setting is used.

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the batch ray trace.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        field : :class:`.Field` | str | int |
            The field(s) to use for the export.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: None, such that the current value of this setting is used.

        hx : float | int | numpy.ndarray
            The normalized object height in X for the batch ray trace. Must be in the range [-1, 1].

            Default: None, such that the current value of this setting is used.

        hy : float | int | numpy.ndarray
            The normalized object height in Y for the batch ray trace. Must be in the range [-1, 1].

            Default: None, such that the current value of this setting is used.

        px : float | int | numpy.ndarray
            The normalized pupil coordinate in X for the batch ray trace. Must be in the range [-1, 1].

            Default: None, such that the current value of this setting is used.

        py : float | int | numpy.ndarray
            The normalized pupil coordinate in Y for the batch ray trace. Must be in the range [-1, 1].

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        results : :class:`.BatchRayTraceResults`
            The results of the batch ray trace run, including the traced ray data and metadata about the execution.
        """
        spec_settings = filter_none_to_dict(
            ray_trace_type=ray_trace_type,
            wave=wave,
            end_surf=end_surf,
            field=field,
            hx=hx,
            hy=hy,
            px=px,
            py=py,
        )
        _get_setting = lambda key: spec_settings.get(key, getattr(self, key))

        opsys = self.opsys.infer_as("seq")

        stg_wave: Wavelength | Literal["all"] = _get_setting("wave")
        if stg_wave == "all":
            wave_nums = [w.number for w in opsys.wavelengths]
        else:
            if isinstance(stg_wave, (str, int)):
                stg_wave = opsys.wavelengths[stg_wave]
            wave_nums = [stg_wave.number]

        _ray_trace_type = _get_setting("ray_trace_type").capitalize()
        TraceType = get_zosapi_symbol(f"Tools.RayTrace.RaysType.{_ray_trace_type}")
        to_surf: Surface | str | int = _get_setting("end_surf")
        if isinstance(to_surf, (str, int)):
            to_surf = opsys[to_surf]

        hx, hy, px, py = self._process_object_pupil_settings(spec_settings)

        # Determine the number of rays we need to trace based on the input settings
        num_rays_per_wave = max(hx.size, hy.size) * max(px.size, py.size)
        num_rays = num_rays_per_wave * len(wave_nums)

        Data = self.TheTool.CreateNormUnpol(num_rays, TraceType, to_surf.number)
        opd_mode = get_zosapi_symbol("Tools.RayTrace.OPDMode.None")
        for wave_num in wave_nums:
            for i in range(num_rays_per_wave):
                hx_i = hx[i % hx.size]
                hy_i = hy[i % hy.size]
                px_i = px[i % px.size]
                py_i = py[i % py.size]
                if not Data.AddRay(wave_num, hx_i, hy_i, px_i, py_i, opd_mode):
                    raise RuntimeError(
                        f"Failed to add ray {i} to batch ray trace tool with settings: "
                        f"wave={wave_num}, hx={hx_i}, hy={hy_i}, px={px_i}, py={py_i}"
                    )

        base_meta = self._base_run(show_progress=show_progress)
        meta = BatchRayTraceExecMetadata(
            **base_meta.asdict(),
            mode=BatchRayTraceMode.NormalizedPupilUnpolarized,
            num_rays=num_rays,
            waves=(
                {wav.name: wav.getdata() for wav in opsys.system_data.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
            lens_units=opsys.lens_units,
        )
        return BatchRayTraceResults(Data, meta, name=name)


class BatchRayTracePupilPolarized(BatchRayTracePupilBase):
    """Batch ray trace tool for polarized light using normalized pupil targets."""

    def __init__(self, opsys=None):
        """Initialize the batch ray trace tool with default settings."""
        super().__init__(opsys)

        opsys = self.opsys.infer_as("seq")
        # Jones vector components
        if opsys.system_data.polarization.unpolarized:
            self.__Jx: complex = 0.0 + 0.0j
            self.__Jy: complex = 0.0 + 0.0j
        else:
            J = opsys.system_data.polarization.J
            self.__Jx, self.__Jy = J
            logdetail(
                logger,
                "Initialized Jones vector from system polarization data, in batch ray trace '%s', with J = %s",
                self.name,
                J,
            )

        # Electric field components
        self.__Ex: ComplexMaybeArrayTy | None = None
        self.__Ey: ComplexMaybeArrayTy | None = None
        self.__Ez: ComplexMaybeArrayTy | None = None

    @property
    def jx(self) -> complex:
        """The X component of the Jones vector."""
        return self.__Jx

    @jx.setter
    def jx(self, value: complex | float):
        self.__Jx = complex(value)

    @property
    def jy(self) -> complex:
        """The Y component of the Jones vector."""
        return self.__Jy

    @jy.setter
    def jy(self, value: complex | float):
        self.__Jy = complex(value)

    @property
    def ex(self) -> ComplexMaybeArrayTy | None:
        """The X component of the electric field."""
        return self.__Ex

    @ex.setter
    def ex(self, value: ComplexMaybeArrayTy | None):
        self.__Ex = value

    @property
    def ey(self) -> ComplexMaybeArrayTy | None:
        """The Y component of the electric field."""
        return self.__Ey

    @ey.setter
    def ey(self, value: ComplexMaybeArrayTy | None):
        self.__Ey = value

    @property
    def ez(self) -> ComplexMaybeArrayTy | None:
        """The Z component of the electric field."""
        return self.__Ez

    @ez.setter
    def ez(self, value: ComplexMaybeArrayTy | None):
        self.__Ez = value

    def _process_electric_field_settings(self, settings: dict[str, Any]):
        _get_setting = lambda key: settings.get(key, getattr(self, key))

        jx: complex = _get_setting("jx")
        jy: complex = _get_setting("jy")

        ex_: ComplexMaybeArrayTy | None = _get_setting("ex")
        ey_: ComplexMaybeArrayTy | None = _get_setting("ey")
        ez_: ComplexMaybeArrayTy | None = _get_setting("ez")
        if ex_ is None:
            ex_ = complex(0.0)
        if ey_ is None:
            ey_ = complex(0.0)
        if ez_ is None:
            ez_ = complex(0.0)
        ex: ComplexArrayTy = np.atleast_1d(ex_)
        ey: ComplexArrayTy = np.atleast_1d(ey_)
        ez: ComplexArrayTy = np.atleast_1d(ez_)

        if ex.shape != ey.shape or ex.shape != ez.shape:
            raise ValueError(f"ex, ey, ez must have the same shapes, but got {ex.shape}, {ey.shape}, {ez.shape}")

        return jx, jy, ex, ey, ez

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        ray_trace_type: Literal["real", "paraxial"] | None = None,
        wave: Wavelength | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        hx: RealMaybeArrayTy | None = None,
        hy: RealMaybeArrayTy | None = None,
        px: RealMaybeArrayTy | None = None,
        py: RealMaybeArrayTy | None = None,
        jx: complex | float | None = None,
        jy: complex | float | None = None,
        ex: ComplexMaybeArrayTy | None = None,
        ey: ComplexMaybeArrayTy | None = None,
        ez: ComplexMaybeArrayTy | None = None,
        **_,
    ) -> BatchRayTraceResults[BatchRayInterceptDataPolarized]:
        """Run the batch ray trace with the specified settings, overriding any corresponding instance settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the ray trace progress.

            Default: False

        ray_trace_type : {"real", "paraxial"} | None
            The type of rays to trace for the batch ray trace.

            Default: None, such that the current value of this setting is used.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength(s) to use for the batch ray trace.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, such that the current value of this setting is used.

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the batch ray trace.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        field : :class:`.Field` | str | int
            The field(s) to use for the batch ray trace.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: None, such that the current value of this setting is used.

        hx : float | int | numpy.ndarray
            The normalized object height in X for the batch ray trace. Must be in the range [-1, 1].

            Default: None, such that the current value of this setting is used.

        hy : float | int | numpy.ndarray
            The normalized object height in Y for the batch ray trace. Must be in the range [-1, 1].

            Default: None, such that the current value of this setting is used.

        px : float | int | numpy.ndarray
            The normalized pupil coordinate in X for the batch ray trace. Must be in the range [-1, 1].

            Default: None, such that the current value of this setting is used.

        py : float | int | numpy.ndarray
            The normalized pupil coordinate in Y for the batch ray trace. Must be in the range [-1, 1].

            Default: None, such that the current value of this setting is used.

        jx : complex | float | None
            The X component of the Jones vector for the rays to be traced.

            Default: None, such that the current value of this setting is used.

        jy : complex | float | None
            The Y component of the Jones vector for the rays to be traced.

            Default: None, such that the current value of this setting is used.

        ex : complex | float | numpy.ndarray
            The X component of the electric field for the rays to be traced.

            Default: None, such that the current value of this setting is used.

        ey : complex | float | numpy.ndarray
            The Y component of the electric field for the rays to be traced.

            Default: None, such that the current value of this setting is used.

        ez : complex | float | numpy.ndarray
            The Z component of the electric field for the rays to be traced.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        results : :class:`.BatchRayTraceResults`
            The results of the batch ray trace run, including the traced ray data and metadata about the execution.
        """
        spec_settings = filter_none_to_dict(
            ray_trace_type=ray_trace_type,
            wave=wave,
            end_surf=end_surf,
            field=field,
            hx=hx,
            hy=hy,
            px=px,
            py=py,
            jx=jx,
            jy=jy,
            ex=ex,
            ey=ey,
            ez=ez,
        )
        _get_setting = lambda key: spec_settings.get(key, getattr(self, key))

        opsys = self.opsys.infer_as("seq")

        stg_wave: Wavelength | Literal["all"] = _get_setting("wave")
        if stg_wave == "all":
            wave_nums = [w.number for w in opsys.wavelengths]
        else:
            if isinstance(stg_wave, (str, int)):
                stg_wave = opsys.wavelengths[stg_wave]
            wave_nums = [stg_wave.number]

        _ray_trace_type = _get_setting("ray_trace_type").capitalize()
        TraceType = get_zosapi_symbol(f"Tools.RayTrace.RaysType.{_ray_trace_type}")
        to_surf: Surface | str | int = _get_setting("end_surf")
        if isinstance(to_surf, (str, int)):
            to_surf = opsys[to_surf]

        hx, hy, px, py = self._process_object_pupil_settings(spec_settings)
        jx, jy, ex, ey, ez = self._process_electric_field_settings(spec_settings)

        # Determine the number of rays we need to trace based on the input settings
        num_rays_per_wave = max(hx.size, hy.size) * max(px.size, py.size) * max(ex.size, ey.size, ez.size)
        num_rays = num_rays_per_wave * len(wave_nums)

        Data = self.TheTool.CreateNormPol(
            num_rays,
            TraceType,
            abs(jx),
            abs(jy),
            math.degrees(math.atan2(jx.imag, jx.real)),
            math.degrees(math.atan2(jy.imag, jy.real)),
            to_surf.number,
        )
        for wave_num in wave_nums:
            for i in range(num_rays_per_wave):
                hx_i = hx[i % hx.size]
                hy_i = hy[i % hy.size]
                px_i = px[i % px.size]
                py_i = py[i % py.size]
                ex_i = ex[i % ex.size]
                ey_i = ey[i % ey.size]
                ez_i = ez[i % ez.size]
                if not Data.AddRay(
                    wave_num,
                    hx_i,
                    hy_i,
                    px_i,
                    py_i,
                    ex_i.real,
                    ex_i.imag,
                    ey_i.real,
                    ey_i.imag,
                    ez_i.real,
                    ez_i.imag,
                ):
                    raise RuntimeError(
                        f"Failed to add ray {i} to batch ray trace tool with settings: "
                        f"wave={wave_num}, hx={hx_i}, hy={hy_i}, px={px_i}, py={py_i}"
                    )

        base_meta = self._base_run(show_progress=show_progress)
        meta = BatchRayTraceExecMetadata(
            **base_meta.asdict(),
            mode=BatchRayTraceMode.NormalizedPupilPolarized,
            num_rays=num_rays,
            waves=(
                {wav.name: wav.getdata() for wav in opsys.system_data.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
            lens_units=opsys.lens_units,
        )
        return BatchRayTraceResults(Data, meta, name=name)


class BatchRayTraceDirectBase(BatchRayTraceBase):
    """Batch ray trace tool base class for batch ray traces that use direct rays."""

    def __init__(self, opsys=None):
        """Initialize the batch ray trace tool with default settings."""
        super().__init__(opsys)

        self.__start_surf: Surface = self.opsys.infer_as("seq").object_surface
        self.__x: RealQuantityMaybeArrayTy = lens_quantity(0.0, opsys=self.opsys)
        self.__y: RealQuantityMaybeArrayTy = lens_quantity(0.0, opsys=self.opsys)
        self.__z: RealQuantityMaybeArrayTy = lens_quantity(0.0, opsys=self.opsys)
        self.__l: RealMaybeArrayTy = 0.0
        self.__m: RealMaybeArrayTy = 0.0
        self.__n: RealMaybeArrayTy = 1.0

    @property
    def start_surf(self) -> Surface:
        """The starting surface from which rays are traced."""
        return self.__start_surf

    @property
    def x(self) -> RealQuantityMaybeArrayTy:
        """The X coordinate(s) of the ray intersection on the starting surface for the batch ray trace."""
        return self.__x

    @x.setter
    def x(self, value: RealFlexTy):
        self.__x = lens_quantity(value, opsys=self.opsys)  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def y(self) -> RealQuantityMaybeArrayTy:
        """The Y coordinate(s) of the ray intersection on the starting surface for the batch ray trace."""
        return self.__y

    @y.setter
    def y(self, value: RealFlexTy):
        self.__y = lens_quantity(value, opsys=self.opsys)  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def z(self) -> RealQuantityMaybeArrayTy:
        """The Z coordinate(s) of the ray intersection on the starting surface for the batch ray trace."""
        return self.__z

    @z.setter
    def z(self, value: RealFlexTy):
        self.__z = lens_quantity(value, opsys=self.opsys)  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def l(self) -> RealMaybeArrayTy:
        """The direction cosine(s) in X of the ray for the batch ray trace."""
        return self.__l

    @l.setter
    def l(self, value: RealMaybeArrayTy):
        self.__l = cast(RealMaybeArrayTy, dimensionless_quantity(value).m)

    @property
    def m(self) -> RealMaybeArrayTy:
        """The direction cosine(s) in Y of the ray for the batch ray trace."""
        return self.__m

    @m.setter
    def m(self, value: RealMaybeArrayTy):
        self.__m = cast(RealMaybeArrayTy, dimensionless_quantity(value).m)

    @property
    def n(self) -> RealMaybeArrayTy:
        """The direction cosine(s) in Z of the ray for the batch ray trace."""
        return self.__n

    @n.setter
    def n(self, value: RealMaybeArrayTy):
        self.__n = cast(RealMaybeArrayTy, dimensionless_quantity(value).m)

    def _process_direct_ray_settings(self, settings: dict[str, Any]):
        _get_setting = lambda key: settings.get(key, getattr(self, key))

        x_: RealFlexTy = _get_setting("x")
        y_: RealFlexTy = _get_setting("y")
        z_: RealFlexTy = _get_setting("z")
        assert x_ is not None and y_ is not None and z_ is not None
        xt = lens_quantity(x_)
        yt = lens_quantity(y_)
        zt = lens_quantity(z_)
        x: DoubleArrayQuantityTy = Quantity(np.atleast_1d(xt.m), xt.units)
        y: DoubleArrayQuantityTy = Quantity(np.atleast_1d(yt.m), yt.units)
        z: DoubleArrayQuantityTy = Quantity(np.atleast_1d(zt.m), zt.units)
        if x.m.shape != y.m.shape or x.m.shape != z.m.shape:
            raise ValueError(f"x, y, z must have the same shapes, but got {x.m.shape}, {y.m.shape}, {z.m.shape}")

        l_: RealMaybeArrayTy = _get_setting("l")
        m_: RealMaybeArrayTy = _get_setting("m")
        n_: RealMaybeArrayTy = _get_setting("n")
        l = np.atleast_1d(l_)
        m = np.atleast_1d(m_)
        n = np.atleast_1d(n_)
        if l.shape != m.shape or l.shape != n.shape:
            raise ValueError(f"l, m, n must have the same shapes, but got {l.shape}, {m.shape}, {n.shape}")

        return x, y, z, l, m, n


class BatchRayTraceDirectUnpolarized(BatchRayTraceDirectBase):
    """Batch ray trace tool for non-polarized light using direct rays."""

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        ray_trace_type: Literal["real", "paraxial"] | None = None,
        wave: Wavelength | str | int | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        x: RealFlexTy | None = None,
        y: RealFlexTy | None = None,
        z: RealFlexTy | None = None,
        l: RealMaybeArrayTy | None = None,
        m: RealMaybeArrayTy | None = None,
        n: RealMaybeArrayTy | None = None,
        **_,
    ) -> BatchRayTraceResults[BatchRayInterceptDataBasic]:
        """Run the batch ray trace with the specified settings, overriding any corresponding instance settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the ray trace progress.

            Default: False

        ray_trace_type : {"real", "paraxial"} | None
            The type of rays to trace for the batch ray trace.

            Default: None, such that the current value of this setting is used.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength(s) to use for the batch ray trace.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, such that the current value of this setting is used.

        start_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be included in the batch ray trace.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[0]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the batch ray trace.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        x : :class:`pint.Quantity` | float | int | numpy.ndarray
            The X coordinate(s) of the ray intersection on the starting surface for the batch ray trace.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            Default: None, such that the current value of this setting is used.

        y : :class:`pint.Quantity` | float | int | numpy.ndarray
            The Y coordinate(s) of the ray intersection on the starting surface for the batch ray trace.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            Default: None, such that the current value of this setting is used.

        z : :class:`pint.Quantity` | float | int | numpy.ndarray
            The Z coordinate(s) of the ray intersection on the starting surface for the batch ray trace.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            Default: None, such that the current value of this setting is used.

        l : float | int | numpy.ndarray
            The direction cosine(s) in X of the ray for the batch ray trace.

            Default: None, such that the current value of this setting is used.

        m : float | int | numpy.ndarray
            The direction cosine(s) in Y of the ray for the batch ray trace.

            Default: None, such that the current value of this setting is used.

        n : float | int | numpy.ndarray
            The direction cosine(s) in Z of the ray for the batch ray trace.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        results : :class:`.BatchRayTraceResults`
            The results of the batch ray trace run, including the traced ray data and metadata about the execution.
        """
        spec_settings = filter_none_to_dict(
            ray_trace_type=ray_trace_type,
            wave=wave,
            start_surf=start_surf,
            end_surf=end_surf,
            x=x,
            y=y,
            z=z,
            l=l,
            m=m,
            n=n,
        )
        _get_setting = lambda key: spec_settings.get(key, getattr(self, key))

        opsys = self.opsys.infer_as("seq")

        stg_wave: Wavelength | Literal["all"] = _get_setting("wave")
        if stg_wave == "all":
            wave_nums = [w.number for w in opsys.wavelengths]
        else:
            if isinstance(stg_wave, (str, int)):
                stg_wave = opsys.wavelengths[stg_wave]
            wave_nums = [stg_wave.number]

        _ray_trace_type = _get_setting("ray_trace_type").capitalize()
        TraceType = get_zosapi_symbol(f"Tools.RayTrace.RaysType.{_ray_trace_type}")
        from_surf: Surface = _get_setting("start_surf")
        if isinstance(from_surf, (str, int)):
            from_surf = opsys[from_surf]
        to_surf: Surface = _get_setting("end_surf")
        if isinstance(to_surf, (str, int)):
            to_surf = opsys[to_surf]

        x, y, z, l, m, n = self._process_direct_ray_settings(spec_settings)

        # Determine the number of rays we need to trace based on the input settings
        num_rays_per_wave = max(x.m.size, y.m.size, z.m.size) * max(l.size, m.size, n.size)
        num_rays = num_rays_per_wave * len(wave_nums)

        Data = self.TheTool.CreateDirectUnpol(num_rays, TraceType, from_surf.number, to_surf.number)
        for wave_num in wave_nums:
            for i in range(num_rays_per_wave):
                x_i = x.m[i % x.m.size]
                y_i = y.m[i % y.m.size]
                z_i = z.m[i % z.m.size]
                l_i = l[i % l.size]
                m_i = m[i % m.size]
                n_i = n[i % n.size]
                if not Data.AddRay(wave_num, x_i, y_i, z_i, l_i, m_i, n_i):
                    raise RuntimeError(
                        f"Failed to add ray {i} to batch ray trace tool with settings: "
                        f"wave={wave_num}, x={x_i}, y={y_i}, z={z_i}, l={l_i}, m={m_i}, n={n_i}"
                    )

        base_meta = self._base_run(show_progress=show_progress)
        meta = BatchRayTraceExecMetadata(
            **base_meta.asdict(),
            mode=BatchRayTraceMode.DirectUnpolarized,
            num_rays=num_rays,
            waves=(
                {wav.name: wav.getdata() for wav in opsys.system_data.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
            lens_units=opsys.lens_units,
        )
        return BatchRayTraceResults(Data, meta, name=name)


class BatchRayTraceDirectPolarized(BatchRayTraceDirectBase):
    """Batch ray trace tool for polarized light using direct rays."""

    def __init__(self, opsys=None):
        """Initialize the batch ray trace tool with default settings."""
        super().__init__(opsys)

        opsys = self.opsys.infer_as("seq")
        # Jones vector components
        if opsys.system_data.polarization.unpolarized:
            self.__Jx: complex = 0.0 + 0.0j
            self.__Jy: complex = 0.0 + 0.0j
        else:
            J = opsys.system_data.polarization.J
            self.__Jx, self.__Jy = J
            logdetail(
                logger,
                "Initialized Jones vector from system polarization data, in batch ray trace '%s', with J = %s",
                self.name,
                J,
            )

    @property
    def jx(self) -> complex:
        """The X component of the Jones vector."""
        return self.__Jx

    @jx.setter
    def jx(self, value: complex | float):
        self.__Jx = complex(value)

    @property
    def jy(self) -> complex:
        """The Y component of the Jones vector."""
        return self.__Jy

    @jy.setter
    def jy(self, value: complex | float):
        self.__Jy = complex(value)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        ray_trace_type: Literal["real", "paraxial"] | None = None,
        wave: Wavelength | str | int | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        x: RealFlexTy | None = None,
        y: RealFlexTy | None = None,
        z: RealFlexTy | None = None,
        l: RealMaybeArrayTy | None = None,
        m: RealMaybeArrayTy | None = None,
        n: RealMaybeArrayTy | None = None,
        jx: complex | float | None = None,
        jy: complex | float | None = None,
        **_,
    ) -> BatchRayTraceResults[BatchRayInterceptDataPolarized]:
        """Run the batch ray trace with the specified settings, overriding any corresponding instance settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the ray trace progress.

            Default: False

        ray_trace_type : {"real", "paraxial"} | None
            The type of rays to trace for the batch ray trace.

            Default: None, such that the current value of this setting is used.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength(s) to use for the batch ray trace.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: None, such that the current value of this setting is used.

        start_surf : :class:`.Surface` | str | int
            The first surface of the lens group to be included in the batch ray trace.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[0]``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        end_surf : :class:`.Surface` | str | int
            The last surface of the lens group to be included in the batch ray trace.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[9]``)
                - a string representing the surface name (for example, "back")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        x : :class:`pint.Quantity` | float | int | numpy.ndarray
            The X coordinate(s) of the ray intersection on the starting surface for the batch ray trace.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            Default: None, such that the current value of this setting is used.

        y : :class:`pint.Quantity` | float | int | numpy.ndarray
            The Y coordinate(s) of the ray intersection on the starting surface for the batch ray trace.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            Default: None, such that the current value of this setting is used.

        z : :class:`pint.Quantity` | float | int | numpy.ndarray
            The Z coordinate(s) of the ray intersection on the starting surface for the batch ray trace.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            Default: None, such that the current value of this setting is used.

        l : float | int | numpy.ndarray
            The direction cosine(s) in X of the ray for the batch ray trace.

            Default: None, such that the current value of this setting is used.

        m : float | int | numpy.ndarray
            The direction cosine(s) in Y of the ray for the batch ray trace.

            Default: None, such that the current value of this setting is used.

        n : float | int | numpy.ndarray
            The direction cosine(s) in Z of the ray for the batch ray trace.

            Default: None, such that the current value of this setting is used.

        jx : complex | float | None
            The X component of the Jones vector for the rays to be traced.

            Default: None, such that the current value of this setting is used.

        jy : complex | float | None
            The Y component of the Jones vector for the rays to be traced.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        results : :class:`.BatchRayTraceResults`
            The results of the batch ray trace run, including the traced ray data and metadata about the execution.
        """
        spec_settings = filter_none_to_dict(
            ray_trace_type=ray_trace_type,
            wave=wave,
            start_surf=start_surf,
            end_surf=end_surf,
            x=x,
            y=y,
            z=z,
            l=l,
            m=m,
            n=n,
            jx=jx,
            jy=jy,
        )
        _get_setting = lambda key: spec_settings.get(key, getattr(self, key))

        opsys = self.opsys.infer_as("seq")

        stg_wave: Wavelength | Literal["all"] = _get_setting("wave")
        if stg_wave == "all":
            wave_nums = [w.number for w in opsys.wavelengths]
        else:
            if isinstance(stg_wave, (str, int)):
                stg_wave = opsys.wavelengths[stg_wave]
            wave_nums = [stg_wave.number]

        _ray_trace_type = _get_setting("ray_trace_type").capitalize()
        TraceType = get_zosapi_symbol(f"Tools.RayTrace.RaysType.{_ray_trace_type}")
        from_surf: Surface = _get_setting("start_surf")
        if isinstance(from_surf, (str, int)):
            from_surf = opsys[from_surf]
        to_surf: Surface = _get_setting("end_surf")
        if isinstance(to_surf, (str, int)):
            to_surf = opsys[to_surf]

        x, y, z, l, m, n = self._process_direct_ray_settings(spec_settings)
        jx_: complex = _get_setting("jx")
        jy_: complex = _get_setting("jy")

        # Determine the number of rays we need to trace based on the input settings
        num_rays_per_wave = max(x.m.size, y.m.size, z.m.size) * max(l.size, m.size, n.size)
        num_rays = num_rays_per_wave * len(wave_nums)

        Data = self.TheTool.CreateDirectPol(
            num_rays,
            TraceType,
            abs(jx_),
            abs(jy_),
            math.degrees(math.atan2(jx_.imag, jx_.real)),
            math.degrees(math.atan2(jy_.imag, jy_.real)),
            from_surf.number,
            to_surf.number,
        )
        for wave_num in wave_nums:
            for i in range(num_rays_per_wave):
                x_i = x.m[i % x.m.size]
                y_i = y.m[i % y.m.size]
                z_i = z.m[i % z.m.size]
                l_i = l[i % l.size]
                m_i = m[i % m.size]
                n_i = n[i % n.size]
                if not Data.AddRay(wave_num, x_i, y_i, z_i, l_i, m_i, n_i):
                    raise RuntimeError(
                        f"Failed to add ray {i} to batch ray trace tool with settings: "
                        f"wave={wave_num}, x={x_i}, y={y_i}, z={z_i}, l={l_i}, m={m_i}, n={n_i}"
                    )

        base_meta = self._base_run(show_progress=show_progress)
        meta = BatchRayTraceExecMetadata(
            **base_meta.asdict(),
            mode=BatchRayTraceMode.DirectPolarized,
            num_rays=num_rays,
            waves=(
                {wav.name: wav.getdata() for wav in opsys.system_data.wavelengths}
                if stg_wave == "all"
                else {stg_wave.name: stg_wave.getdata()}
            ),
            lens_units=opsys.lens_units,
        )
        return BatchRayTraceResults(Data, meta, name=name)
