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

"""System explorer polarization data wrappers."""

import logging
import math
from typing import TYPE_CHECKING, Literal
import weakref

import numpy as np

from ..utilities._type_aliases import (
    ComplexArrayTy,
    ConvertableToRealScalarQuantityTy,
    RealQuantityTy,
)
from ..utilities.misc import PrintableBase, is_iterable
from ..utilities.net import get_zosapi_symbol, raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.units import to_quantity

if TYPE_CHECKING:
    from .base import SystemData

logger = logging.getLogger(__name__)


class BaseSystemPolarization(PrintableBase):
    """Base class for system explorer polarization data."""

    def __init__(self, ThePolarization, owner: "SystemData"):
        """Construct from the underlying `ISDPolarizationData`."""
        self.__ThePolarization = ThePolarization
        self.__owner = weakref.ref(owner)

    def __str__(self) -> str:
        """Make a string representation of the system polarization data."""
        return f"""Polarization Data
    Axis Reference          : {self.axis_reference.upper()}
    Convert Thin-Film Phase : {self.convert_thin_film_phase}"""

    @property
    def axis_reference(self) -> Literal["x", "y", "z"]:
        """The axis reference method for Jones vector to electric field conversions."""
        method_enum = get_zosapi_symbol("SystemData.PolarizationMethod")
        match self.ThePolarization.Method:
            case method_enum.XAxisMethod:
                return "x"
            case method_enum.YAxisMethod:
                return "y"
            case method_enum.ZAxisMethod:
                return "z"
        raise RuntimeError("Unknown polarization axis reference method returned by ZOS-API.")

    @axis_reference.setter
    def axis_reference(self, value: Literal["x", "y", "z"]):
        method_enum = get_zosapi_symbol("SystemData.PolarizationMethod")
        match value.casefold():
            case "x":
                self.ThePolarization.Method = method_enum.XAxisMethod
            case "y":
                self.ThePolarization.Method = method_enum.YAxisMethod
            case "z":
                self.ThePolarization.Method = method_enum.ZAxisMethod
            case _:
                raise ValueError("axis_reference must be 'x', 'y', or 'z'.")

        logger.info(f"Set polarization axis reference to '{value}'.")

    @property
    def convert_thin_film_phase(self) -> bool:
        """Get or set whether to convert thin-film phase to ray equivalent."""
        return bool(self.ThePolarization.ConvertThinFilmPhaseToRayEquivalent)

    @convert_thin_film_phase.setter
    def convert_thin_film_phase(self, value: bool):
        self.ThePolarization.ConvertThinFilmPhaseToRayEquivalent = bool(value)

    @property
    @raise_if_owner_destroyed("system", "polarization data")
    def owner(self) -> "SystemData":
        """The owner of this polarization data object."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    @raise_if_disconnected
    def ThePolarization(self):
        """The underlying system polarization data object.

        Type: ``ZOSAPI.SystemData.ISDPolarizationData``
        """
        return self.__ThePolarization


class SeqSystemPolarization(BaseSystemPolarization):
    """Sequential mode specific system explorer polarization data."""

    def __str__(self) -> str:
        """Make a string representation of the sequential system polarization data."""
        s = super().__str__() + f"\n    Polarized               : {not self.unpolarized}"
        if not self.unpolarized:
            jx, jy = self.Jx, self.Jy
            jx_mag = abs(jx)
            jx_phase = math.atan2(jx.imag, jx.real)
            jy_mag = abs(jy)
            jy_phase = math.atan2(jy.imag, jy.real)
            s += f"\n    Jones Vector Jx         : {jx_mag} exp({jx_phase} i)"
            s += f"\n    Jones Vector Jy         : {jy_mag} exp({jy_phase} i)"
        return s

    def __auto_set_polarized(self):
        if self.unpolarized:
            self.unpolarized = False
            logger.info("Setting system to polarized as Jones vector was modified.")

    @property
    def J(self) -> ComplexArrayTy:
        """Get or set the Jones vector as a complex array of two elements."""
        return np.array([self.Jx, self.Jy], dtype=np.complex128)

    @J.setter
    def J(self, value: ComplexArrayTy | tuple[complex, complex] | complex | float):
        if not is_iterable(value):
            jx = jy = complex(value)  # type: ignore
        else:
            if len(value) != 2:  # pyright: ignore[reportArgumentType]
                raise ValueError("Jones vector must have exactly two elements.")
            jx, jy = value  # pyright: ignore[reportGeneralTypeIssues]
        self.Jx = jx
        self.Jy = jy

    @property
    def Jx(self) -> complex:
        """Get or set the Jones vector x component."""
        mag = self.ThePolarization.Jx
        phase = math.radians(self.ThePolarization.XPhase)
        return mag * complex(math.cos(phase), math.sin(phase))

    @Jx.setter
    def Jx(self, value: complex | float):
        value = complex(value)
        mag = abs(value)
        phase = math.atan2(value.imag, value.real)
        self.__auto_set_polarized()
        self.ThePolarization.Jx = mag
        self.ThePolarization.XPhase = math.degrees(phase)
        logger.info("Set X component of Jones vector to: %f exp(%f i)", mag, phase)

    @property
    def Jy(self) -> complex:
        """Get or set the Jones vector y component."""
        mag = self.ThePolarization.Jy
        phase = math.radians(self.ThePolarization.YPhase)
        return mag * complex(math.cos(phase), math.sin(phase))

    @Jy.setter
    def Jy(self, value: complex | float):
        value = complex(value)
        mag = abs(value)
        phase = math.atan2(value.imag, value.real)
        self.__auto_set_polarized()
        self.ThePolarization.Jy = mag
        self.ThePolarization.YPhase = math.degrees(phase)
        logger.info("Set Y component of Jones vector to: %f exp(%f i)", mag, phase)

    @property
    def jx_magnitude(self) -> float:
        """Get or set the magnitude of the Jones vector x component."""
        return float(self.ThePolarization.Jx)

    @jx_magnitude.setter
    def jx_magnitude(self, value: float):
        self.ThePolarization.Jx = float(value)

    @property
    def jx_phase(self) -> RealQuantityTy:
        """Get or set the phase of the Jones vector x component as a quantity in degrees."""
        return to_quantity(float(self.ThePolarization.XPhase), "deg")

    @jx_phase.setter
    def jx_phase(self, value: ConvertableToRealScalarQuantityTy):
        self.ThePolarization.XPhase = float(to_quantity(value, "deg").m)

    @property
    def jy_magnitude(self) -> float:
        """Get or set the magnitude of the Jones vector y component."""
        return float(self.ThePolarization.Jy)

    @jy_magnitude.setter
    def jy_magnitude(self, value: float):
        self.ThePolarization.Jy = float(value)

    @property
    def jy_phase(self) -> RealQuantityTy:
        """Get or set the phase of the Jones vector y component as a quantity in degrees."""
        return to_quantity(float(self.ThePolarization.YPhase), "deg")

    @jy_phase.setter
    def jy_phase(self, value: ConvertableToRealScalarQuantityTy):
        self.ThePolarization.YPhase = float(to_quantity(value, "deg").m)

    @property
    def unpolarized(self) -> bool:
        """Get or set whether the system is unpolarized."""
        return bool(self.ThePolarization.Unpolarized)

    @unpolarized.setter
    def unpolarized(self, value: bool):
        self.ThePolarization.Unpolarized = bool(value)

    def enable(self):
        """Set the system to polarized."""
        self.unpolarized = False

    def disable(self):
        """Set the system to unpolarized."""
        self.unpolarized = True
