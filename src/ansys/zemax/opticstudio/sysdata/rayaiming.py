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

"""System ray aiming data and settings."""

import logging
from typing import TYPE_CHECKING, Iterable, Literal
import weakref

import numpy as np

from .. import Quantity
from ..env import logdetail
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    RealArrayQuantityTy,
    RealArrayTy,
    RealQuantityTy,
)
from ..utilities.misc import PrintableBase
from ..utilities.net import get_zosapi_symbol, raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.refs import get_owning_opsys
from ..utilities.units import lens_quantity

if TYPE_CHECKING:
    from .seqsd import SeqSystemData

logger = logging.getLogger(__name__)

_Ty_RayAimingMode = Literal["paraxial", "real"]
_Ty_RayAimingAlgorithm = Literal["default", "robust", "enhanced"]


class SystemRayAimingSettings(PrintableBase):
    """Wrapper for system explorer ray aiming settings."""

    def __init__(self, TheRayAimingSettings, owner: "SeqSystemData"):
        """Construct from the underlying `ISDRayAimingData`."""
        self.__TheRayAimingSettings = TheRayAimingSettings
        self.__owner = weakref.ref(owner)

    def __str__(self) -> str:
        """Make a string representation of the ray aiming settings."""
        s = "Ray Aiming Settings\n"
        s += f"    Mode : {(self.mode or 'off').capitalize()}\n"
        if self.mode is not None:
            alg = self.algorithm or "default"
            s += f"""
    Algorithm                   : {alg.capitalize()}
    Use Cache                   : {self.use_cache}

    Auto Compute Pupil Shifts   : {self.auto_compute_pupil_shifts}
    Scale Pupil Shifts By Field : {self.scale_pupil_shifts}
    Pupil Shift X               : {self.pupil_shift_x:~P}
    Pupil Shift Y               : {self.pupil_shift_y:~P}
    Pupil Shift Z               : {self.pupil_shift_z:~P}
    Pupil Compress X            : {self.pupil_compress_x}
    Pupil Compress Y            : {self.pupil_compress_y}"""
            if self.algorithm == "enhanced":
                s += f"""
    Use Advanced Convergence           : {self.use_advanced_convergence}
    Use Fallback Search In Cache Setup : {self.use_fallback_search_in_cache_setup}
    Num Steps Cache Setup              : {self.num_steps_cache_setup}"""
        return s.strip()

    @property
    def mode(self) -> _Ty_RayAimingMode | None:
        """The ray aiming mode, either "paraxial" or "real"."""
        RAM = get_zosapi_symbol("SystemData.RayAimingMethod")
        match self.TheRayAimingSettings.RayAiming:
            case RAM.Off:
                return None
            case RAM.Paraxial:
                return "paraxial"
            case RAM.Real:
                return "real"

    @mode.setter
    def mode(self, value: _Ty_RayAimingMode | None):
        prev_mode = self.mode
        RAM = get_zosapi_symbol("SystemData.RayAimingMethod")
        if value is None:
            self.TheRayAimingSettings.RayAiming = RAM.Off
            if prev_mode is not None:
                logdetail(logger, "Switched off ray aiming.")
        elif value == "paraxial":
            self.TheRayAimingSettings.RayAiming = RAM.Paraxial
            if prev_mode != "paraxial":
                logdetail(logger, "Switched to paraxial ray aiming.")
        elif value == "real":
            self.TheRayAimingSettings.RayAiming = RAM.Real
            if prev_mode != "real":
                logdetail(logger, "Switched to real ray aiming.")
        else:
            raise ValueError(f"Invalid ray aiming mode: {value!r}. Must be 'paraxial', 'real', or None.")

    @property
    def algorithm(self) -> _Ty_RayAimingAlgorithm | None:
        """The ray aiming algorithm, either "default", "robust", or "enhanced"."""
        if not self.is_enabled:
            return None
        if self.TheRayAimingSettings.UseEnhancedRayAiming:
            return "enhanced"
        elif self.TheRayAimingSettings.UseRobustRayAiming:
            return "robust"
        return "default"

    @algorithm.setter
    def algorithm(self, value: _Ty_RayAimingAlgorithm):
        prev_use_cache = self.use_cache
        if value == "default":
            self.TheRayAimingSettings.UseRobustRayAiming = False
            self.TheRayAimingSettings.UseEnhancedRayAiming = False
        elif value == "robust":
            self.TheRayAimingSettings.UseEnhancedRayAiming = False
            self.TheRayAimingSettings.UseRobustRayAiming = True
            logdetail(logger, "Enabled robust ray aiming algorithm.")
            self.use_cache = True
            if not prev_use_cache:
                logger.info("Enabled ray aiming cache for robust ray aiming algorithm.")
        elif value == "enhanced":
            self.TheRayAimingSettings.UseRobustRayAiming = False
            self.TheRayAimingSettings.UseEnhancedRayAiming = True
            logdetail(logger, "Enabled enhanced ray aiming algorithm.")
            self.use_cache = True
            if not prev_use_cache:
                logger.info("Enabled ray aiming cache for enhanced ray aiming algorithm.")
        else:
            raise ValueError(f"Invalid ray aiming algorithm: {value!r}. Must be 'default', 'robust', or 'enhanced'.")

    @property
    def use_cache(self) -> bool:
        """Whether to use caching for ray aiming."""
        return bool(self.TheRayAimingSettings.UseRayAimingCache)

    @use_cache.setter
    def use_cache(self, value: bool):
        flag = bool(value)
        if not flag and (self.algorithm == "robust" or self.algorithm == "enhanced"):
            logger.error("Ray aiming cache cannot be disabled when using robust or enhanced ray aiming algorithms.")
        else:
            self.TheRayAimingSettings.UseRayAimingCache = flag

    @property
    def auto_compute_pupil_shifts(self) -> bool:
        """Whether to automatically compute pupil shifts for ray aiming."""
        return bool(self.TheRayAimingSettings.AutomaticallyCalculatePupilShiftsIsChecked)

    @auto_compute_pupil_shifts.setter
    def auto_compute_pupil_shifts(self, value: bool):
        self.TheRayAimingSettings.AutomaticallyCalculatePupilShiftsIsChecked = bool(value)

    @property
    def scale_pupil_shifts(self) -> bool:
        """Whether to scale pupil shifts with field of view for ray aiming."""
        return bool(self.TheRayAimingSettings.ScalePupilShiftFactorsByField)

    @scale_pupil_shifts.setter
    def scale_pupil_shifts(self, value: bool):
        self.TheRayAimingSettings.ScalePupilShiftFactorsByField = bool(value)

    @property
    def pupil_shift_x(self) -> RealQuantityTy:
        """The ray aiming pupil shift in x as a quantity in system length units (auto-converted)."""
        return lens_quantity(float(self.TheRayAimingSettings.PupilShiftX), opsys=get_owning_opsys(self))

    @pupil_shift_x.setter
    def pupil_shift_x(self, value: ConvertableToRealScalarQuantityTy):
        if self.auto_compute_pupil_shifts:
            self.auto_compute_pupil_shifts = False
            logger.info("Disabled automatic pupil shift calculation as pupil shift x is being manually set.")
        value = lens_quantity(value, opsys=get_owning_opsys(self))
        self.TheRayAimingSettings.PupilShiftX = float(value.m)

    @property
    def pupil_shift_y(self) -> RealQuantityTy:
        """The ray aiming pupil shift in y as a quantity in system length units (auto-converted)."""
        return lens_quantity(float(self.TheRayAimingSettings.PupilShiftY), opsys=get_owning_opsys(self))

    @pupil_shift_y.setter
    def pupil_shift_y(self, value: ConvertableToRealScalarQuantityTy):
        if self.auto_compute_pupil_shifts:
            self.auto_compute_pupil_shifts = False
            logger.info("Disabled automatic pupil shift calculation as pupil shift y is being manually set.")
        value = lens_quantity(value, opsys=get_owning_opsys(self))
        self.TheRayAimingSettings.PupilShiftY = float(value.m)

    @property
    def pupil_shift_z(self) -> RealQuantityTy:
        """The ray aiming pupil shift in z as a quantity in system length units (auto-converted)."""
        return lens_quantity(float(self.TheRayAimingSettings.PupilShiftZ), opsys=get_owning_opsys(self))

    @pupil_shift_z.setter
    def pupil_shift_z(self, value: ConvertableToRealScalarQuantityTy):
        if self.auto_compute_pupil_shifts:
            self.auto_compute_pupil_shifts = False
            logger.info("Disabled automatic pupil shift calculation as pupil shift z is being manually set.")
        value = lens_quantity(value, opsys=get_owning_opsys(self))
        self.TheRayAimingSettings.PupilShiftZ = float(value.m)

    @property
    def pupil_shifts(self) -> DoubleArrayQuantityTy:
        """The ray aiming pupil shifts as a quantity array."""
        return lens_quantity(
            np.array(
                [
                    float(self.TheRayAimingSettings.PupilShiftX),
                    float(self.TheRayAimingSettings.PupilShiftY),
                    float(self.TheRayAimingSettings.PupilShiftZ),
                ],
                dtype=np.float64,
            ),
            opsys=get_owning_opsys(self),
        )

    @pupil_shifts.setter
    def pupil_shifts(self, value: RealArrayQuantityTy | RealArrayTy | Iterable[float | int]):
        if self.auto_compute_pupil_shifts:
            self.auto_compute_pupil_shifts = False
            logger.info("Disabled automatic pupil shift calculation as pupil shifts are being manually set.")

        if not isinstance(value, (Quantity, np.ndarray)):
            value = np.asarray(value, dtype=np.float64)
        if value.shape != (3,):
            raise ValueError(f"Pupil shifts must be a 3-element array-like, got shape {value.shape}.")

        value = lens_quantity(value, opsys=get_owning_opsys(self))
        self.TheRayAimingSettings.PupilShiftX = float(value.m[0])
        self.TheRayAimingSettings.PupilShiftY = float(value.m[1])
        self.TheRayAimingSettings.PupilShiftZ = float(value.m[2])

    @property
    def pupil_compress_x(self) -> float:
        """Pupil compression factor in x for ray aiming."""
        return float(self.TheRayAimingSettings.PupilCompressX)

    @pupil_compress_x.setter
    def pupil_compress_x(self, value: float):
        self.TheRayAimingSettings.PupilCompressX = float(value)

    @property
    def pupil_compress_y(self) -> float:
        """Pupil compression factor in y for ray aiming."""
        return float(self.TheRayAimingSettings.PupilCompressY)

    @pupil_compress_y.setter
    def pupil_compress_y(self, value: float):
        self.TheRayAimingSettings.PupilCompressY = float(value)

    @property
    def pupil_compression(self) -> DoubleArrayTy:
        """Pupil compression factors in x and y for ray aiming as a 2-element array."""
        return np.array(
            [
                float(self.TheRayAimingSettings.PupilCompressX),
                float(self.TheRayAimingSettings.PupilCompressY),
            ],
            dtype=np.float64,
        )

    @pupil_compression.setter
    def pupil_compression(self, value: RealArrayTy | Iterable[float | int]):
        if not isinstance(value, np.ndarray):
            value = np.asarray(value, dtype=np.float64)
        if value.shape != (2,):
            raise ValueError(f"Pupil compression must be a 2-element array-like, got shape {value.shape}.")

        self.TheRayAimingSettings.PupilCompressX = float(value[0])
        self.TheRayAimingSettings.PupilCompressY = float(value[1])

    @property
    def use_advanced_convergence(self) -> bool:
        """Whether to use advanced convergence for ray aiming."""
        return self.algorithm == "enhanced" and bool(self.TheRayAimingSettings.UseAdvancedConvergence)

    @use_advanced_convergence.setter
    def use_advanced_convergence(self, value: bool):
        flag = bool(value)
        if self.algorithm != "enhanced" and flag:
            logger.error("Advanced convergence can only be enabled when using the enhanced ray aiming algorithm.")
        else:
            self.TheRayAimingSettings.UseAdvancedConvergence = flag

    @property
    def use_fallback_search_in_cache_setup(self) -> bool:
        """Whether to use fallback search in cache setup for ray aiming."""
        return self.algorithm == "enhanced" and bool(self.TheRayAimingSettings.UseFallbackSearchInCacheSetup)

    @use_fallback_search_in_cache_setup.setter
    def use_fallback_search_in_cache_setup(self, value: bool):
        flag = bool(value)
        if self.algorithm != "enhanced" and flag:
            logger.error(
                "Fallback search in cache setup can only be enabled when using the enhanced ray " "aiming algorithm."
            )
        else:
            self.TheRayAimingSettings.UseFallbackSearchInCacheSetup = flag

    @property
    def num_steps_cache_setup(self) -> int:
        """The number of steps to use for cache setup when using the enhanced ray aiming algorithm."""
        return int(self.TheRayAimingSettings.NumStepsCacheSetup) if self.algorithm == "enhanced" else 0

    @num_steps_cache_setup.setter
    def num_steps_cache_setup(self, value: int):
        if self.algorithm != "enhanced":
            logger.error(
                "Number of steps for cache setup can only be set when using the enhanced ray aiming algorithm."
            )
        else:
            self.TheRayAimingSettings.NumStepsCacheSetup = int(value)

    @property
    def is_enabled(self) -> bool:
        """Whether ray aiming is enabled."""
        return self.mode is not None

    @property
    @raise_if_owner_destroyed("system", "ray aiming settings")
    def owner(self) -> "SeqSystemData":
        """The owning system data."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    @raise_if_disconnected
    def TheRayAimingSettings(self):
        """The underlying system explorer ray aiming settings.

        Type: ``ZOSAPI.SystemData.ISDRayAimingData``
        """
        return self.__TheRayAimingSettings

    def enable(self, mode: _Ty_RayAimingMode):
        """Enable ray aiming with the specified mode."""
        self.mode = mode

    def disable(self):
        """Disable ray aiming."""
        self.mode = None

    def robust(
        self,
        *,
        to_mode: _Ty_RayAimingMode | None = None,
        pupil_shift_x: ConvertableToRealScalarQuantityTy | None = None,
        pupil_shift_y: ConvertableToRealScalarQuantityTy | None = None,
        pupil_shift_z: ConvertableToRealScalarQuantityTy | None = None,
        pupil_compress_x: float | None = None,
        pupil_compress_y: float | None = None,
    ):
        """Enable robust ray aiming algorithm with optional pupil shifts specified.

        Parameters
        ----------
        to_mode : {"paraxial", "real"} | None
            The mode to switch to. If None, the mode will not be changed; unless ray aiming
            is currently switched off in which case it will be set to "paraxial".

        pupil_shift_x : :class:`pint.Quantity` | float | str | None
            The pupil shift in the X direction.
        pupil_shift_y : :class:`pint.Quantity` | float | str | None
            The pupil shift in the Y direction.
        pupil_shift_z : :class:`pint.Quantity` | float | str | None
            The pupil shift in the Z direction.

        pupil_compress_x : float | None
            The pupil compression in the X direction.
        pupil_compress_y : float | None
            The pupil compression in the Y direction.
        """
        if to_mode is not None:
            self.mode = to_mode
        else:
            if self.mode is None:
                self.mode = "paraxial"
        self.algorithm = "robust"

        if pupil_shift_x is not None:
            self.pupil_shift_x = pupil_shift_x
        if pupil_shift_y is not None:
            self.pupil_shift_y = pupil_shift_y
        if pupil_shift_z is not None:
            self.pupil_shift_z = pupil_shift_z

        if pupil_compress_x is not None:
            self.pupil_compress_x = pupil_compress_x
        if pupil_compress_y is not None:
            self.pupil_compress_y = pupil_compress_y

    def enhanced(
        self,
        *,
        to_mode: _Ty_RayAimingMode | None = None,
        pupil_shift_x: ConvertableToRealScalarQuantityTy | None = None,
        pupil_shift_y: ConvertableToRealScalarQuantityTy | None = None,
        pupil_shift_z: ConvertableToRealScalarQuantityTy | None = None,
        pupil_compress_x: float | None = None,
        pupil_compress_y: float | None = None,
        use_advanced_convergence: bool = False,
        use_fallback_search_in_cache_setup: bool = False,
        num_steps_cache_setup: int = 10,
    ):
        """Enable enhanced ray aiming algorithm with the specified options.

        Parameters
        ----------
        to_mode : {"paraxial", "real"} | None
            The mode to switch to. If None, the mode will not be changed; unless ray aiming
            is currently switched off in which case it will be set to "paraxial".

        pupil_shift_x : :class:`pint.Quantity` | float | str | None
            The pupil shift in the X direction.
        pupil_shift_y : :class:`pint.Quantity` | float | str | None
            The pupil shift in the Y direction.
        pupil_shift_z : :class:`pint.Quantity` | float | str | None
            The pupil shift in the Z direction.

        pupil_compress_x : float | None
            The pupil compression in the X direction.
        pupil_compress_y : float | None
            The pupil compression in the Y direction.

        use_advanced_convergence : bool
            Whether to use advanced convergence techniques.
        use_fallback_search_in_cache_setup : bool
            Whether to use fallback search in cache setup.
        num_steps_cache_setup : int
            The number of steps for cache setup.
        """
        if to_mode is not None:
            self.mode = to_mode
        else:
            if self.mode is None:
                self.mode = "paraxial"
        self.algorithm = "enhanced"

        if pupil_shift_x is not None:
            self.pupil_shift_x = pupil_shift_x
        if pupil_shift_y is not None:
            self.pupil_shift_y = pupil_shift_y
        if pupil_shift_z is not None:
            self.pupil_shift_z = pupil_shift_z

        if pupil_compress_x is not None:
            self.pupil_compress_x = pupil_compress_x
        if pupil_compress_y is not None:
            self.pupil_compress_y = pupil_compress_y

        self.use_advanced_convergence = use_advanced_convergence
        self.use_fallback_search_in_cache_setup = use_fallback_search_in_cache_setup
        self.num_steps_cache_setup = num_steps_cache_setup

    def zero_pupil_shifts(self):
        """Set all pupil shifts to zero."""
        if self.auto_compute_pupil_shifts:
            self.auto_compute_pupil_shifts = False
            logger.info("Disabled automatic pupil shift calculation as pupil shifts are being manually set.")
        self.pupil_shift_x = 0
        self.pupil_shift_y = 0
        self.pupil_shift_z = 0
