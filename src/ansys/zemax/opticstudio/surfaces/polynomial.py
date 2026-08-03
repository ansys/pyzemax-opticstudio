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

"""Polynomial surface types and associated logic."""

from dataclasses import dataclass
import math
from typing import cast

import numpy as np

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.asphere_coeff import (
    NormalizationRadiusParameter,
    NormalizedExtendedSurfacePolynomialCoeffParameter,
    NumPolynomialTermsParameter,
    SurfacePolynomialCoeffParameter,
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
from ..utilities.strings import power_superscript
from ..utilities.units import get_lens_units, lens_quantity, to_quantity
from .surface import Surface, SurfaceData


@dataclass(init=False, frozen=True)
class PolynomialSurfaceData(SurfaceData):
    """Data associated with a polynomial surface."""

    cx1: RealQuantityTy = Quantity(0.0, "mm**-1")
    cx2: RealQuantityTy = Quantity(0.0, "mm**-3")
    cx3: RealQuantityTy = Quantity(0.0, "mm**-5")
    cx4: RealQuantityTy = Quantity(0.0, "mm**-7")
    cy1: RealQuantityTy = Quantity(0.0, "mm**-1")
    cy2: RealQuantityTy = Quantity(0.0, "mm**-3")
    cy3: RealQuantityTy = Quantity(0.0, "mm**-5")
    cy4: RealQuantityTy = Quantity(0.0, "mm**-7")

    _surf_type = SurfaceType.Polynomial

    _name_formatter = {
        **SurfaceData._name_formatter,
        "cx1": "Gamma 1 (x²)",
        "cx2": "Gamma 2 (x⁴)",
        "cx3": "Gamma 3 (x⁶)",
        "cx4": "Gamma 4 (x⁸)",
        "cy1": "Gamma 5 (y²)",
        "cy2": "Gamma 6 (y⁴)",
        "cy3": "Gamma 7 (y⁶)",
        "cy4": "Gamma 8 (y⁸)",
    }

    _exclude_from_auto_str = (
        "chip_zone",
        "conic",
        "radius",
        "curv",
        "mech_sdia",
        "tce",
    )

    def __init__(
        self,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        coating: str = "",
        material: str = "",
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        cx1: ConvertableToRealScalarQuantityTy = 0.0,
        cx2: ConvertableToRealScalarQuantityTy = 0.0,
        cx3: ConvertableToRealScalarQuantityTy = 0.0,
        cx4: ConvertableToRealScalarQuantityTy = 0.0,
        cy1: ConvertableToRealScalarQuantityTy = 0.0,
        cy2: ConvertableToRealScalarQuantityTy = 0.0,
        cy3: ConvertableToRealScalarQuantityTy = 0.0,
        cy4: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Construct the polynomial surface data."""
        super().__init__(
            clear_sdia=clear_sdia,
            coating=coating,
            material=material,
            thickness=thickness,
        )
        object.__setattr__(self, "cx1", to_quantity(cx1, get_lens_units() ** -1))
        object.__setattr__(self, "cx2", to_quantity(cx2, get_lens_units() ** -3))
        object.__setattr__(self, "cx3", to_quantity(cx3, get_lens_units() ** -5))
        object.__setattr__(self, "cx4", to_quantity(cx4, get_lens_units() ** -7))
        object.__setattr__(self, "cy1", to_quantity(cy1, get_lens_units() ** -1))
        object.__setattr__(self, "cy2", to_quantity(cy2, get_lens_units() ** -3))
        object.__setattr__(self, "cy3", to_quantity(cy3, get_lens_units() ** -5))
        object.__setattr__(self, "cy4", to_quantity(cy4, get_lens_units() ** -7))


class PolynomialSurface(Surface[PolynomialSurfaceData]):
    """A sequential polynomial surface."""

    data_class_type = PolynomialSurfaceData

    _api_data_name = "ISurfacePolynomial"

    _param_metadata = {
        **Surface._param_metadata,
        "cx1": _ParameterInfo(
            SurfacePolynomialCoeffParameter, "TheData.Coeff_X_NthEvenPowerCell", 2, axis="x", order=2
        ),
        "cx2": _ParameterInfo(
            SurfacePolynomialCoeffParameter, "TheData.Coeff_X_NthEvenPowerCell", 4, axis="x", order=4
        ),
        "cx3": _ParameterInfo(
            SurfacePolynomialCoeffParameter, "TheData.Coeff_X_NthEvenPowerCell", 6, axis="x", order=6
        ),
        "cx4": _ParameterInfo(
            SurfacePolynomialCoeffParameter, "TheData.Coeff_X_NthEvenPowerCell", 8, axis="x", order=8
        ),
        "cy1": _ParameterInfo(
            SurfacePolynomialCoeffParameter, "TheData.Coeff_Y_NthEvenPowerCell", 2, axis="y", order=2
        ),
        "cy2": _ParameterInfo(
            SurfacePolynomialCoeffParameter, "TheData.Coeff_Y_NthEvenPowerCell", 4, axis="y", order=4
        ),
        "cy3": _ParameterInfo(
            SurfacePolynomialCoeffParameter, "TheData.Coeff_Y_NthEvenPowerCell", 6, axis="y", order=6
        ),
        "cy4": _ParameterInfo(
            SurfacePolynomialCoeffParameter, "TheData.Coeff_Y_NthEvenPowerCell", 8, axis="y", order=8
        ),
    }

    @property
    def coeffs(self) -> AnyArrayTy:
        """A :class:`numpy.ndarray` of the polynomial coefficients.

        The first row contains the :math:`x` coefficients, and the second row contains the :math:`y` coefficients. The
        columns are ordered by increasing polynomial order, starting with the :math:`x^2` and :math:`y^2` terms and
        ending with the :math:`x^8` and :math:`y^8` terms.
        """
        return np.array(
            [
                [self.cx1, self.cx2, self.cx3, self.cx4],
                [self.cy1, self.cy2, self.cy3, self.cy4],
            ]
        )

    @coeffs.setter
    def coeffs(self, value: RealArrayTy):
        gammas = np.asarray(value)
        if gammas.shape != (2, 4):
            raise ValueError("Input array must have shape (2, 4).")

        for nx, coeff in enumerate(gammas[0], start=1):
            if not math.isnan(coeff):
                setattr(self, f"cx{nx}", coeff)

        for ny, coeff in enumerate(gammas[1], start=1):
            if not math.isnan(coeff):
                setattr(self, f"cy{ny}", coeff)

    @property
    def coeffs_x(self) -> AnyArrayTy:
        """A :class:`numpy.ndarray` of the :math:`x` polynomial coefficients, ordered by increasing polynomial order."""
        return np.array([self.cx1, self.cx2, self.cx3, self.cx4])

    @coeffs_x.setter
    def coeffs_x(self, value: RealArrayTy):
        coeffs = np.asarray(value)
        if coeffs.shape != (4,):
            raise ValueError("Input array must have shape (4,).")
        for nx, coeff in enumerate(coeffs, start=1):
            if not math.isnan(coeff):
                setattr(self, f"cx{nx}", coeff)

    @property
    def coeffs_y(self) -> AnyArrayTy:
        """A :class:`numpy.ndarray` of the :math:`y` polynomial coefficients, ordered by increasing polynomial order."""
        return np.array([self.cy1, self.cy2, self.cy3, self.cy4])

    @coeffs_y.setter
    def coeffs_y(self, value: RealArrayTy):
        coeffs = np.asarray(value)
        if coeffs.shape != (4,):
            raise ValueError("Input array must have shape (4,).")
        for ny, coeff in enumerate(coeffs, start=1):
            if not math.isnan(coeff):
                setattr(self, f"cy{ny}", coeff)

    @property
    def has_nonzero_terms(self) -> np.bool_:
        """Whether any of the aspheric terms are non-zero."""
        return np.any(self.get_coeff_values() != 0)

    @property
    def cx1(self) -> SurfacePolynomialCoeffParameter:
        """The coefficient for the :math:`x^2` term."""
        return self._cx1

    @cx1.setter
    def cx1(self, value: ConvertableToRealScalarQuantityTy):
        self._cx1.value = value

    @property
    def cx2(self) -> SurfacePolynomialCoeffParameter:
        """The coefficient for the :math:`x^4` term."""
        return self._cx2

    @cx2.setter
    def cx2(self, value: ConvertableToRealScalarQuantityTy):
        self._cx2.value = value

    @property
    def cx3(self) -> SurfacePolynomialCoeffParameter:
        """The coefficient for the :math:`x^6` term."""
        return self._cx3

    @cx3.setter
    def cx3(self, value: ConvertableToRealScalarQuantityTy):
        self._cx3.value = value

    @property
    def cx4(self) -> SurfacePolynomialCoeffParameter:
        """The coefficient for the :math:`x^8` term."""
        return self._cx4

    @cx4.setter
    def cx4(self, value: ConvertableToRealScalarQuantityTy):
        self._cx4.value = value

    @property
    def cy1(self) -> SurfacePolynomialCoeffParameter:
        """The coefficient for the :math:`y^2` term."""
        return self._cy1

    @cy1.setter
    def cy1(self, value: ConvertableToRealScalarQuantityTy):
        self._cy1.value = value

    @property
    def cy2(self) -> SurfacePolynomialCoeffParameter:
        """The coefficient for the :math:`y^4` term."""
        return self._cy2

    @cy2.setter
    def cy2(self, value: ConvertableToRealScalarQuantityTy):
        self._cy2.value = value

    @property
    def cy3(self) -> SurfacePolynomialCoeffParameter:
        """The coefficient for the :math:`y^6` term."""
        return self._cy3

    @cy3.setter
    def cy3(self, value: ConvertableToRealScalarQuantityTy):
        self._cy3.value = value

    @property
    def cy4(self) -> SurfacePolynomialCoeffParameter:
        """The coefficient for the :math:`y^8` term."""
        return self._cy4

    @cy4.setter
    def cy4(self, value: ConvertableToRealScalarQuantityTy):
        self._cy4.value = value

    def get_coeff_values(self) -> DoubleArrayTy:
        """Make a :class:`numpy.ndarray` of the current coefficient values, ordered by increasing polynomial order.

        The first row contains the :math:`x` coefficients, and the second row contains the :math:`y` coefficients. The
        columns are ordered by increasing polynomial order, starting with the :math:`x^2` and :math:`y^2` terms and
        ending with the :math:`x^8` and :math:`y^8` terms.
        """
        return np.array(
            [
                [self.cx1.value.m, self.cx2.value.m, self.cx3.value.m, self.cx4.value.m],
                [self.cy1.value.m, self.cy2.value.m, self.cy3.value.m, self.cy4.value.m],
            ]
        )

    def power(self, nx: int, ny: int) -> SurfacePolynomialCoeffParameter:
        """Get the coefficient parameter for the specified powers in x and y.

        Parameters
        ----------
        nx : int
            The power of x (must be 2, 4, 6, or 8).
        ny : int
            The power of y (must be 2, 4, 6, or 8).

        Returns
        -------
        param : :class:`.SurfacePolynomialCoeffParameter`
            The coefficient parameter corresponding to the specified powers of x and y.
        """
        if (nx, ny) == (2, 0):
            return self.cx1
        elif (nx, ny) == (4, 0):
            return self.cx2
        elif (nx, ny) == (6, 0):
            return self.cx3
        elif (nx, ny) == (8, 0):
            return self.cx4
        elif (nx, ny) == (0, 2):
            return self.cy1
        elif (nx, ny) == (0, 4):
            return self.cy2
        elif (nx, ny) == (0, 6):
            return self.cy3
        elif (nx, ny) == (0, 8):
            return self.cy4
        else:
            raise ValueError(
                "Invalid powers. Valid combinations are: (2,0), (4,0), (6,0), (8,0), " "(0,2), (0,4), (0,6), and (0,8)."
            )

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        """Boolean mask indicating valid sag points within the polynomial surface aperture.

        See :meth:`.Surface.sag_mask` for parameter and return object details.
        """
        return self._std_sag_mask(nx, ny)

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Sag of the polynomial surface, as measured from the vertex along the local z-axis.

        See :meth:`.Surface.sag` for parameter and return object details.
        """
        opsys = self.opsys
        x = lens_quantity(x, opsys=opsys).m
        y = lens_quantity(y, opsys=opsys).m

        z = (
            self.cx1.value.m * x**2
            + self.cx2.value.m * x**4
            + self.cx3.value.m * x**6
            + self.cx4.value.m * x**8
            + self.cy1.value.m * y**2
            + self.cy2.value.m * y**4
            + self.cy3.value.m * y**6
            + self.cy4.value.m * y**8
        )
        return cast(RealQuantityMaybeArrayTy, lens_quantity(z, opsys=opsys))

    def zero_coeffs(self):
        """Set all polynomial coefficients to zero."""
        for coeff_param in self.coeffs.flatten():
            coeff_param.value = 0.0


def _iter_ext_poly_terms(num_terms: int):
    term_index = 1
    for power in range(1, int(math.ceil(math.sqrt(2 * num_terms + 1))) + 1):
        for order_x in range(power, -1, -1):
            order_y = power - order_x
            if term_index > num_terms:
                return

            yield term_index, order_x, order_y
            term_index += 1


def _format_ext_poly_term_header(order_x: int, order_y: int) -> str:
    if order_y == 0:
        if order_x == 1:
            return "A(x)"
        return f"A(x{power_superscript(order_x)})"
    elif order_x == 0:
        if order_y == 1:
            return "A(y)"
        return f"A(y{power_superscript(order_y)})"
    else:
        x_part = "x" if order_x == 1 else f"x{power_superscript(order_x)}"
        y_part = "y" if order_y == 1 else f"y{power_superscript(order_y)}"
        return f"A({x_part}{y_part})"


def _format_ext_poly_coeffs(coeffs: DoubleArrayQuantityTy) -> str:
    s = ""
    for term_index, order_x, order_y in _iter_ext_poly_terms(coeffs.m.size):
        coeff = coeffs[term_index - 1]  # pyright: ignore[reportIndexIssue]
        if coeff.m != 0:
            s += f"{_format_ext_poly_term_header(order_x, order_y)} = {coeff:~P}, "
    return s.strip(", ") if s else "All coefficients are zero."


def _split_ext_poly_coeff_columns(coeffs: DoubleArrayQuantityTy) -> tuple[tuple[str, str], ...]:
    columns: list[tuple[str, str]] = []
    for term_index, order_x, order_y in _iter_ext_poly_terms(coeffs.m.size):
        columns.append((f"a{term_index}", _format_ext_poly_term_header(order_x, order_y)))
    return tuple(columns)


def _split_generalized_fresnel_coeff_columns(coeffs: DoubleArrayQuantityTy) -> tuple[tuple[str, str], ...]:
    columns: list[tuple[str, str]] = []
    for term_index, order_x, order_y in _iter_ext_poly_terms(coeffs.m.size):
        columns.append((f"p{term_index}", _format_ext_poly_term_header(order_x, order_y)))
    return tuple(columns)


Ty_Coeffs = RealArrayTy | RealArrayQuantityTy | dict[tuple[int, int], ConvertableToRealScalarQuantityTy]


def _parse_ext_poly_coeffs(coeffs: Ty_Coeffs, miss_key_fill_value: float = 0.0, opsys=None) -> RealArrayQuantityTy:
    if isinstance(coeffs, dict):
        if not coeffs:
            return lens_quantity(np.array([]), opsys=opsys)

        max_power = max(sum(key) for key in coeffs.keys())
        num_terms = max_power * (max_power + 1) // 2
        coeff_array = np.zeros(num_terms, dtype=float)
        coeff_array.fill(miss_key_fill_value)
        for (order_x, order_y), coeff_value in coeffs.items():
            term_index = order_x + order_y * (order_y + 1) // 2
            if term_index < 1 or term_index > num_terms:
                raise ValueError("Invalid term index.")
            coeff_array[term_index - 1] = float(lens_quantity(coeff_value, opsys=opsys).m)
        return lens_quantity(coeff_array, opsys=opsys)
    return lens_quantity(coeffs, opsys=opsys)


@dataclass(init=False, frozen=True)
class ExtendedPolynomialSurfaceData(SurfaceData):
    """Data associated with an Extended Polynomial lens surface."""

    norm_radius: RealQuantityTy = Quantity(100.0, "mm")
    coeffs: DoubleArrayQuantityTy = Quantity(np.array([]), "mm")

    _surf_type = SurfaceType.ExtendedPolynomial

    _name_formatter = {
        **SurfaceData._name_formatter,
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
        chip_zone: ConvertableToRealScalarQuantityTy = 0.0,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        coating: str = "",
        conic: RealValueOrQuantityTy = 0.0,
        material: str = "",
        mech_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        norm_radius: ConvertableToRealScalarQuantityTy = 100.0,
        coeffs: Ty_Coeffs | None = None,
    ):
        """Construct the extended even aspheric surface data."""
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
        object.__setattr__(self, "coeffs", _parse_ext_poly_coeffs(coeffs))


class ExtendedPolynomialSurface(Surface[ExtendedPolynomialSurfaceData]):
    """A sequential extended polynomial surface."""

    data_class_type = ExtendedPolynomialSurfaceData

    _api_data_name = "ISurfaceExtendedPolynomial"

    _param_metadata = {
        **Surface._param_metadata,
        "norm_radius": _ParameterInfo(NormalizationRadiusParameter, "TheData.NormRadiusCell"),
        "num_terms": _ParameterInfo(NumPolynomialTermsParameter, "TheData.NumberOfTermsCell", max_terms=230),
    }

    def _reset_dynamic_param_metadata(self):
        super()._reset_dynamic_param_metadata()
        for term_index, order_x, order_y in _iter_ext_poly_terms(self.num_terms.value):
            self._dynamic_param_metadata[f"a{term_index}"] = _ParameterInfo(
                NormalizedExtendedSurfacePolynomialCoeffParameter,
                f"TheData.X{order_x}Y{order_y}Cell",
                order_x=order_x,
                order_y=order_y,
            )

    @property
    def coeffs(self) -> AnyArrayTy:
        """A :class:`numpy.ndarray` of the polynomial coefficients, ordered by increasing polynomial order.

        The elements are ordered first by increasing :math:`x` order and then by increasing :math:`y` order, starting
        with the :math:`x^1` and :math:`y^0` terms and ending with the term of order specified by the
        :attr:`num_terms` parameter.
        """
        return np.array([getattr(self, f"_a{i}") for i in range(1, self.num_terms.value + 1)])

    @coeffs.setter
    def coeffs(self, value: Ty_Coeffs):
        qv = _parse_ext_poly_coeffs(value, miss_key_fill_value=math.nan, opsys=self.opsys)

        if int(self.num_terms) < qv.m.size:
            self.num_terms = qv.m.size

        for i in range(1, self.num_terms.value + 1):
            if not math.isnan(qv.m[i - 1]):
                getattr(self, f"_a{i}").value = qv.m[i - 1]

    @property
    def has_nonzero_terms(self) -> np.bool_:
        """Whether any of the aspheric terms are non-zero."""
        return np.any(self.get_coeff_values() != 0)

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

    @property
    def max_order(self) -> int:
        """Maximum polynomial order currently supported by the surface."""
        return int(math.ceil(math.sqrt(2 * self.num_terms.value + 1)) - 1)

    @max_order.setter
    def max_order(self, value: int):
        if value < 1:
            raise ValueError("Maximum order must be at least 1.")
        self.num_terms = value * (value + 1) // 2

    def get_coeff_values(self) -> DoubleArrayTy:
        """Make a :class:`numpy.ndarray` of the current coefficient values, ordered by increasing polynomial order.

        The elements are ordered first by increasing :math:`x` order and then by increasing :math:`y` order, starting
        with the :math:`x^1` and :math:`y^0` terms and ending with the term of order specified by the
        :attr:`num_terms` parameter.
        """
        return np.array([float(getattr(self, f"_a{i}")) for i in range(1, self.num_terms.value + 1)])

    def power(self, nx: int, ny: int) -> NormalizedExtendedSurfacePolynomialCoeffParameter:
        """Get the coefficient parameter for the specified powers in x and y.

        Parameters
        ----------
        nx : int
            The power of x.
        ny : int
            The power of y.

        Returns
        -------
        param : :class:`.NormalizedExtendedSurfacePolynomialCoeffParameter`
            The coefficient parameter corresponding to the specified powers of x and y.
        """
        if nx < 0 or ny < 0:
            raise ValueError("Powers must be non-negative.")
        power = nx + ny
        if power == 0:
            raise ValueError("At least one of nx or ny must be greater than zero.")
        term_index = power * (power + 1) // 2 + ny  # Derived from triangular number formula
        if term_index > self.num_terms.value:
            raise ValueError(
                f"Requested powers correspond to term index {term_index}, which exceeds "
                f"the number of terms ({self.num_terms.value})."
            )
        return getattr(self, f"_a{term_index}")

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        """Boolean mask indicating valid sag points within the extended polynomial surface aperture.

        See :meth:`.Surface.sag_mask` for parameter and return object details.
        """
        return self._std_sag_mask(nx, ny)

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Sag of the extended polynomial surface, as measured from the vertex along the local z-axis.

        See :meth:`.Surface.sag` for parameter and return object details.
        """
        opsys = self.opsys
        x = lens_quantity(x, opsys=opsys).m
        y = lens_quantity(y, opsys=opsys).m

        z = super()._std_sag(x, y).m
        for term_index, order_x, order_y in _iter_ext_poly_terms(self.num_terms.value):
            coeff = getattr(self, f"_a{term_index}").value.m
            z += coeff * x**order_x * y**order_y

        return cast(RealQuantityMaybeArrayTy, lens_quantity(z, opsys=opsys))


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
        "coeffs": _split_ext_poly_coeff_columns,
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
        coeffs: Ty_Coeffs | None = None,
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
    def coeffs(self, value: Ty_Coeffs):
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
