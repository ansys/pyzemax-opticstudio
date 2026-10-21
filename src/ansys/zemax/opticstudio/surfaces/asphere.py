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

"""Aspheric surface types and associated logic."""

from dataclasses import dataclass
import math
from typing import ClassVar, Generic, Literal

import numpy as np

from .. import Quantity
from .._typing import TypeVar
from ..enums import SurfaceType
from ..parameter.asphere_coeff import (
    NormalizationRadiusParameter,
    NormalizedSurfaceRadialPowerCoeffParameter,
    NumPolynomialTermsParameter,
    SurfaceRadialPowerCoeffParameter,
)
from ..parameter.base import _ParameterInfo
from ..utilities._type_aliases import (
    AnyArrayTy,
    BooleanArrayTy,
    ConvertableToRealScalarQuantityTy,
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    RealArrayQuantityTy,
    RealArrayTy,
    RealFlexTy,
    RealQuantityMaybeArrayTy,
    RealQuantityTy,
    RealValueOrQuantityTy,
)
from ..utilities.net import get_zosapi_symbol
from ..utilities.strings import even_power_superscript, power_superscript, quoted
from ..utilities.units import dimensionless_quantity, get_lens_units, lens_quantity, to_quantity
from .surface import Surface, SurfaceData, T_SurfData

T_Coeff = TypeVar("T_Coeff", SurfaceRadialPowerCoeffParameter, NormalizedSurfaceRadialPowerCoeffParameter)


Ty_Coeffs = RealArrayTy | RealArrayQuantityTy | dict[int, ConvertableToRealScalarQuantityTy]


def _parse_even_asph_coeffs(
    coeffs: Ty_Coeffs,
    max_order: int,
    min_terms: int = 0,
    miss_key_fill_value: float = 0.0,
    opsys=None,
) -> RealArrayQuantityTy:
    if isinstance(coeffs, dict):
        if not coeffs:
            return lens_quantity(np.zeros(min_terms), opsys=opsys)

        max_radial_order = max(max(coeffs.keys()), min_terms * 2)
        if max_radial_order > max_order:
            raise ValueError(f"Maximum radial order for coefficients is {max_order}.")
        if any(order % 2 != 0 for order in coeffs.keys()):
            raise ValueError("All radial orders must be even integers.")

        arr = np.zeros((max_radial_order + min_terms) // 2, dtype=np.float64)
        arr.fill(miss_key_fill_value)
        for order, value in coeffs.items():
            index = (order + min_terms) // 2
            arr[index - 1] = float(lens_quantity(value, opsys=opsys).m)
        return lens_quantity(arr, opsys=opsys)
    else:
        qv = lens_quantity(coeffs, opsys=opsys)
        if qv.m.size < min_terms:
            # Pad with zeros to minimum number of terms
            arr = np.zeros(min_terms, dtype=np.float64)
            arr[: qv.m.size] = qv.m
            qv = lens_quantity(arr, opsys=opsys)
        return qv


def _parse_odd_asph_coeffs(
    coeffs: Ty_Coeffs,
    max_order: int,
    miss_key_fill_value: float = 0.0,
    opsys=None,
) -> RealArrayQuantityTy:
    if isinstance(coeffs, dict):
        if not coeffs:
            return lens_quantity(np.array([]), opsys=opsys)

        max_radial_order = max(coeffs.keys())
        if max_radial_order > max_order:
            raise ValueError(f"Maximum radial order for coefficients is {max_order}.")

        arr = np.zeros(max_radial_order, dtype=np.float64)
        arr.fill(miss_key_fill_value)
        for order, value in coeffs.items():
            arr[order - 1] = float(lens_quantity(value, opsys=opsys).m)
        return lens_quantity(arr, opsys=opsys)
    else:
        qv = lens_quantity(coeffs, opsys=opsys)
        return qv


class BaseAsphere(Surface[T_SurfData], Generic[T_Coeff, T_SurfData]):
    """Base class for aspheric surfaces."""

    _is_even: ClassVar[bool] = True

    _static_num_terms: ClassVar[int] = 8
    _start_index: ClassVar[int] = 1

    _min_terms: ClassVar[int] = 0
    _max_radial_power: ClassVar[int] = 8

    @property
    def coeffs(self) -> AnyArrayTy:
        """A :class:`numpy.ndarray` of references to each aspheric term.

        When setting this property, the value can be given as:
            - a dictionary with keys as coefficient numbers and values as the corresponding coefficients
            - an array containing the coefficients in order
            - a :class:`pint.Quantity` representing the coefficients as a single array
        """
        start = self._start_index
        num_terms = self._get_num_terms()
        return np.array([getattr(self, f"_a{n}") for n in range(start, num_terms + start)])

    @coeffs.setter
    def coeffs(self, values: Ty_Coeffs):
        if self._is_even:
            qv = _parse_even_asph_coeffs(
                values,
                max_order=self._max_radial_power,
                min_terms=self._min_terms,
                miss_key_fill_value=math.nan,
                opsys=self.opsys,
            )
        else:
            qv = _parse_odd_asph_coeffs(
                values,
                max_order=self._max_radial_power,
                miss_key_fill_value=math.nan,
                opsys=self.opsys,
            )

        if hasattr(self, "num_terms") and int(self.num_terms) < qv.m.size:
            self.num_terms = qv.m.size

        num_terms = self._get_num_terms()
        for n in range(self._start_index, min(num_terms + self._start_index, qv.m.size + self._start_index)):
            # Fill any missing terms with NaN when coeffs specified as dict of radial
            # power coefficients, such that existing values are preserved.
            if not math.isnan(qv.m[n - self._start_index]):
                getattr(self, f"_a{n}").value = qv.m[n - self._start_index]

    @property
    def has_nonzero_terms(self) -> np.bool_:
        """Whether any of the aspheric terms are non-zero."""
        return np.any(self.get_coeff_values() != 0)

    def _get_num_terms(self) -> int:
        """Get the number of aspheric terms, either from the num_terms parameter or the static value."""
        return int(getattr(self, "num_terms", self._static_num_terms))

    def alpha(self, n: int, value: ConvertableToRealScalarQuantityTy | None = None) -> T_Coeff:
        """Get or set the aspheric coefficient parameter for the ``n``-th term.

        Parameters
        ----------
        n : int
            The number of the aspheric term.

        value : :class:`pint.Quantity` | float | int | str | None
            If provided, the new value for the specified coefficient parameter.

            Default: None, such that the coefficient is not changed.

        Returns
        -------
        coeff_param : :class:`.SurfaceRadialPowerCoeffParameter` | :class:`.NormalizedSurfaceRadialPowerCoeffParameter`
            The aspheric coefficient parameter for the specified term.
        """
        num_terms = self._get_num_terms()
        if n < self._start_index or n >= self._start_index + num_terms:
            raise ValueError(
                f"Coefficient index must be between {self._start_index} and {self._start_index + num_terms - 1}."
            )
        coeff_param = getattr(self, f"_a{n}")
        if value is not None:
            coeff_param.value = value
        return coeff_param

    def radial_power(self, n: int, value: ConvertableToRealScalarQuantityTy | None = None) -> T_Coeff:
        """Get or set the aspheric coefficient parameter for :math:`r^n` term.

        .. hint::

            This is equivalent to :meth:`.BaseAsphere.alpha` with argument ``n//2`` for even aspheres,
            and ``n`` for odd aspheres.

        Parameters
        ----------
        n : int
            The radial power, which must be an even integer if this is an even asphere.

        value : :class:`pint.Quantity` | float | int | str | None
            If provided, the new value for the specified coefficient parameter.

            Default: None, such that the coefficient is not changed.

        Returns
        -------
        coeff_param : :class:`.SurfaceRadialPowerCoeffParameter` | :class:`.NormalizedSurfaceRadialPowerCoeffParameter`
            The aspheric coefficient parameter for the specified radial power.
        """
        if self._is_even and n % 2 != 0:
            raise ValueError("Radial power must be an even integer for an even-asphere type surface.")
        if n < 0:
            raise ValueError("Radial power must be a non-negative integer.")
        return self.alpha(n // 2 if self._is_even else n, value=value)

    def get_coeff_values(self) -> DoubleArrayTy:
        """Make a :class:`numpy.ndarray` of the current values of each aspheric term."""
        start = self._start_index
        num_terms = self._get_num_terms()
        return np.array([float(getattr(self, f"_a{n}")) for n in range(start, num_terms + start)], dtype=np.float64)

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        """Boolean mask indicating valid sag points within the even asphere aperture.

        See :meth:`.Surface.sag_mask` for parameter and return object details.
        """
        return self._std_sag_mask(nx, ny)

    def zero_coeffs(self):
        """Set all aspheric coefficients to zero."""
        for coeff_param in self.coeffs:
            coeff_param.value = 0


class _BaseEvenAsphere(BaseAsphere[T_Coeff, T_SurfData]):
    """Base class for even aspheric surfaces."""

    _is_even = True

    _max_radial_power = 16

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Sag of the even asphere surface, as measured from the vertex along the local z-axis.

        See :meth:`.Surface.sag` for parameter and return object details.
        """
        opsys = self.opsys
        x = lens_quantity(x, opsys=opsys).m
        y = lens_quantity(y, opsys=opsys).m
        r2 = x**2 + y**2

        z = super()._std_sag(x, y).m
        for i, a in enumerate(self.get_coeff_values()):
            if a != 0:
                z += a * r2 ** (i + 1)
        return lens_quantity(z, opsys=opsys)


class _BaseOddAsphere(BaseAsphere[T_Coeff, T_SurfData]):
    """Base class for odd aspheric surfaces."""

    _is_even = False

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Sag of the odd asphere surface, as measured from the vertex along the local z-axis.

        See :meth:`.Surface.sag` for parameter and return object details.
        """
        opsys = self.opsys
        x = lens_quantity(x, opsys=opsys).m
        y = lens_quantity(y, opsys=opsys).m
        r = np.sqrt(x**2 + y**2)

        z = super()._std_sag(x, y).m
        for i, a in enumerate(self.get_coeff_values()):
            if a != 0:
                z += a * r ** (i + 1)
        return lens_quantity(z, opsys=opsys)


@dataclass(init=False, frozen=True)
class EvenAsphereData(SurfaceData):
    """Data associated with a Even Aspheric lens surface."""

    a1: RealQuantityTy = Quantity(0.0, "mm**-1")
    """First even aspheric coefficient (r² term)."""
    a2: RealQuantityTy = Quantity(0.0, "mm**-3")
    """Second even aspheric coefficient (r⁴ term)."""
    a3: RealQuantityTy = Quantity(0.0, "mm**-5")
    """Third even aspheric coefficient (r⁶ term)."""
    a4: RealQuantityTy = Quantity(0.0, "mm**-7")
    """Fourth even aspheric coefficient (r⁸ term)."""
    a5: RealQuantityTy = Quantity(0.0, "mm**-9")
    """Fifth even aspheric coefficient (r¹⁰ term)."""
    a6: RealQuantityTy = Quantity(0.0, "mm**-11")
    """Sixth even aspheric coefficient (r¹² term)."""
    a7: RealQuantityTy = Quantity(0.0, "mm**-13")
    """Seventh even aspheric coefficient (r¹⁴ term)."""
    a8: RealQuantityTy = Quantity(0.0, "mm**-15")
    """Eighth even aspheric coefficient (r¹⁶ term)."""

    _surf_type = SurfaceType.EvenAspheric

    _name_formatter = {
        **SurfaceData._name_formatter,
        "a1": "Alpha 1 (r²)",
        "a2": "Alpha 2 (r⁴)",
        "a3": "Alpha 3 (r⁶)",
        "a4": "Alpha 4 (r⁸)",
        "a5": "Alpha 5 (r¹⁰)",
        "a6": "Alpha 6 (r¹²)",
        "a7": "Alpha 7 (r¹⁴)",
        "a8": "Alpha 8 (r¹⁶)",
    }

    def __init__(
        self,
        *,
        a1: ConvertableToRealScalarQuantityTy = 0.0,
        a2: ConvertableToRealScalarQuantityTy = 0.0,
        a3: ConvertableToRealScalarQuantityTy = 0.0,
        a4: ConvertableToRealScalarQuantityTy = 0.0,
        a5: ConvertableToRealScalarQuantityTy = 0.0,
        a6: ConvertableToRealScalarQuantityTy = 0.0,
        a7: ConvertableToRealScalarQuantityTy = 0.0,
        a8: ConvertableToRealScalarQuantityTy = 0.0,
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        conic: RealValueOrQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        mech_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        chip_zone: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the even aspheric surface data.

        Parameters
        ----------
        a1 : :class:`pint.Quantity` | float | int | str
            First even aspheric coefficient (r² term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a2 : :class:`pint.Quantity` | float | int | str
            Second even aspheric coefficient (r⁴ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`³
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a3 : :class:`pint.Quantity` | float | int | str
            Third even aspheric coefficient (r⁶ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁵
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a4 : :class:`pint.Quantity` | float | int | str
            Fourth even aspheric coefficient (r⁸ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁷
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a5 : :class:`pint.Quantity` | float | int | str
            Fifth even aspheric coefficient (r¹⁰ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁹
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a6 : :class:`pint.Quantity` | float | int | str
            Sixth even aspheric coefficient (r¹² term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`¹¹
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a7 : :class:`pint.Quantity` | float | int | str
            Seventh even aspheric coefficient (r¹⁴ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`¹³
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a8 : :class:`pint.Quantity` | float | int | str
            Eighth even aspheric coefficient (r¹⁶ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`¹⁵
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        radius : :class:`pint.Quantity` | float | int | str
            Radius of curvature of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: infinity, meaning a flat surface.

        conic : float
            Conic constant of the surface.

            Default: 0.0, meaning a spherical surface.

        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        material : str
            Material name applied to the surface.

            Default: "", meaning no material is applied.

        coating : str
            Coating name applied to the surface.

            Default: "", meaning no coating is applied.

        clear_sdia : :class:`pint.Quantity` | float | int | str
            Clear semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        mech_sdia : :class:`pint.Quantity` | float | int | str
            Mechanical semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        chip_zone : :class:`pint.Quantity` | float | int | str
            Chip zone semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tce : :class:`pint.Quantity` | float | int | str
            Thermal coefficient of expansion of the surface.

            If a value is specified without units, it is assumed to be in 1/MK.

            Default: 0.0.
        """
        super().__init__(
            chip_zone=chip_zone,
            clear_sdia=clear_sdia,
            coating=coating,
            conic=conic,
            material=material,
            mech_sdia=mech_sdia,
            radius=radius,
            tce=tce,
            thickness=thickness,
        )
        object.__setattr__(self, "a1", to_quantity(a1, get_lens_units() ** -1))
        object.__setattr__(self, "a2", to_quantity(a2, get_lens_units() ** -3))
        object.__setattr__(self, "a3", to_quantity(a3, get_lens_units() ** -5))
        object.__setattr__(self, "a4", to_quantity(a4, get_lens_units() ** -7))
        object.__setattr__(self, "a5", to_quantity(a5, get_lens_units() ** -9))
        object.__setattr__(self, "a6", to_quantity(a6, get_lens_units() ** -11))
        object.__setattr__(self, "a7", to_quantity(a7, get_lens_units() ** -13))
        object.__setattr__(self, "a8", to_quantity(a8, get_lens_units() ** -15))


class EvenAsphere(_BaseEvenAsphere[SurfaceRadialPowerCoeffParameter, EvenAsphereData]):
    """A sequential even aspheric surface type."""

    data_class_type = EvenAsphereData

    _api_data_name = "ISurfaceEvenAspheric"

    _param_metadata = {
        **Surface._param_metadata,
        "a1": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthEvenOrderTermCell", 2, radial_order=2),
        "a2": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthEvenOrderTermCell", 4, radial_order=4),
        "a3": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthEvenOrderTermCell", 6, radial_order=6),
        "a4": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthEvenOrderTermCell", 8, radial_order=8),
        "a5": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthEvenOrderTermCell", 10, radial_order=10),
        "a6": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthEvenOrderTermCell", 12, radial_order=12),
        "a7": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthEvenOrderTermCell", 14, radial_order=14),
        "a8": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthEvenOrderTermCell", 16, radial_order=16),
    }

    @property
    def a1(self) -> SurfaceRadialPowerCoeffParameter:
        """First aspheric coefficient, for :math:`r^2` term."""
        return self._a1

    @a1.setter
    def a1(self, value: ConvertableToRealScalarQuantityTy):
        self._a1.value = value

    @property
    def a2(self) -> SurfaceRadialPowerCoeffParameter:
        """Second aspheric coefficient, for :math:`r^4` term."""
        return self._a2

    @a2.setter
    def a2(self, value: ConvertableToRealScalarQuantityTy):
        self._a2.value = value

    @property
    def a3(self) -> SurfaceRadialPowerCoeffParameter:
        """Third aspheric coefficient, for :math:`r^6` term."""
        return self._a3

    @a3.setter
    def a3(self, value: ConvertableToRealScalarQuantityTy):
        self._a3.value = value

    @property
    def a4(self) -> SurfaceRadialPowerCoeffParameter:
        """Fourth aspheric coefficient, for :math:`r^8` term."""
        return self._a4

    @a4.setter
    def a4(self, value: ConvertableToRealScalarQuantityTy):
        self._a4.value = value

    @property
    def a5(self) -> SurfaceRadialPowerCoeffParameter:
        """Fifth aspheric coefficient, for :math:`r^10` term."""
        return self._a5

    @a5.setter
    def a5(self, value: ConvertableToRealScalarQuantityTy):
        self._a5.value = value

    @property
    def a6(self) -> SurfaceRadialPowerCoeffParameter:
        """Sixth aspheric coefficient, for :math:`r^12` term."""
        return self._a6

    @a6.setter
    def a6(self, value: ConvertableToRealScalarQuantityTy):
        self._a6.value = value

    @property
    def a7(self) -> SurfaceRadialPowerCoeffParameter:
        """Seventh aspheric coefficient, for :math:`r^14` term."""
        return self._a7

    @a7.setter
    def a7(self, value: ConvertableToRealScalarQuantityTy):
        self._a7.value = value

    @property
    def a8(self) -> SurfaceRadialPowerCoeffParameter:
        """Eighth aspheric coefficient, for :math:`r^16` term."""
        return self._a8

    @a8.setter
    def a8(self, value: ConvertableToRealScalarQuantityTy):
        self._a8.value = value


@dataclass(init=False, frozen=True)
class AlternateEvenAsphereData(SurfaceData):
    """Data associated with an Alternate Even Aspheric lens surface."""

    a1: RealQuantityTy = Quantity(0.0, "mm**-1")
    """First even aspheric coefficient (r² term)."""
    a2: RealQuantityTy = Quantity(0.0, "mm**-3")
    """Second even aspheric coefficient (r⁴ term)."""
    a3: RealQuantityTy = Quantity(0.0, "mm**-5")
    """Third even aspheric coefficient (r⁶ term)."""
    a4: RealQuantityTy = Quantity(0.0, "mm**-7")
    """Fourth even aspheric coefficient (r⁸ term)."""
    a5: RealQuantityTy = Quantity(0.0, "mm**-9")
    """Fifth even aspheric coefficient (r¹⁰ term)."""
    a6: RealQuantityTy = Quantity(0.0, "mm**-11")
    """Sixth even aspheric coefficient (r¹² term)."""
    a7: RealQuantityTy = Quantity(0.0, "mm**-13")
    """Seventh even aspheric coefficient (r¹⁴ term)."""
    a8: RealQuantityTy = Quantity(0.0, "mm**-15")
    """Eighth even aspheric coefficient (r¹⁶ term)."""

    _surf_type = SurfaceType.AlternateEven

    _name_formatter = {
        **SurfaceData._name_formatter,
        "a1": "Alpha 1 (r²)",
        "a2": "Alpha 2 (r⁴)",
        "a3": "Alpha 3 (r⁶)",
        "a4": "Alpha 4 (r⁸)",
        "a5": "Alpha 5 (r¹⁰)",
        "a6": "Alpha 6 (r¹²)",
        "a7": "Alpha 7 (r¹⁴)",
        "a8": "Alpha 8 (r¹⁶)",
    }

    def __init__(
        self,
        *,
        a1: ConvertableToRealScalarQuantityTy = 0.0,
        a2: ConvertableToRealScalarQuantityTy = 0.0,
        a3: ConvertableToRealScalarQuantityTy = 0.0,
        a4: ConvertableToRealScalarQuantityTy = 0.0,
        a5: ConvertableToRealScalarQuantityTy = 0.0,
        a6: ConvertableToRealScalarQuantityTy = 0.0,
        a7: ConvertableToRealScalarQuantityTy = 0.0,
        a8: ConvertableToRealScalarQuantityTy = 0.0,
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        conic: RealValueOrQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        mech_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        chip_zone: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the even aspheric surface data.

        Parameters
        ----------
        a1 : :class:`pint.Quantity` | float | int | str
            First even aspheric coefficient (r² term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a2 : :class:`pint.Quantity` | float | int | str
            Second even aspheric coefficient (r⁴ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`³
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a3 : :class:`pint.Quantity` | float | int | str
            Third even aspheric coefficient (r⁶ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁵
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a4 : :class:`pint.Quantity` | float | int | str
            Fourth even aspheric coefficient (r⁸ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁷
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a5 : :class:`pint.Quantity` | float | int | str
            Fifth even aspheric coefficient (r¹⁰ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁹
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a6 : :class:`pint.Quantity` | float | int | str
            Sixth even aspheric coefficient (r¹² term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`¹¹
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a7 : :class:`pint.Quantity` | float | int | str
            Seventh even aspheric coefficient (r¹⁴ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`¹³
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a8 : :class:`pint.Quantity` | float | int | str
            Eighth even aspheric coefficient (r¹⁶ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`¹⁵
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        radius : :class:`pint.Quantity` | float | int | str
            Radius of curvature of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: infinity, meaning a flat surface.

        conic : float
            Conic constant of the surface.

            Default: 0.0, meaning a spherical surface.

        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        material : str
            Material name applied to the surface.

            Default: "", meaning no material is applied.

        coating : str
            Coating name applied to the surface.

            Default: "", meaning no coating is applied.

        clear_sdia : :class:`pint.Quantity` | float | int | str
            Clear semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        mech_sdia : :class:`pint.Quantity` | float | int | str
            Mechanical semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        chip_zone : :class:`pint.Quantity` | float | int | str
            Chip zone semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tce : :class:`pint.Quantity` | float | int | str
            Thermal coefficient of expansion of the surface.

            If a value is specified without units, it is assumed to be in 1/MK.

            Default: 0.0.
        """
        super().__init__(
            chip_zone=chip_zone,
            clear_sdia=clear_sdia,
            coating=coating,
            conic=conic,
            material=material,
            mech_sdia=mech_sdia,
            radius=radius,
            tce=tce,
            thickness=thickness,
        )
        object.__setattr__(self, "a1", to_quantity(a1, get_lens_units() ** -1))
        object.__setattr__(self, "a2", to_quantity(a2, get_lens_units() ** -3))
        object.__setattr__(self, "a3", to_quantity(a3, get_lens_units() ** -5))
        object.__setattr__(self, "a4", to_quantity(a4, get_lens_units() ** -7))
        object.__setattr__(self, "a5", to_quantity(a5, get_lens_units() ** -9))
        object.__setattr__(self, "a6", to_quantity(a6, get_lens_units() ** -11))
        object.__setattr__(self, "a7", to_quantity(a7, get_lens_units() ** -13))
        object.__setattr__(self, "a8", to_quantity(a8, get_lens_units() ** -15))


class AlternateEvenAsphere(_BaseEvenAsphere[SurfaceRadialPowerCoeffParameter, AlternateEvenAsphereData]):
    """A sequential alternate even aspheric surface type."""

    data_class_type = AlternateEvenAsphereData

    _api_data_name = "ISurfaceAlternateEven"

    _param_metadata = {
        **Surface._param_metadata,
        "a1": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthEvenOrderTermCell", 2, radial_order=2),
        "a2": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthEvenOrderTermCell", 4, radial_order=4),
        "a3": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthEvenOrderTermCell", 6, radial_order=6),
        "a4": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthEvenOrderTermCell", 8, radial_order=8),
        "a5": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthEvenOrderTermCell", 10, radial_order=10),
        "a6": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthEvenOrderTermCell", 12, radial_order=12),
        "a7": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthEvenOrderTermCell", 14, radial_order=14),
        "a8": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthEvenOrderTermCell", 16, radial_order=16),
    }

    @property
    def a1(self) -> SurfaceRadialPowerCoeffParameter:
        """First aspheric coefficient, for :math:`r^2` term."""
        return self._a1

    @a1.setter
    def a1(self, value: ConvertableToRealScalarQuantityTy):
        self._a1.value = value

    @property
    def a2(self) -> SurfaceRadialPowerCoeffParameter:
        """Second aspheric coefficient, for :math:`r^4` term."""
        return self._a2

    @a2.setter
    def a2(self, value: ConvertableToRealScalarQuantityTy):
        self._a2.value = value

    @property
    def a3(self) -> SurfaceRadialPowerCoeffParameter:
        """Third aspheric coefficient, for :math:`r^6` term."""
        return self._a3

    @a3.setter
    def a3(self, value: ConvertableToRealScalarQuantityTy):
        self._a3.value = value

    @property
    def a4(self) -> SurfaceRadialPowerCoeffParameter:
        """Fourth aspheric coefficient, for :math:`r^8` term."""
        return self._a4

    @a4.setter
    def a4(self, value: ConvertableToRealScalarQuantityTy):
        self._a4.value = value

    @property
    def a5(self) -> SurfaceRadialPowerCoeffParameter:
        """Fifth aspheric coefficient, for :math:`r^10` term."""
        return self._a5

    @a5.setter
    def a5(self, value: ConvertableToRealScalarQuantityTy):
        self._a5.value = value

    @property
    def a6(self) -> SurfaceRadialPowerCoeffParameter:
        """Sixth aspheric coefficient, for :math:`r^12` term."""
        return self._a6

    @a6.setter
    def a6(self, value: ConvertableToRealScalarQuantityTy):
        self._a6.value = value

    @property
    def a7(self) -> SurfaceRadialPowerCoeffParameter:
        """Seventh aspheric coefficient, for :math:`r^14` term."""
        return self._a7

    @a7.setter
    def a7(self, value: ConvertableToRealScalarQuantityTy):
        self._a7.value = value

    @property
    def a8(self) -> SurfaceRadialPowerCoeffParameter:
        """Eighth aspheric coefficient, for :math:`r^16` term."""
        return self._a8

    @a8.setter
    def a8(self, value: ConvertableToRealScalarQuantityTy):
        self._a8.value = value


def _format_even_asphere_coeffs(coeffs: DoubleArrayQuantityTy) -> str:
    s = ""
    for i in range(coeffs.m.size):
        alpha = coeffs[i]  # pyright: ignore[reportIndexIssue]
        if alpha != 0:
            s += f"a(p{even_power_superscript(i + 1)}) = {alpha:~P}, "
    return s.strip(", ") if s else "All coefficients are zero."


@dataclass(init=False, frozen=True)
class ExtendedEvenAsphereData(SurfaceData):
    """Data associated with an Extended Even Aspheric lens surface."""

    norm_radius: RealQuantityTy = Quantity(100.0, "mm")
    """Normalization radius for the aspheric coefficients."""
    coeffs: DoubleArrayQuantityTy = Quantity(np.array([]), "mm")
    """Even aspheric coefficients for the lens surface."""

    _surf_type = SurfaceType.ExtendedAsphere

    _name_formatter = {
        **SurfaceData._name_formatter,
        "norm_radius": "Normalization Radius",
        "coeffs": "Coefficients",
    }

    _value_formatter = {
        **SurfaceData._value_formatter,
        "coeffs": _format_even_asphere_coeffs,
    }

    _split_field_table_columns = {
        **SurfaceData._split_field_table_columns,
        "coeffs": lambda v: tuple((f"a{i + 1}", f"a(p{even_power_superscript(i + 1)})") for i in range(v.m.size)),
    }

    def __init__(
        self,
        coeffs: Ty_Coeffs | None = None,
        *,
        norm_radius: ConvertableToRealScalarQuantityTy = 100.0,
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        conic: RealValueOrQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        mech_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        chip_zone: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the extended even aspheric surface data.

        Parameters
        ----------
        coeffs : :class:`numpy.ndarray` or :class:`pint.Quantity` of array or dict
            Even aspheric coefficients for the lens surface.

            This can be given as:

                - a dictionary with keys as coefficient numbers and values as the corresponding coefficients
                - an array containing the coefficients in order
                - a :class:`pint.Quantity` representing the coefficients as a single array

            Any values specified without units are assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: None, meaning no coefficients are specified.

        norm_radius : :class:`pint.Quantity` | float | int | str
            Normalization radius for the aspheric coefficients.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 100.0.

        radius : :class:`pint.Quantity` | float | int | str
            Radius of curvature of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: infinity, meaning a flat surface.

        conic : float
            Conic constant of the surface.

            Default: 0.0, meaning a spherical surface.

        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        material : str
            Material name applied to the surface.

            Default: "", meaning no material is applied.

        coating : str
            Coating name applied to the surface.

            Default: "", meaning no coating is applied.

        clear_sdia : :class:`pint.Quantity` | float | int | str
            Clear semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        mech_sdia : :class:`pint.Quantity` | float | int | str
            Mechanical semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        chip_zone : :class:`pint.Quantity` | float | int | str
            Chip zone semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tce : :class:`pint.Quantity` | float | int | str
            Thermal coefficient of expansion of the surface.

            If a value is specified without units, it is assumed to be in 1/MK.

            Default: 0.0.
        """
        super().__init__(
            chip_zone=chip_zone,
            clear_sdia=clear_sdia,
            coating=coating,
            conic=conic,
            material=material,
            mech_sdia=mech_sdia,
            radius=radius,
            tce=tce,
            thickness=thickness,
        )
        object.__setattr__(self, "norm_radius", lens_quantity(norm_radius))
        if coeffs is None:
            coeffs = lens_quantity(np.array([]))
        object.__setattr__(self, "coeffs", _parse_even_asph_coeffs(coeffs, max_order=240))


class ExtendedEvenAsphere(_BaseEvenAsphere[NormalizedSurfaceRadialPowerCoeffParameter, ExtendedEvenAsphereData]):
    """A sequential extended even aspheric surface type."""

    data_class_type = ExtendedEvenAsphereData

    _api_data_name = "ISurfaceExtendedAsphere"

    _max_radial_power = 240

    _param_metadata = {
        **Surface._param_metadata,
        "norm_radius": _ParameterInfo(NormalizationRadiusParameter, "TheData.NormRadiusCell"),
        "num_terms": _ParameterInfo(NumPolynomialTermsParameter, "TheData.NumberOfTermsCell", max_terms=240),
    }

    def _reset_dynamic_param_metadata(self):
        super()._reset_dynamic_param_metadata()
        for n in range(1, self.num_terms.value + 1):
            self._dynamic_param_metadata[f"a{n}"] = _ParameterInfo(
                NormalizedSurfaceRadialPowerCoeffParameter,
                "TheData.Coeff_P_NthEvenPowerCell",
                2 * n,
                radial_order=2 * n,
            )

    @property
    def norm_radius(self) -> NormalizationRadiusParameter:
        """Normalization radius parameter."""
        return self._norm_radius

    @norm_radius.setter
    def norm_radius(self, value: ConvertableToRealScalarQuantityTy):
        self._norm_radius.value = value

    @property
    def num_terms(self) -> NumPolynomialTermsParameter:
        """Number of polynomial terms parameter."""
        return self._num_terms

    @num_terms.setter
    def num_terms(self, value: int):
        old_value = self.num_terms.value
        self._num_terms.value = value
        if old_value != value:
            # TODO (sjr) This refreshes all parameters, which renders any existing references
            #            invalid. Add argumnent to _init_params to only add new parameters and
            #            delete removed ones, whilst leaving existing ones intact?
            self._init_params()


@dataclass(init=False, frozen=True)
class QTypeAsphereData(SurfaceData):
    """Data associated with a Q-Type Aspheric lens surface."""

    qtype: Literal["Qbfs", "Qcon"] = "Qbfs"
    """Q-Type aspheric surface type, either 'Qbfs' or 'Qcon'."""
    norm_radius: RealQuantityTy = Quantity(1.0, "mm")
    """Normalization radius for the aspheric coefficients."""
    coeffs: DoubleArrayQuantityTy = Quantity(np.array([]), "mm")
    """Even aspheric coefficients for the lens surface."""

    _surf_type = SurfaceType.QTypeAsphere

    _name_formatter = {
        **SurfaceData._name_formatter,
        "qtype": "Type",
        "norm_radius": "Normalization Radius",
        "coeffs": "Coefficients",
    }

    _value_formatter = {
        **SurfaceData._value_formatter,
        "qtype": quoted,
        "coeffs": _format_even_asphere_coeffs,
    }

    _split_field_table_columns = {
        **SurfaceData._split_field_table_columns,
        "coeffs": lambda v: tuple((f"a{i + 1}", f"a(p{even_power_superscript(i + 1)})") for i in range(v.m.size)),
    }

    def __init__(
        self,
        coeffs: Ty_Coeffs | None = None,
        *,
        qtype: Literal["Qbfs", "Qcon", 0, 1] = "Qbfs",
        norm_radius: ConvertableToRealScalarQuantityTy = 1.0,
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        conic: RealValueOrQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        mech_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        chip_zone: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the Q-Type aspheric surface data.

        Parameters
        ----------
        coeffs : :class:`numpy.ndarray` or :class:`pint.Quantity` of array or dict
            Even aspheric coefficients for the lens surface.

            This can be given as:

                - a dictionary with keys as coefficient numbers and values as the corresponding coefficients
                - an array containing the coefficients in order
                - a :class:`pint.Quantity` representing the coefficients as a single array

            Any values specified without units are assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: None, meaning no coefficients are specified.

        qtype : {"Qbfs", "Qcon", 0, 1}
            Type of the Q-Type aspheric surface.

            Default: "Qbfs".

        norm_radius : :class:`pint.Quantity` | float | int | str
            Normalization radius for the aspheric coefficients.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

        radius : :class:`pint.Quantity` | float | int | str
            Radius of curvature of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: infinity, meaning a flat surface.

        conic : float
            Conic constant of the surface.

            Default: 0.0, meaning a spherical surface.

        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        material : str
            Material name applied to the surface.

            Default: "", meaning no material is applied.

        coating : str
            Coating name applied to the surface.

            Default: "", meaning no coating is applied.

        clear_sdia : :class:`pint.Quantity` | float | int | str
            Clear semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        mech_sdia : :class:`pint.Quantity` | float | int | str
            Mechanical semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        chip_zone : :class:`pint.Quantity` | float | int | str
            Chip zone semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tce : :class:`pint.Quantity` | float | int | str
            Thermal coefficient of expansion of the surface.

            If a value is specified without units, it is assumed to be in 1/MK.

            Default: 0.0.
        """
        super().__init__(
            chip_zone=chip_zone,
            clear_sdia=clear_sdia,
            coating=coating,
            conic=conic,
            material=material,
            mech_sdia=mech_sdia,
            radius=radius,
            tce=tce,
            thickness=thickness,
        )

        if qtype == 0:
            qtype = "Qbfs"
        elif qtype == 1:
            qtype = "Qcon"
        object.__setattr__(self, "qtype", qtype)
        object.__setattr__(self, "norm_radius", lens_quantity(norm_radius))
        if coeffs is None:
            coeffs = lens_quantity(np.array([]))
        object.__setattr__(self, "coeffs", _parse_even_asph_coeffs(coeffs, max_order=100, min_terms=2))


class QTypeAsphere(BaseAsphere[NormalizedSurfaceRadialPowerCoeffParameter, QTypeAsphereData]):
    """A sequential Q-Type aspheric surface type."""

    data_class_type = QTypeAsphereData

    _api_data_name = "ISurfaceQTypeAsphere"

    _param_metadata = {
        **Surface._param_metadata,
        "norm_radius": _ParameterInfo(NormalizationRadiusParameter, "TheData.NormRadiusCell"),
        "num_terms": _ParameterInfo(
            NumPolynomialTermsParameter, "TheData.NumberOfTermsCell", min_terms=2, max_terms=100
        ),
    }

    _start_index = 0

    _min_terms = 2
    _max_radial_power = 200

    def _reset_dynamic_param_metadata(self):
        super()._reset_dynamic_param_metadata()
        for n in range(self.num_terms.value):
            self._dynamic_param_metadata[f"a{n}"] = _ParameterInfo(
                NormalizedSurfaceRadialPowerCoeffParameter,
                "TheData.AnCell",
                n,
                radial_order=2 * n,
            )

    @property
    def qtype(self) -> Literal["Qbfs", "Qcon"]:
        """Q-Type aspheric surface type."""
        qtype = int(self.TheData.QType)
        if qtype == 0:
            return "Qbfs"
        elif qtype == 1:
            return "Qcon"
        raise ValueError(f"Unknown Q-Type value returned from ZOS-API: {qtype}")

    @qtype.setter
    def qtype(self, value: Literal["Qbfs", "Qcon", 0, 1]):
        QTypes = get_zosapi_symbol("Editors.LDE.QTypes")
        match value:
            case "Qbfs" | 0:
                self.TheData.QType = QTypes.Qbfs
            case "Qcon" | 1:
                self.TheData.QType = QTypes.Qcon
            case _:
                raise ValueError("qtype must be 'Qbfs' (or 0), or 'Qcon' (or 1).")

    @property
    def norm_radius(self) -> NormalizationRadiusParameter:
        """Normalization radius parameter."""
        return self._norm_radius

    @norm_radius.setter
    def norm_radius(self, value: ConvertableToRealScalarQuantityTy):
        self._norm_radius.value = value

    @property
    def num_terms(self) -> NumPolynomialTermsParameter:
        """Number of polynomial terms parameter."""
        return self._num_terms

    @num_terms.setter
    def num_terms(self, value: int):
        old_value = self.num_terms.value
        self._num_terms.value = value
        if old_value != value:
            # TODO (sjr) This refreshes all parameters, which renders any existing references
            #            invalid. Add argumnent to _init_params to only add new parameters and
            #            delete removed ones, whilst leaving existing ones intact?
            self._init_params()


@dataclass(init=False, frozen=True)
class OddAsphereData(SurfaceData):
    """Data associated with an Odd Aspheric lens surface."""

    a1: RealQuantityTy = Quantity(0.0)
    """Odd aspheric coefficient (r¹ term)."""
    a2: RealQuantityTy = Quantity(0.0, "mm**-1")
    """Odd aspheric coefficient (r² term)."""
    a3: RealQuantityTy = Quantity(0.0, "mm**-2")
    """Odd aspheric coefficient (r³ term)."""
    a4: RealQuantityTy = Quantity(0.0, "mm**-3")
    """Odd aspheric coefficient (r⁴ term)."""
    a5: RealQuantityTy = Quantity(0.0, "mm**-4")
    """Odd aspheric coefficient (r⁵ term)."""
    a6: RealQuantityTy = Quantity(0.0, "mm**-5")
    """Odd aspheric coefficient (r⁶ term)."""
    a7: RealQuantityTy = Quantity(0.0, "mm**-6")
    """Odd aspheric coefficient (r⁷ term)."""
    a8: RealQuantityTy = Quantity(0.0, "mm**-7")
    """Odd aspheric coefficient (r⁸ term)."""

    _surf_type = SurfaceType.OddAsphere

    _name_formatter = {
        **SurfaceData._name_formatter,
        "a1": "Alpha 1 (r¹)",
        "a2": "Alpha 2 (r²)",
        "a3": "Alpha 3 (r³)",
        "a4": "Alpha 4 (r⁴)",
        "a5": "Alpha 5 (r⁵)",
        "a6": "Alpha 6 (r⁶)",
        "a7": "Alpha 7 (r⁷)",
        "a8": "Alpha 8 (r⁸)",
    }

    def __init__(
        self,
        *,
        a1: ConvertableToRealScalarQuantityTy = 0.0,
        a2: ConvertableToRealScalarQuantityTy = 0.0,
        a3: ConvertableToRealScalarQuantityTy = 0.0,
        a4: ConvertableToRealScalarQuantityTy = 0.0,
        a5: ConvertableToRealScalarQuantityTy = 0.0,
        a6: ConvertableToRealScalarQuantityTy = 0.0,
        a7: ConvertableToRealScalarQuantityTy = 0.0,
        a8: ConvertableToRealScalarQuantityTy = 0.0,
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        conic: RealValueOrQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        mech_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        chip_zone: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the odd aspheric surface data.

        Parameters
        ----------
        a1 : :class:`pint.Quantity` | float | int | str
            First odd aspheric coefficient (r¹ term).

            This term is dimensionless.

            Default: 0.0.

        a2 : :class:`pint.Quantity` | float | int | str
            Second odd aspheric coefficient (r² term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a3 : :class:`pint.Quantity` | float | int | str
            Third odd aspheric coefficient (r³ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`²

            Default: 0.0.

        a4 : :class:`pint.Quantity` | float | int | str
            Fourth odd aspheric coefficient (r⁴ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`³
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a5 : :class:`pint.Quantity` | float | int | str
            Fifth odd aspheric coefficient (r⁵ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁴
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a6 : :class:`pint.Quantity` | float | int | str
            Sixth odd aspheric coefficient (r⁶ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁵
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a7 : :class:`pint.Quantity` | float | int | str
            Seventh odd aspheric coefficient (r⁷ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁶
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a8 : :class:`pint.Quantity` | float | int | str
            Eighth odd aspheric coefficient (r⁸ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁷
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        radius : :class:`pint.Quantity` | float | int | str
            Radius of curvature of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: infinity, meaning a flat surface.

        conic : float
            Conic constant of the surface.

            Default: 0.0, meaning a spherical surface.

        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        material : str
            Material name applied to the surface.

            Default: "", meaning no material is applied.

        coating : str
            Coating name applied to the surface.

            Default: "", meaning no coating is applied.

        clear_sdia : :class:`pint.Quantity` | float | int | str
            Clear semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        mech_sdia : :class:`pint.Quantity` | float | int | str
            Mechanical semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        chip_zone : :class:`pint.Quantity` | float | int | str
            Chip zone semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tce : :class:`pint.Quantity` | float | int | str
            Thermal coefficient of expansion of the surface.

            If a value is specified without units, it is assumed to be in 1/MK.

            Default: 0.0.
        """
        super().__init__(
            chip_zone=chip_zone,
            clear_sdia=clear_sdia,
            coating=coating,
            conic=conic,
            material=material,
            mech_sdia=mech_sdia,
            radius=radius,
            tce=tce,
            thickness=thickness,
        )
        object.__setattr__(self, "a1", dimensionless_quantity(a1))
        object.__setattr__(self, "a2", to_quantity(a2, get_lens_units() ** -1))
        object.__setattr__(self, "a3", to_quantity(a3, get_lens_units() ** -2))
        object.__setattr__(self, "a4", to_quantity(a4, get_lens_units() ** -3))
        object.__setattr__(self, "a5", to_quantity(a5, get_lens_units() ** -4))
        object.__setattr__(self, "a6", to_quantity(a6, get_lens_units() ** -5))
        object.__setattr__(self, "a7", to_quantity(a7, get_lens_units() ** -6))
        object.__setattr__(self, "a8", to_quantity(a8, get_lens_units() ** -7))


class OddAsphere(_BaseOddAsphere[SurfaceRadialPowerCoeffParameter, OddAsphereData]):
    """A sequential odd aspheric surface type."""

    data_class_type = OddAsphereData

    _api_data_name = "ISurfaceOddAsphere"

    _param_metadata = {
        **Surface._param_metadata,
        "a1": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthOrderTermCell", 1, radial_order=1),
        "a2": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthOrderTermCell", 2, radial_order=2),
        "a3": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthOrderTermCell", 3, radial_order=3),
        "a4": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthOrderTermCell", 4, radial_order=4),
        "a5": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthOrderTermCell", 5, radial_order=5),
        "a6": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthOrderTermCell", 6, radial_order=6),
        "a7": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthOrderTermCell", 7, radial_order=7),
        "a8": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthOrderTermCell", 8, radial_order=8),
    }

    @property
    def a1(self) -> SurfaceRadialPowerCoeffParameter:
        """First aspheric coefficient, for :math:`r^1` term."""
        return self._a1

    @a1.setter
    def a1(self, value: ConvertableToRealScalarQuantityTy):
        self._a1.value = value

    @property
    def a2(self) -> SurfaceRadialPowerCoeffParameter:
        """Second aspheric coefficient, for :math:`r^2` term."""
        return self._a2

    @a2.setter
    def a2(self, value: ConvertableToRealScalarQuantityTy):
        self._a2.value = value

    @property
    def a3(self) -> SurfaceRadialPowerCoeffParameter:
        """Third aspheric coefficient, for :math:`r^3` term."""
        return self._a3

    @a3.setter
    def a3(self, value: ConvertableToRealScalarQuantityTy):
        self._a3.value = value

    @property
    def a4(self) -> SurfaceRadialPowerCoeffParameter:
        """Fourth aspheric coefficient, for :math:`r^4` term."""
        return self._a4

    @a4.setter
    def a4(self, value: ConvertableToRealScalarQuantityTy):
        self._a4.value = value

    @property
    def a5(self) -> SurfaceRadialPowerCoeffParameter:
        """Fifth aspheric coefficient, for :math:`r^5` term."""
        return self._a5

    @a5.setter
    def a5(self, value: ConvertableToRealScalarQuantityTy):
        self._a5.value = value

    @property
    def a6(self) -> SurfaceRadialPowerCoeffParameter:
        """Sixth aspheric coefficient, for :math:`r^6` term."""
        return self._a6

    @a6.setter
    def a6(self, value: ConvertableToRealScalarQuantityTy):
        self._a6.value = value

    @property
    def a7(self) -> SurfaceRadialPowerCoeffParameter:
        """Seventh aspheric coefficient, for :math:`r^7` term."""
        return self._a7

    @a7.setter
    def a7(self, value: ConvertableToRealScalarQuantityTy):
        self._a7.value = value

    @property
    def a8(self) -> SurfaceRadialPowerCoeffParameter:
        """Eighth aspheric coefficient, for :math:`r^8` term."""
        return self._a8

    @a8.setter
    def a8(self, value: ConvertableToRealScalarQuantityTy):
        self._a8.value = value


@dataclass(init=False, frozen=True)
class AlternateOddAsphereData(SurfaceData):
    """Data associated with an Alternate Odd Aspheric lens surface."""

    a1: RealQuantityTy = Quantity(0.0)
    """Odd aspheric coefficient (r¹ term)."""
    a2: RealQuantityTy = Quantity(0.0, "mm**-1")
    """Odd aspheric coefficient (r² term)."""
    a3: RealQuantityTy = Quantity(0.0, "mm**-2")
    """Odd aspheric coefficient (r³ term)."""
    a4: RealQuantityTy = Quantity(0.0, "mm**-3")
    """Odd aspheric coefficient (r⁴ term)."""
    a5: RealQuantityTy = Quantity(0.0, "mm**-4")
    """Odd aspheric coefficient (r⁵ term)."""
    a6: RealQuantityTy = Quantity(0.0, "mm**-5")
    """Odd aspheric coefficient (r⁶ term)."""
    a7: RealQuantityTy = Quantity(0.0, "mm**-6")
    """Odd aspheric coefficient (r⁷ term)."""
    a8: RealQuantityTy = Quantity(0.0, "mm**-7")
    """Odd aspheric coefficient (r⁸ term)."""

    _surf_type = SurfaceType.AlternateOdd

    _name_formatter = {
        **SurfaceData._name_formatter,
        "a1": "Alpha 1 (r¹)",
        "a2": "Alpha 2 (r²)",
        "a3": "Alpha 3 (r³)",
        "a4": "Alpha 4 (r⁴)",
        "a5": "Alpha 5 (r⁵)",
        "a6": "Alpha 6 (r⁶)",
        "a7": "Alpha 7 (r⁷)",
        "a8": "Alpha 8 (r⁸)",
    }

    def __init__(
        self,
        *,
        a1: ConvertableToRealScalarQuantityTy = 0.0,
        a2: ConvertableToRealScalarQuantityTy = 0.0,
        a3: ConvertableToRealScalarQuantityTy = 0.0,
        a4: ConvertableToRealScalarQuantityTy = 0.0,
        a5: ConvertableToRealScalarQuantityTy = 0.0,
        a6: ConvertableToRealScalarQuantityTy = 0.0,
        a7: ConvertableToRealScalarQuantityTy = 0.0,
        a8: ConvertableToRealScalarQuantityTy = 0.0,
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        conic: RealValueOrQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        mech_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        chip_zone: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the odd aspheric surface data.

        Parameters
        ----------
        a1 : :class:`pint.Quantity` | float | int | str
            First odd aspheric coefficient (r¹ term).

            This term is dimensionless.

            Default: 0.0.

        a2 : :class:`pint.Quantity` | float | int | str
            Second odd aspheric coefficient (r² term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a3 : :class:`pint.Quantity` | float | int | str
            Third odd aspheric coefficient (r³ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`²

            Default: 0.0.

        a4 : :class:`pint.Quantity` | float | int | str
            Fourth odd aspheric coefficient (r⁴ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`³
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a5 : :class:`pint.Quantity` | float | int | str
            Fifth odd aspheric coefficient (r⁵ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁴
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a6 : :class:`pint.Quantity` | float | int | str
            Sixth odd aspheric coefficient (r⁶ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁵
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a7 : :class:`pint.Quantity` | float | int | str
            Seventh odd aspheric coefficient (r⁷ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁶
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        a8 : :class:`pint.Quantity` | float | int | str
            Eighth odd aspheric coefficient (r⁸ term).

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`⁷
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        radius : :class:`pint.Quantity` | float | int | str
            Radius of curvature of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: infinity, meaning a flat surface.

        conic : float
            Conic constant of the surface.

            Default: 0.0, meaning a spherical surface.

        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        material : str
            Material name applied to the surface.

            Default: "", meaning no material is applied.

        coating : str
            Coating name applied to the surface.

            Default: "", meaning no coating is applied.

        clear_sdia : :class:`pint.Quantity` | float | int | str
            Clear semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        mech_sdia : :class:`pint.Quantity` | float | int | str
            Mechanical semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        chip_zone : :class:`pint.Quantity` | float | int | str
            Chip zone semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tce : :class:`pint.Quantity` | float | int | str
            Thermal coefficient of expansion of the surface.

            If a value is specified without units, it is assumed to be in 1/MK.

            Default: 0.0.
        """
        super().__init__(
            chip_zone=chip_zone,
            clear_sdia=clear_sdia,
            coating=coating,
            conic=conic,
            material=material,
            mech_sdia=mech_sdia,
            radius=radius,
            tce=tce,
            thickness=thickness,
        )
        object.__setattr__(self, "a1", dimensionless_quantity(a1))
        object.__setattr__(self, "a2", to_quantity(a2, get_lens_units() ** -1))
        object.__setattr__(self, "a3", to_quantity(a3, get_lens_units() ** -2))
        object.__setattr__(self, "a4", to_quantity(a4, get_lens_units() ** -3))
        object.__setattr__(self, "a5", to_quantity(a5, get_lens_units() ** -4))
        object.__setattr__(self, "a6", to_quantity(a6, get_lens_units() ** -5))
        object.__setattr__(self, "a7", to_quantity(a7, get_lens_units() ** -6))
        object.__setattr__(self, "a8", to_quantity(a8, get_lens_units() ** -7))


class AlternateOddAsphere(_BaseOddAsphere[SurfaceRadialPowerCoeffParameter, AlternateOddAsphereData]):
    """A sequential alternate odd aspheric surface type."""

    data_class_type = AlternateOddAsphereData

    _api_data_name = "ISurfaceAlternateOdd"

    _param_metadata = {
        **Surface._param_metadata,
        "a1": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthOrderTermCell", 1, radial_order=1),
        "a2": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthOrderTermCell", 2, radial_order=2),
        "a3": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthOrderTermCell", 3, radial_order=3),
        "a4": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthOrderTermCell", 4, radial_order=4),
        "a5": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthOrderTermCell", 5, radial_order=5),
        "a6": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthOrderTermCell", 6, radial_order=6),
        "a7": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthOrderTermCell", 7, radial_order=7),
        "a8": _ParameterInfo(SurfaceRadialPowerCoeffParameter, "TheData.NthOrderTermCell", 8, radial_order=8),
    }

    @property
    def a1(self) -> SurfaceRadialPowerCoeffParameter:
        """First aspheric coefficient, for :math:`r^1` term."""
        return self._a1

    @a1.setter
    def a1(self, value: ConvertableToRealScalarQuantityTy):
        self._a1.value = value

    @property
    def a2(self) -> SurfaceRadialPowerCoeffParameter:
        """Second aspheric coefficient, for :math:`r^2` term."""
        return self._a2

    @a2.setter
    def a2(self, value: ConvertableToRealScalarQuantityTy):
        self._a2.value = value

    @property
    def a3(self) -> SurfaceRadialPowerCoeffParameter:
        """Third aspheric coefficient, for :math:`r^3` term."""
        return self._a3

    @a3.setter
    def a3(self, value: ConvertableToRealScalarQuantityTy):
        self._a3.value = value

    @property
    def a4(self) -> SurfaceRadialPowerCoeffParameter:
        """Fourth aspheric coefficient, for :math:`r^4` term."""
        return self._a4

    @a4.setter
    def a4(self, value: ConvertableToRealScalarQuantityTy):
        self._a4.value = value

    @property
    def a5(self) -> SurfaceRadialPowerCoeffParameter:
        """Fifth aspheric coefficient, for :math:`r^5` term."""
        return self._a5

    @a5.setter
    def a5(self, value: ConvertableToRealScalarQuantityTy):
        self._a5.value = value

    @property
    def a6(self) -> SurfaceRadialPowerCoeffParameter:
        """Sixth aspheric coefficient, for :math:`r^6` term."""
        return self._a6

    @a6.setter
    def a6(self, value: ConvertableToRealScalarQuantityTy):
        self._a6.value = value

    @property
    def a7(self) -> SurfaceRadialPowerCoeffParameter:
        """Seventh aspheric coefficient, for :math:`r^7` term."""
        return self._a7

    @a7.setter
    def a7(self, value: ConvertableToRealScalarQuantityTy):
        self._a7.value = value

    @property
    def a8(self) -> SurfaceRadialPowerCoeffParameter:
        """Eighth aspheric coefficient, for :math:`r^8` term."""
        return self._a8

    @a8.setter
    def a8(self, value: ConvertableToRealScalarQuantityTy):
        self._a8.value = value


def _format_odd_asphere_coeffs(coeffs: DoubleArrayQuantityTy) -> str:
    s = ""
    for i in range(coeffs.m.size):
        alpha = coeffs[i]  # pyright: ignore[reportIndexIssue]
        if alpha != 0:
            s += f"a(p{power_superscript(i + 1)}) = {alpha:~P}, "
    return s.strip(", ") if s else "All coefficients are zero."


@dataclass(init=False, frozen=True)
class ExtendedOddAsphereData(SurfaceData):
    """Data associated with an Extended Odd Aspheric lens surface."""

    norm_radius: RealQuantityTy = Quantity(100.0, "mm")
    """Normalization radius for the aspheric coefficients."""
    coeffs: DoubleArrayQuantityTy = Quantity(np.array([]), "mm")
    """Odd aspheric coefficients for the lens surface."""

    _surf_type = SurfaceType.ExtendedOddAsphere

    _name_formatter = {
        **SurfaceData._name_formatter,
        "norm_radius": "Normalization Radius",
        "coeffs": "Coefficients",
    }

    _value_formatter = {
        **SurfaceData._value_formatter,
        "coeffs": _format_odd_asphere_coeffs,
    }

    _split_field_table_columns = {
        **SurfaceData._split_field_table_columns,
        "coeffs": lambda v: tuple((f"a{i + 1}", f"a(p{power_superscript(i + 1)})") for i in range(v.m.size)),
    }

    def __init__(
        self,
        coeffs: Ty_Coeffs | None = None,
        *,
        norm_radius: ConvertableToRealScalarQuantityTy = 100.0,
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        conic: RealValueOrQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        mech_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        chip_zone: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the extended odd aspheric surface data.

        Parameters
        ----------
        coeffs : :class:`numpy.ndarray` or :class:`pint.Quantity` of array or dict
            Odd aspheric coefficients for the lens surface.

            This can be given as:

                - a dictionary with keys as coefficient numbers and values as the corresponding coefficients
                - an array containing the coefficients in order
                - a :class:`pint.Quantity` representing the coefficients as a single array

            Any values specified without units are assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: None, meaning no coefficients are specified.

        norm_radius : :class:`pint.Quantity` | float | int | str
            Normalization radius for the aspheric coefficients.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 100.0.

        radius : :class:`pint.Quantity` | float | int | str
            Radius of curvature of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: infinity, meaning a flat surface.

        conic : float
            Conic constant of the surface.

            Default: 0.0, meaning a spherical surface.

        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        material : str
            Material name applied to the surface.

            Default: "", meaning no material is applied.

        coating : str
            Coating name applied to the surface.

            Default: "", meaning no coating is applied.

        clear_sdia : :class:`pint.Quantity` | float | int | str
            Clear semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        mech_sdia : :class:`pint.Quantity` | float | int | str
            Mechanical semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        chip_zone : :class:`pint.Quantity` | float | int | str
            Chip zone semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tce : :class:`pint.Quantity` | float | int | str
            Thermal coefficient of expansion of the surface.

            If a value is specified without units, it is assumed to be in 1/MK.

            Default: 0.0.
        """
        super().__init__(
            chip_zone=chip_zone,
            clear_sdia=clear_sdia,
            coating=coating,
            conic=conic,
            material=material,
            mech_sdia=mech_sdia,
            radius=radius,
            tce=tce,
            thickness=thickness,
        )
        object.__setattr__(self, "norm_radius", lens_quantity(norm_radius))
        if coeffs is None:
            coeffs = lens_quantity(np.array([]))
        object.__setattr__(self, "coeffs", _parse_odd_asph_coeffs(coeffs, max_order=240))


class ExtendedOddAsphere(_BaseOddAsphere[NormalizedSurfaceRadialPowerCoeffParameter, ExtendedOddAsphereData]):
    """A sequential extended odd aspheric surface type."""

    data_class_type = ExtendedOddAsphereData

    _api_data_name = "ISurfaceExtendedOddAsphere"

    _param_metadata = {
        **Surface._param_metadata,
        "norm_radius": _ParameterInfo(NormalizationRadiusParameter, "TheData.NormRadiusCell"),
        "num_terms": _ParameterInfo(NumPolynomialTermsParameter, "TheData.NumberOfTermsCell", max_terms=240),
    }

    _max_radial_power = 240

    def _reset_dynamic_param_metadata(self):
        super()._reset_dynamic_param_metadata()
        for n in range(1, self.num_terms.value + 1):
            self._dynamic_param_metadata[f"a{n}"] = _ParameterInfo(
                NormalizedSurfaceRadialPowerCoeffParameter,
                "TheData.Coeff_P_NthPowerCell",
                n,
                radial_order=n,
            )

    @property
    def norm_radius(self) -> NormalizationRadiusParameter:
        """Normalization radius parameter."""
        return self._norm_radius

    @norm_radius.setter
    def norm_radius(self, value: ConvertableToRealScalarQuantityTy):
        self._norm_radius.value = value

    @property
    def num_terms(self) -> NumPolynomialTermsParameter:
        """Number of polynomial terms parameter."""
        return self._num_terms

    @num_terms.setter
    def num_terms(self, value: int):
        old_value = self.num_terms.value
        self._num_terms.value = value
        if old_value != value:
            # TODO (sjr) This refreshes all parameters, which renders any existing references
            #            invalid. Add argumnent to _init_params to only add new parameters and
            #            delete removed ones, whilst leaving existing ones intact?
            self._init_params()
