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

"""Fresnel surface types and associated logic."""

from dataclasses import dataclass
import math
from typing import Any, cast

import numpy as np

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.asphere_coeff import (
    NormalizationRadiusParameter,
    NormalizedExtendedSurfacePolynomialCoeffParameter,
    NumPolynomialTermsParameter,
    SurfaceRadialPowerCoeffParameter,
)
from ..parameter.base import _ParameterInfo
from ..parameter.radius import ConicParameter, CurvatureParameter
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
from ..utilities.strings import even_power_superscript, power_superscript
from ..utilities.units import dimensionless_quantity, get_lens_units, lens_quantity, to_quantity
from .asphere import _BaseEvenAsphere, _parse_even_asph_coeffs
from .polynomial import (
    _format_ext_poly_coeffs,
    _format_ext_poly_term_header,
    _iter_ext_poly_terms,
    _parse_ext_poly_coeffs,
)
from .surface import Surface, SurfaceData

Ty_AsphereCoeffs = RealArrayTy | RealArrayQuantityTy | dict[int, ConvertableToRealScalarQuantityTy]
Ty_ExtPolyCoeffs = RealArrayTy | RealArrayQuantityTy | dict[tuple[int, int], ConvertableToRealScalarQuantityTy]


@dataclass(init=False, frozen=True)
class FresnelSurfaceData(SurfaceData):
    """Data associated with a Fresnel lens surface."""

    a1: RealQuantityTy = Quantity(0.0, "mm**-1")
    a2: RealQuantityTy = Quantity(0.0, "mm**-3")
    a3: RealQuantityTy = Quantity(0.0, "mm**-5")
    a4: RealQuantityTy = Quantity(0.0, "mm**-7")
    a5: RealQuantityTy = Quantity(0.0, "mm**-9")
    a6: RealQuantityTy = Quantity(0.0, "mm**-11")
    a7: RealQuantityTy = Quantity(0.0, "mm**-13")
    a8: RealQuantityTy = Quantity(0.0, "mm**-15")

    _surf_type = SurfaceType.Fresnel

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

    _exclude_from_auto_str = ("chip_zone", "mech_sdia")

    def __init__(
        self,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        coating: str = "",
        conic: RealValueOrQuantityTy = 0.0,
        material: str = "",
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        a1: ConvertableToRealScalarQuantityTy = 0.0,
        a2: ConvertableToRealScalarQuantityTy = 0.0,
        a3: ConvertableToRealScalarQuantityTy = 0.0,
        a4: ConvertableToRealScalarQuantityTy = 0.0,
        a5: ConvertableToRealScalarQuantityTy = 0.0,
        a6: ConvertableToRealScalarQuantityTy = 0.0,
        a7: ConvertableToRealScalarQuantityTy = 0.0,
        a8: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Construct the even aspheric surface data."""
        super().__init__(
            clear_sdia=clear_sdia,
            coating=coating,
            conic=conic,
            material=material,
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


class FresnelSurface(_BaseEvenAsphere[SurfaceRadialPowerCoeffParameter, FresnelSurfaceData]):
    """A sequential Fresnel surface type."""

    data_class_type = FresnelSurfaceData

    _api_data_name = "ISurfaceFresnel"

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


class _FresnelSubstrateCoeffMixin:
    _a1: SurfaceRadialPowerCoeffParameter
    _a2: SurfaceRadialPowerCoeffParameter
    _a3: SurfaceRadialPowerCoeffParameter
    _a4: SurfaceRadialPowerCoeffParameter
    _a5: SurfaceRadialPowerCoeffParameter
    _a6: SurfaceRadialPowerCoeffParameter
    _a7: SurfaceRadialPowerCoeffParameter
    _a8: SurfaceRadialPowerCoeffParameter

    @property
    def a1(self) -> SurfaceRadialPowerCoeffParameter:
        """First substrate coefficient, for :math:`r^2` term."""
        return self._a1

    @a1.setter
    def a1(self, value: ConvertableToRealScalarQuantityTy):
        self._a1.value = value

    @property
    def a2(self) -> SurfaceRadialPowerCoeffParameter:
        """Second substrate coefficient, for :math:`r^4` term."""
        return self._a2

    @a2.setter
    def a2(self, value: ConvertableToRealScalarQuantityTy):
        self._a2.value = value

    @property
    def a3(self) -> SurfaceRadialPowerCoeffParameter:
        """Third substrate coefficient, for :math:`r^6` term."""
        return self._a3

    @a3.setter
    def a3(self, value: ConvertableToRealScalarQuantityTy):
        self._a3.value = value

    @property
    def a4(self) -> SurfaceRadialPowerCoeffParameter:
        """Fourth substrate coefficient, for :math:`r^8` term."""
        return self._a4

    @a4.setter
    def a4(self, value: ConvertableToRealScalarQuantityTy):
        self._a4.value = value

    @property
    def a5(self) -> SurfaceRadialPowerCoeffParameter:
        """Fifth substrate coefficient, for :math:`r^10` term."""
        return self._a5

    @a5.setter
    def a5(self, value: ConvertableToRealScalarQuantityTy):
        self._a5.value = value

    @property
    def a6(self) -> SurfaceRadialPowerCoeffParameter:
        """Sixth substrate coefficient, for :math:`r^12` term."""
        return self._a6

    @a6.setter
    def a6(self, value: ConvertableToRealScalarQuantityTy):
        self._a6.value = value

    @property
    def a7(self) -> SurfaceRadialPowerCoeffParameter:
        """Seventh substrate coefficient, for :math:`r^14` term."""
        return self._a7

    @a7.setter
    def a7(self, value: ConvertableToRealScalarQuantityTy):
        self._a7.value = value

    @property
    def a8(self) -> SurfaceRadialPowerCoeffParameter:
        """Eighth substrate coefficient, for :math:`r^16` term."""
        return self._a8

    @a8.setter
    def a8(self, value: ConvertableToRealScalarQuantityTy):
        self._a8.value = value


class _FresnelFacetCoeffMixin:
    _num_facet_terms: NumPolynomialTermsParameter
    _facet_curv: CurvatureParameter
    _facet_conic: ConicParameter

    @property
    def num_facet_terms(self) -> NumPolynomialTermsParameter:
        """Number of facet polynomial terms parameter."""
        return self._num_facet_terms

    @num_facet_terms.setter
    def num_facet_terms(self, value: int):
        old_value = self.num_facet_terms.value
        self._num_facet_terms.value = value
        if old_value != value:
            cast(Any, self)._init_params()

    @property
    def facet_curv(self) -> CurvatureParameter:
        """Facet curvature parameter."""
        return self._facet_curv

    @facet_curv.setter
    def facet_curv(self, value: ConvertableToRealScalarQuantityTy):
        self._facet_curv.value = value

    @property
    def facet_conic(self) -> ConicParameter:
        """Facet conic constant parameter."""
        return self._facet_conic

    @facet_conic.setter
    def facet_conic(self, value: RealValueOrQuantityTy):
        self._facet_conic.value = value

    @property
    def facet_coeffs(self) -> AnyArrayTy:
        """A :class:`numpy.ndarray` of references to each facet polynomial coefficient."""
        return np.array([getattr(self, f"_f{n}") for n in range(1, self.num_facet_terms.value + 1)])

    @facet_coeffs.setter
    def facet_coeffs(self, values: Ty_AsphereCoeffs):
        qv = _parse_even_asph_coeffs(
            values,
            max_order=16,
            miss_key_fill_value=math.nan,
            opsys=cast(Any, self).opsys,
        )

        if int(self.num_facet_terms) < qv.m.size:
            self.num_facet_terms = qv.m.size

        for n in range(1, min(self.num_facet_terms.value, qv.m.size) + 1):
            if not math.isnan(qv.m[n - 1]):
                getattr(self, f"_f{n}").value = qv.m[n - 1]

    @property
    def has_nonzero_terms(self) -> np.bool_:
        """Whether any substrate or facet polynomial terms are non-zero."""
        return np.any(cast(Any, self).get_coeff_values() != 0) or np.any(self.get_facet_coeff_values() != 0)

    def facet_alpha(
        self, n: int, value: ConvertableToRealScalarQuantityTy | None = None
    ) -> SurfaceRadialPowerCoeffParameter:
        """Get or set the facet coefficient parameter for the `n`-th term."""
        if n < 1 or n > self.num_facet_terms.value:
            raise ValueError(f"Facet coefficient index must be between 1 and {self.num_facet_terms.value}.")
        coeff_param = getattr(self, f"_f{n}")
        if value is not None:
            coeff_param.value = value
        return coeff_param

    def get_facet_coeff_values(self) -> DoubleArrayTy:
        """Make a :class:`numpy.ndarray` of the current values of each facet polynomial term."""
        return np.array([float(getattr(self, f"_f{n}")) for n in range(1, self.num_facet_terms.value + 1)])

    def zero_facet_coeffs(self):
        """Set all facet polynomial coefficients to zero."""
        for coeff_param in self.facet_coeffs:
            coeff_param.value = 0


@dataclass(init=False, frozen=True)
class ExtendedFresnelSurfaceData(SurfaceData):
    """Data associated with an Extended Fresnel lens surface."""

    a1: RealQuantityTy = Quantity(0.0, "mm**-1")
    a2: RealQuantityTy = Quantity(0.0, "mm**-3")
    a3: RealQuantityTy = Quantity(0.0, "mm**-5")
    a4: RealQuantityTy = Quantity(0.0, "mm**-7")
    a5: RealQuantityTy = Quantity(0.0, "mm**-9")
    a6: RealQuantityTy = Quantity(0.0, "mm**-11")
    a7: RealQuantityTy = Quantity(0.0, "mm**-13")
    a8: RealQuantityTy = Quantity(0.0, "mm**-15")
    num_facet_terms: int = 0
    facet_curv: RealQuantityTy = Quantity(0.0, "1/mm")
    facet_conic: RealQuantityTy = Quantity(0.0)
    facet_coeffs: DoubleArrayQuantityTy = Quantity(np.array([]), "mm")

    _surf_type = SurfaceType.ExtendedFresnel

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
        "num_facet_terms": "Number of Facet Terms",
        "facet_curv": "Facet Curvature",
        "facet_conic": "Facet Conic",
        "facet_coeffs": "Facet Coefficients",
    }

    _value_formatter = {
        **SurfaceData._value_formatter,
        "facet_coeffs": _format_even_asphere_coeffs,
    }

    _split_field_table_columns = {
        **SurfaceData._split_field_table_columns,
        "facet_coeffs": lambda v: tuple((f"f{i + 1}", f"f(p{even_power_superscript(i + 1)})") for i in range(v.m.size)),
    }

    _exclude_from_auto_str = ("chip_zone", "mech_sdia")

    def __init__(
        self,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        coating: str = "",
        conic: RealValueOrQuantityTy = 0.0,
        material: str = "",
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        a1: ConvertableToRealScalarQuantityTy = 0.0,
        a2: ConvertableToRealScalarQuantityTy = 0.0,
        a3: ConvertableToRealScalarQuantityTy = 0.0,
        a4: ConvertableToRealScalarQuantityTy = 0.0,
        a5: ConvertableToRealScalarQuantityTy = 0.0,
        a6: ConvertableToRealScalarQuantityTy = 0.0,
        a7: ConvertableToRealScalarQuantityTy = 0.0,
        a8: ConvertableToRealScalarQuantityTy = 0.0,
        num_facet_terms: int = 0,
        facet_curv: ConvertableToRealScalarQuantityTy = 0.0,
        facet_conic: RealValueOrQuantityTy = 0.0,
        facet_coeffs: Ty_AsphereCoeffs | None = None,
    ):
        """Construct the extended Fresnel surface data."""
        SurfaceData.__init__(
            self,
            clear_sdia=clear_sdia,
            coating=coating,
            conic=conic,
            material=material,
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
        if facet_coeffs is None:
            facet_coeffs = lens_quantity(np.zeros(num_facet_terms))
        parsed_facet_coeffs = _parse_even_asph_coeffs(facet_coeffs, max_order=16, min_terms=num_facet_terms)
        object.__setattr__(self, "num_facet_terms", parsed_facet_coeffs.m.size)
        object.__setattr__(self, "facet_curv", to_quantity(facet_curv, get_lens_units() ** -1))
        object.__setattr__(self, "facet_conic", dimensionless_quantity(facet_conic))
        object.__setattr__(self, "facet_coeffs", parsed_facet_coeffs)


class ExtendedFresnelSurface(_BaseEvenAsphere[SurfaceRadialPowerCoeffParameter, ExtendedFresnelSurfaceData]):
    """A sequential Extended Fresnel surface type."""

    data_class_type = ExtendedFresnelSurfaceData

    _api_data_name = "ISurfaceExtendedFresnel"

    a1 = _FresnelSubstrateCoeffMixin.a1
    a2 = _FresnelSubstrateCoeffMixin.a2
    a3 = _FresnelSubstrateCoeffMixin.a3
    a4 = _FresnelSubstrateCoeffMixin.a4
    a5 = _FresnelSubstrateCoeffMixin.a5
    a6 = _FresnelSubstrateCoeffMixin.a6
    a7 = _FresnelSubstrateCoeffMixin.a7
    a8 = _FresnelSubstrateCoeffMixin.a8

    _param_metadata = {
        **FresnelSurface._param_metadata,
        "num_facet_terms": _ParameterInfo(NumPolynomialTermsParameter, "TheData.NumberOfTermsCell", max_terms=8),
        "facet_curv": _ParameterInfo(CurvatureParameter, "TheData.CurvatureCell"),
        "facet_conic": _ParameterInfo(ConicParameter, "TheData.ConicCell"),
    }

    def _reset_dynamic_param_metadata(self):
        super()._reset_dynamic_param_metadata()
        for n in range(1, self.num_facet_terms.value + 1):
            self._dynamic_param_metadata[f"f{n}"] = _ParameterInfo(
                SurfaceRadialPowerCoeffParameter,
                "TheData.Coeff_R_NthEvenPowerCell",
                2 * n,
                radial_order=2 * n,
            )

    @property
    def num_facet_terms(self) -> NumPolynomialTermsParameter:
        """Number of facet polynomial terms parameter."""
        return self._num_facet_terms

    @num_facet_terms.setter
    def num_facet_terms(self, value: int):
        old_value = self.num_facet_terms.value
        self._num_facet_terms.value = value
        if old_value != value:
            self._init_params()

    @property
    def facet_curv(self) -> CurvatureParameter:
        """Facet curvature parameter."""
        return self._facet_curv

    @facet_curv.setter
    def facet_curv(self, value: ConvertableToRealScalarQuantityTy):
        self._facet_curv.value = value

    @property
    def facet_conic(self) -> ConicParameter:
        """Facet conic constant parameter."""
        return self._facet_conic

    @facet_conic.setter
    def facet_conic(self, value: RealValueOrQuantityTy):
        self._facet_conic.value = value

    @property
    def facet_coeffs(self) -> AnyArrayTy:
        """A :class:`numpy.ndarray` of references to each facet polynomial coefficient."""
        return np.array([getattr(self, f"_f{n}") for n in range(1, self.num_facet_terms.value + 1)])

    @facet_coeffs.setter
    def facet_coeffs(self, values: Ty_AsphereCoeffs):
        qv = _parse_even_asph_coeffs(
            values,
            max_order=16,
            miss_key_fill_value=math.nan,
            opsys=self.opsys,
        )

        if int(self.num_facet_terms) < qv.m.size:
            self.num_facet_terms = qv.m.size

        for n in range(1, min(self.num_facet_terms.value, qv.m.size) + 1):
            if not math.isnan(qv.m[n - 1]):
                getattr(self, f"_f{n}").value = qv.m[n - 1]

    @property
    def has_nonzero_terms(self) -> np.bool_:
        """Whether any substrate or facet polynomial terms are non-zero."""
        return np.any(self.get_coeff_values() != 0) or np.any(self.get_facet_coeff_values() != 0)

    def facet_alpha(
        self, n: int, value: ConvertableToRealScalarQuantityTy | None = None
    ) -> SurfaceRadialPowerCoeffParameter:
        """Get or set the facet coefficient parameter for the `n`-th term."""
        if n < 1 or n > self.num_facet_terms.value:
            raise ValueError(f"Facet coefficient index must be between 1 and {self.num_facet_terms.value}.")
        coeff_param = getattr(self, f"_f{n}")
        if value is not None:
            coeff_param.value = value
        return coeff_param

    def facet_radial_power(
        self, n: int, value: ConvertableToRealScalarQuantityTy | None = None
    ) -> SurfaceRadialPowerCoeffParameter:
        """Get or set the facet coefficient parameter for the :math:`r^n` term."""
        if n % 2 != 0:
            raise ValueError("Radial power must be an even integer for Extended Fresnel facet coefficients.")
        if n < 0:
            raise ValueError("Radial power must be a non-negative integer.")
        return self.facet_alpha(n // 2, value=value)

    def get_facet_coeff_values(self) -> DoubleArrayTy:
        """Make a :class:`numpy.ndarray` of the current values of each facet polynomial term."""
        return np.array([float(getattr(self, f"_f{n}")) for n in range(1, self.num_facet_terms.value + 1)])

    def getdata(self) -> ExtendedFresnelSurfaceData:
        """Get a frozen copy of the data associated with the surface."""
        return ExtendedFresnelSurfaceData(
            clear_sdia=self.clear_sdia.value,
            coating=self.coating.value,
            conic=self.conic.value,
            material=self.material.value,
            radius=self.radius.value,
            tce=self.tce.value,
            thickness=self.thickness.value,
            a1=self.a1.value,
            a2=self.a2.value,
            a3=self.a3.value,
            a4=self.a4.value,
            a5=self.a5.value,
            a6=self.a6.value,
            a7=self.a7.value,
            a8=self.a8.value,
            num_facet_terms=self.num_facet_terms.value,
            facet_curv=self.facet_curv.value,
            facet_conic=self.facet_conic.value,
            facet_coeffs=self.get_facet_coeff_values(),
        )

    def zero_facet_coeffs(self):
        """Set all facet polynomial coefficients to zero."""
        for coeff_param in self.facet_coeffs:
            coeff_param.value = 0


@dataclass(init=False, frozen=True)
class CylinderFresnelSurfaceData(SurfaceData):
    """Data associated with a Cylinder Fresnel lens surface."""

    a1: RealQuantityTy = Quantity(0.0, "mm**-1")
    a2: RealQuantityTy = Quantity(0.0, "mm**-3")
    a3: RealQuantityTy = Quantity(0.0, "mm**-5")
    a4: RealQuantityTy = Quantity(0.0, "mm**-7")
    a5: RealQuantityTy = Quantity(0.0, "mm**-9")
    a6: RealQuantityTy = Quantity(0.0, "mm**-11")
    a7: RealQuantityTy = Quantity(0.0, "mm**-13")
    a8: RealQuantityTy = Quantity(0.0, "mm**-15")
    num_facet_terms: int = 0
    facet_curv: RealQuantityTy = Quantity(0.0, "1/mm")
    facet_conic: RealQuantityTy = Quantity(0.0)
    facet_coeffs: DoubleArrayQuantityTy = Quantity(np.array([]), "mm")

    _surf_type = SurfaceType.CylinderFresnel

    _name_formatter = {
        **SurfaceData._name_formatter,
        "a1": "Alpha 1 (y²)",
        "a2": "Alpha 2 (y⁴)",
        "a3": "Alpha 3 (y⁶)",
        "a4": "Alpha 4 (y⁸)",
        "a5": "Alpha 5 (y¹⁰)",
        "a6": "Alpha 6 (y¹²)",
        "a7": "Alpha 7 (y¹⁴)",
        "a8": "Alpha 8 (y¹⁶)",
        "num_facet_terms": "Number of Facet Terms",
        "facet_curv": "Facet Curvature",
        "facet_conic": "Facet Conic",
        "facet_coeffs": "Facet Coefficients",
    }

    _value_formatter = {
        **SurfaceData._value_formatter,
        "facet_coeffs": _format_even_asphere_coeffs,
    }

    _split_field_table_columns = {
        **SurfaceData._split_field_table_columns,
        "facet_coeffs": lambda v: tuple((f"f{i + 1}", f"f(y{even_power_superscript(i + 1)})") for i in range(v.m.size)),
    }

    _exclude_from_auto_str = ("chip_zone", "mech_sdia")

    def __init__(
        self,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        coating: str = "",
        conic: RealValueOrQuantityTy = 0.0,
        material: str = "",
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        a1: ConvertableToRealScalarQuantityTy = 0.0,
        a2: ConvertableToRealScalarQuantityTy = 0.0,
        a3: ConvertableToRealScalarQuantityTy = 0.0,
        a4: ConvertableToRealScalarQuantityTy = 0.0,
        a5: ConvertableToRealScalarQuantityTy = 0.0,
        a6: ConvertableToRealScalarQuantityTy = 0.0,
        a7: ConvertableToRealScalarQuantityTy = 0.0,
        a8: ConvertableToRealScalarQuantityTy = 0.0,
        num_facet_terms: int = 0,
        facet_curv: ConvertableToRealScalarQuantityTy = 0.0,
        facet_conic: RealValueOrQuantityTy = 0.0,
        facet_coeffs: Ty_AsphereCoeffs | None = None,
    ):
        """Construct the Cylinder Fresnel surface data."""
        SurfaceData.__init__(
            self,
            clear_sdia=clear_sdia,
            coating=coating,
            conic=conic,
            material=material,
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
        if facet_coeffs is None:
            facet_coeffs = lens_quantity(np.zeros(num_facet_terms))
        parsed_facet_coeffs = _parse_even_asph_coeffs(facet_coeffs, max_order=16, min_terms=num_facet_terms)
        object.__setattr__(self, "num_facet_terms", parsed_facet_coeffs.m.size)
        object.__setattr__(self, "facet_curv", to_quantity(facet_curv, get_lens_units() ** -1))
        object.__setattr__(self, "facet_conic", dimensionless_quantity(facet_conic))
        object.__setattr__(self, "facet_coeffs", parsed_facet_coeffs)


class CylinderFresnelSurface(_BaseEvenAsphere[SurfaceRadialPowerCoeffParameter, CylinderFresnelSurfaceData]):
    """A sequential Cylinder Fresnel surface type."""

    data_class_type = CylinderFresnelSurfaceData

    _api_data_name = "ISurfaceCylinderFresnel"

    a1 = _FresnelSubstrateCoeffMixin.a1
    a2 = _FresnelSubstrateCoeffMixin.a2
    a3 = _FresnelSubstrateCoeffMixin.a3
    a4 = _FresnelSubstrateCoeffMixin.a4
    a5 = _FresnelSubstrateCoeffMixin.a5
    a6 = _FresnelSubstrateCoeffMixin.a6
    a7 = _FresnelSubstrateCoeffMixin.a7
    a8 = _FresnelSubstrateCoeffMixin.a8
    num_facet_terms = _FresnelFacetCoeffMixin.num_facet_terms
    facet_curv = _FresnelFacetCoeffMixin.facet_curv
    facet_conic = _FresnelFacetCoeffMixin.facet_conic
    facet_coeffs = _FresnelFacetCoeffMixin.facet_coeffs
    facet_alpha = _FresnelFacetCoeffMixin.facet_alpha
    get_facet_coeff_values = _FresnelFacetCoeffMixin.get_facet_coeff_values
    zero_facet_coeffs = _FresnelFacetCoeffMixin.zero_facet_coeffs

    _param_metadata = {
        **FresnelSurface._param_metadata,
        "num_facet_terms": _ParameterInfo(NumPolynomialTermsParameter, "TheData.NumberOfTermsCell", max_terms=8),
        "facet_curv": _ParameterInfo(CurvatureParameter, "TheData.CurvatureCell"),
        "facet_conic": _ParameterInfo(ConicParameter, "TheData.ConicCell"),
    }

    def _reset_dynamic_param_metadata(self):
        super()._reset_dynamic_param_metadata()
        for n in range(1, self.num_facet_terms.value + 1):
            self._dynamic_param_metadata[f"f{n}"] = _ParameterInfo(
                SurfaceRadialPowerCoeffParameter,
                "TheData.Coeff_Y_NthEvenPowerCell",
                2 * n,
                radial_order=2 * n,
            )

    @property
    def has_nonzero_terms(self) -> np.bool_:
        """Whether any substrate or facet polynomial terms are non-zero."""
        return np.any(self.get_coeff_values() != 0) or np.any(self.get_facet_coeff_values() != 0)

    def facet_radial_power(
        self, n: int, value: ConvertableToRealScalarQuantityTy | None = None
    ) -> SurfaceRadialPowerCoeffParameter:
        """Get or set the facet coefficient parameter for the :math:`y^n` term."""
        if n % 2 != 0:
            raise ValueError("Radial power must be an even integer for Cylinder Fresnel facet coefficients.")
        if n < 0:
            raise ValueError("Radial power must be a non-negative integer.")
        return self.facet_alpha(n // 2, value=value)

    def getdata(self) -> CylinderFresnelSurfaceData:
        """Get a frozen copy of the data associated with the surface."""
        return CylinderFresnelSurfaceData(
            clear_sdia=self.clear_sdia.value,
            coating=self.coating.value,
            conic=self.conic.value,
            material=self.material.value,
            radius=self.radius.value,
            tce=self.tce.value,
            thickness=self.thickness.value,
            a1=self.a1.value,
            a2=self.a2.value,
            a3=self.a3.value,
            a4=self.a4.value,
            a5=self.a5.value,
            a6=self.a6.value,
            a7=self.a7.value,
            a8=self.a8.value,
            num_facet_terms=self.num_facet_terms.value,
            facet_curv=self.facet_curv.value,
            facet_conic=self.facet_conic.value,
            facet_coeffs=self.get_facet_coeff_values(),
        )

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        """Boolean mask indicating valid sag points within the Cylinder Fresnel substrate aperture.

        See :meth:`.Surface.sag_mask` for parameter and return object details.
        """
        return self._std_sag_mask(nx, ny)

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Sag of the Cylinder Fresnel substrate, as measured from the vertex along the local z-axis.

        See :meth:`.Surface.sag` for parameter and return object details.
        """
        opsys = self.opsys
        y = lens_quantity(y, opsys=opsys).m
        radius = float(self.radius)
        curvature = 0.0 if math.isinf(radius) else 1 / radius
        conic = float(self.conic)

        if curvature == 0:
            z = np.zeros_like(y)
        else:
            y2 = y**2
            z = curvature * y2 / (1 + np.sqrt(1 - (1 + conic) * curvature**2 * y2))

        for i, coeff in enumerate(self.get_coeff_values(), start=1):
            if coeff != 0:
                z += coeff * y ** (2 * i)
        return cast(RealQuantityMaybeArrayTy, lens_quantity(z, opsys=opsys))


def _split_generalized_fresnel_coeff_columns(coeffs: DoubleArrayQuantityTy) -> tuple[tuple[str, str], ...]:
    columns: list[tuple[str, str]] = []
    for term_index, order_x, order_y in _iter_ext_poly_terms(coeffs.m.size):
        columns.append((f"p{term_index}", _format_ext_poly_term_header(order_x, order_y)))
    return tuple(columns)


_GENERALIZED_FRESNEL_SUBSTRATE_METADATA = {
    f"a{i}": _ParameterInfo(
        SurfaceRadialPowerCoeffParameter,
        "TheData.NthEvenOrderTermCell",
        2 * i,
        radial_order=2 * i,
    )
    for i in range(1, 9)
}


@dataclass(init=False, frozen=True)
class GeneralizedFresnelSurfaceData(SurfaceData):
    """Data associated with a Generalized Fresnel lens surface."""

    a1: RealQuantityTy = Quantity(0.0, "mm**-1")
    a2: RealQuantityTy = Quantity(0.0, "mm**-3")
    a3: RealQuantityTy = Quantity(0.0, "mm**-5")
    a4: RealQuantityTy = Quantity(0.0, "mm**-7")
    a5: RealQuantityTy = Quantity(0.0, "mm**-9")
    a6: RealQuantityTy = Quantity(0.0, "mm**-11")
    a7: RealQuantityTy = Quantity(0.0, "mm**-13")
    a8: RealQuantityTy = Quantity(0.0, "mm**-15")
    norm_radius: RealQuantityTy = Quantity(100.0, "mm")
    coeffs: DoubleArrayQuantityTy = Quantity(np.array([]), "mm")

    _surf_type = SurfaceType.GeneralizedFresnel

    _name_formatter = {
        **SurfaceData._name_formatter,
        **{f"a{i}": f"Alpha {i} (r{power_superscript(2 * i)})" for i in range(1, 9)},
        "norm_radius": "Normalization Radius",
        "coeffs": "Coefficients",
    }

    _value_formatter = {
        **SurfaceData._value_formatter,
        "coeffs": _format_ext_poly_coeffs,
    }

    _split_field_table_columns = {
        **SurfaceData._split_field_table_columns,
        "coeffs": _split_generalized_fresnel_coeff_columns,
    }

    _exclude_from_auto_str = (
        "chip_zone",
        "mech_sdia",
    )

    def __init__(
        self,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        coating: str = "",
        conic: RealValueOrQuantityTy = 0.0,
        material: str = "",
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        a1: ConvertableToRealScalarQuantityTy = 0.0,
        a2: ConvertableToRealScalarQuantityTy = 0.0,
        a3: ConvertableToRealScalarQuantityTy = 0.0,
        a4: ConvertableToRealScalarQuantityTy = 0.0,
        a5: ConvertableToRealScalarQuantityTy = 0.0,
        a6: ConvertableToRealScalarQuantityTy = 0.0,
        a7: ConvertableToRealScalarQuantityTy = 0.0,
        a8: ConvertableToRealScalarQuantityTy = 0.0,
        norm_radius: ConvertableToRealScalarQuantityTy = 100.0,
        coeffs: Ty_ExtPolyCoeffs | None = None,
    ):
        """Construct the generalized Fresnel surface data."""
        super().__init__(
            clear_sdia=clear_sdia,
            coating=coating,
            conic=conic,
            material=material,
            radius=radius,
            tce=tce,
            thickness=thickness,
        )
        for i, coeff in enumerate((a1, a2, a3, a4, a5, a6, a7, a8), start=1):
            object.__setattr__(self, f"a{i}", to_quantity(coeff, get_lens_units() ** (1 - 2 * i)))
        object.__setattr__(self, "norm_radius", lens_quantity(norm_radius))
        if coeffs is None:
            coeffs = lens_quantity(np.array([]))
        object.__setattr__(self, "coeffs", _parse_ext_poly_coeffs(coeffs))


class GeneralizedFresnelSurface(Surface[GeneralizedFresnelSurfaceData]):
    """A sequential Generalized Fresnel surface type."""

    data_class_type = GeneralizedFresnelSurfaceData

    _api_data_name = "ISurfaceGeneralizedFresnel"

    _param_metadata = {
        **Surface._param_metadata,
        **_GENERALIZED_FRESNEL_SUBSTRATE_METADATA,
        "norm_radius": _ParameterInfo(NormalizationRadiusParameter, "TheData.NormRadiusCell"),
        "num_terms": _ParameterInfo(NumPolynomialTermsParameter, "TheData.NumberOfTermsCell", max_terms=230),
    }

    def _reset_dynamic_param_metadata(self):
        super()._reset_dynamic_param_metadata()
        for term_index, order_x, order_y in _iter_ext_poly_terms(self.num_terms.value):
            self._dynamic_param_metadata[f"p{term_index}"] = _ParameterInfo(
                NormalizedExtendedSurfacePolynomialCoeffParameter,
                f"TheData.X{order_x}Y{order_y}Cell",
                order_x=order_x,
                order_y=order_y,
            )

    @property
    def coeffs(self) -> AnyArrayTy:
        """A :class:`numpy.ndarray` of polynomial coefficients, ordered by increasing polynomial order."""
        return np.array([getattr(self, f"_p{i}") for i in range(1, self.num_terms.value + 1)])

    @coeffs.setter
    def coeffs(self, value: Ty_ExtPolyCoeffs):
        qv = _parse_ext_poly_coeffs(value, miss_key_fill_value=math.nan, opsys=self.opsys)

        if int(self.num_terms) < qv.m.size:
            self.num_terms = qv.m.size

        for i in range(1, min(self.num_terms.value, qv.m.size) + 1):
            if not math.isnan(qv.m[i - 1]):
                getattr(self, f"_p{i}").value = qv.m[i - 1]

    @property
    def has_nonzero_terms(self) -> np.bool_:
        """Whether any substrate or polynomial terms are non-zero."""
        return np.any(self.get_substrate_coeff_values() != 0) or np.any(self.get_coeff_values() != 0)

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
            self._init_params()

    @property
    def max_order(self) -> int:
        """Maximum polynomial order currently supported by the surface."""
        return int(math.ceil(math.sqrt(2 * self.num_terms.value + 1)) - 1)

    @max_order.setter
    def max_order(self, value: int):
        if value < 1:
            raise ValueError("Maximum order must be at least 1.")
        self.num_terms = value * (value + 1) // 2

    @property
    def a1(self) -> SurfaceRadialPowerCoeffParameter:
        """First substrate coefficient, for :math:`r^2` term."""
        return self._a1

    @a1.setter
    def a1(self, value: ConvertableToRealScalarQuantityTy):
        self._a1.value = value

    @property
    def a2(self) -> SurfaceRadialPowerCoeffParameter:
        """Second substrate coefficient, for :math:`r^4` term."""
        return self._a2

    @a2.setter
    def a2(self, value: ConvertableToRealScalarQuantityTy):
        self._a2.value = value

    @property
    def a3(self) -> SurfaceRadialPowerCoeffParameter:
        """Third substrate coefficient, for :math:`r^6` term."""
        return self._a3

    @a3.setter
    def a3(self, value: ConvertableToRealScalarQuantityTy):
        self._a3.value = value

    @property
    def a4(self) -> SurfaceRadialPowerCoeffParameter:
        """Fourth substrate coefficient, for :math:`r^8` term."""
        return self._a4

    @a4.setter
    def a4(self, value: ConvertableToRealScalarQuantityTy):
        self._a4.value = value

    @property
    def a5(self) -> SurfaceRadialPowerCoeffParameter:
        """Fifth substrate coefficient, for :math:`r^10` term."""
        return self._a5

    @a5.setter
    def a5(self, value: ConvertableToRealScalarQuantityTy):
        self._a5.value = value

    @property
    def a6(self) -> SurfaceRadialPowerCoeffParameter:
        """Sixth substrate coefficient, for :math:`r^12` term."""
        return self._a6

    @a6.setter
    def a6(self, value: ConvertableToRealScalarQuantityTy):
        self._a6.value = value

    @property
    def a7(self) -> SurfaceRadialPowerCoeffParameter:
        """Seventh substrate coefficient, for :math:`r^14` term."""
        return self._a7

    @a7.setter
    def a7(self, value: ConvertableToRealScalarQuantityTy):
        self._a7.value = value

    @property
    def a8(self) -> SurfaceRadialPowerCoeffParameter:
        """Eighth substrate coefficient, for :math:`r^16` term."""
        return self._a8

    @a8.setter
    def a8(self, value: ConvertableToRealScalarQuantityTy):
        self._a8.value = value

    def get_substrate_coeff_values(self) -> DoubleArrayTy:
        """Make a :class:`numpy.ndarray` of current substrate coefficient values."""
        return np.array([float(getattr(self, f"_a{i}")) for i in range(1, 9)], dtype=np.float64)

    def get_coeff_values(self) -> DoubleArrayTy:
        """Make a :class:`numpy.ndarray` of current polynomial coefficient values."""
        return np.array([float(getattr(self, f"_p{i}")) for i in range(1, self.num_terms.value + 1)])

    def power(self, nx: int, ny: int) -> NormalizedExtendedSurfacePolynomialCoeffParameter:
        """Get the polynomial coefficient parameter for the specified powers in x and y."""
        if nx < 0 or ny < 0:
            raise ValueError("Powers must be non-negative.")
        power = nx + ny
        if power == 0:
            raise ValueError("At least one of nx or ny must be greater than zero.")
        term_index = power * (power + 1) // 2 + ny
        if term_index > self.num_terms.value:
            raise ValueError(
                f"Requested powers correspond to term index {term_index}, which exceeds "
                f"the number of terms ({self.num_terms.value})."
            )
        return getattr(self, f"_p{term_index}")

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        """Boolean mask indicating valid sag points within the generalized Fresnel substrate aperture.

        See :meth:`.Surface.sag_mask` for parameter and return object details.
        """
        return self._std_sag_mask(nx, ny)

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Sag of the generalized Fresnel substrate, as measured from the vertex along the local z-axis.

        See :meth:`.Surface.sag` for parameter and return object details.
        """
        opsys = self.opsys
        x = lens_quantity(x, opsys=opsys).m
        y = lens_quantity(y, opsys=opsys).m
        r2 = x**2 + y**2

        z = super()._std_sag(x, y).m
        for i, coeff in enumerate(self.get_substrate_coeff_values(), start=1):
            if coeff != 0:
                z += coeff * r2**i
        return cast(RealQuantityMaybeArrayTy, lens_quantity(z, opsys=opsys))
