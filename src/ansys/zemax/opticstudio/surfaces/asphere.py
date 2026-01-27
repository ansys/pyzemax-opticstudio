"""Aspheric surface types and associated logic."""

from dataclasses import dataclass
import math
from typing import ClassVar, Literal

import numpy as np

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.asphere_coeff import (
    NormalizationRadiusParameter,
    NormalizedSurfacePolynomialCoeffParameter,
    NumPolynomialTermsParameter,
    SurfacePolynomialCoeffParameter,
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


class _BaseAsphere(Surface[T_SurfData]):
    """Base class for aspheric surfaces."""

    _static_num_terms: ClassVar[int] = 8
    _start_index: ClassVar[int] = 1

    @property
    def coeffs(self) -> AnyArrayTy:
        """A :class:`numpy.ndarray` of references to each aspheric term."""
        start = self._start_index
        num_terms = int(getattr(self, "num_terms", self._static_num_terms))
        return np.array([getattr(self, f"_a{n}") for n in range(start, num_terms + start)])

    @property
    def has_nonzero_terms(self) -> np.bool_:
        """Whether any of the aspheric terms are non-zero."""
        return np.any(self.get_coeff_values() != 0)

    def get_coeff_values(self) -> DoubleArrayTy:
        """Make a :class:`numpy.ndarray` of the current values of each aspheric term."""
        start = self._start_index
        num_terms = int(getattr(self, "num_terms", self._static_num_terms))
        return np.array([float(getattr(self, f"_a{n}")) for n in range(start, num_terms + start)], dtype=np.float64)

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        """Boolean mask indicating valid sag points within the even asphere aperture.

        See :meth:`.Surface.sag_mask` for parameter and return object details.
        """
        return self._std_sag_mask(nx, ny)


class _BaseEvenAsphere(_BaseAsphere[T_SurfData]):
    """Base class for even aspheric surfaces."""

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


class _BaseOddAsphere(_BaseAsphere[T_SurfData]):
    """Base class for odd aspheric surfaces."""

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
    a2: RealQuantityTy = Quantity(0.0, "mm**-3")
    a3: RealQuantityTy = Quantity(0.0, "mm**-5")
    a4: RealQuantityTy = Quantity(0.0, "mm**-7")
    a5: RealQuantityTy = Quantity(0.0, "mm**-9")
    a6: RealQuantityTy = Quantity(0.0, "mm**-11")
    a7: RealQuantityTy = Quantity(0.0, "mm**-13")
    a8: RealQuantityTy = Quantity(0.0, "mm**-15")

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
        chip_zone: ConvertableToRealScalarQuantityTy = 0.0,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        coating: str = "",
        conic: RealValueOrQuantityTy = 0.0,
        material: str = "",
        mech_sdia: ConvertableToRealScalarQuantityTy = 0.0,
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


class EvenAsphere(_BaseEvenAsphere[EvenAsphereData]):
    """A sequential even aspheric surface type."""

    data_class_type = EvenAsphereData

    _api_data_name = "ISurfaceEvenAspheric"

    _param_metadata = {
        **Surface._param_metadata,
        "a1": _ParameterInfo(SurfacePolynomialCoeffParameter, "TheData.NthEvenOrderTermCell", 2, radial_order=2),
        "a2": _ParameterInfo(SurfacePolynomialCoeffParameter, "TheData.NthEvenOrderTermCell", 4, radial_order=4),
        "a3": _ParameterInfo(SurfacePolynomialCoeffParameter, "TheData.NthEvenOrderTermCell", 6, radial_order=6),
        "a4": _ParameterInfo(SurfacePolynomialCoeffParameter, "TheData.NthEvenOrderTermCell", 8, radial_order=8),
        "a5": _ParameterInfo(SurfacePolynomialCoeffParameter, "TheData.NthEvenOrderTermCell", 10, radial_order=10),
        "a6": _ParameterInfo(SurfacePolynomialCoeffParameter, "TheData.NthEvenOrderTermCell", 12, radial_order=12),
        "a7": _ParameterInfo(SurfacePolynomialCoeffParameter, "TheData.NthEvenOrderTermCell", 14, radial_order=14),
        "a8": _ParameterInfo(SurfacePolynomialCoeffParameter, "TheData.NthEvenOrderTermCell", 16, radial_order=16),
    }

    @property
    def a1(self) -> SurfacePolynomialCoeffParameter:
        """First aspheric coefficient, for :math:`r^2` term."""
        return self._a1

    @a1.setter
    def a1(self, value: ConvertableToRealScalarQuantityTy):
        self._a1.value = value

    @property
    def a2(self) -> SurfacePolynomialCoeffParameter:
        """Second aspheric coefficient, for :math:`r^4` term."""
        return self._a2

    @a2.setter
    def a2(self, value: ConvertableToRealScalarQuantityTy):
        self._a2.value = value

    @property
    def a3(self) -> SurfacePolynomialCoeffParameter:
        """Third aspheric coefficient, for :math:`r^6` term."""
        return self._a3

    @a3.setter
    def a3(self, value: ConvertableToRealScalarQuantityTy):
        self._a3.value = value

    @property
    def a4(self) -> SurfacePolynomialCoeffParameter:
        """Fourth aspheric coefficient, for :math:`r^8` term."""
        return self._a4

    @a4.setter
    def a4(self, value: ConvertableToRealScalarQuantityTy):
        self._a4.value = value

    @property
    def a5(self) -> SurfacePolynomialCoeffParameter:
        """Fifth aspheric coefficient, for :math:`r^10` term."""
        return self._a5

    @a5.setter
    def a5(self, value: ConvertableToRealScalarQuantityTy):
        self._a5.value = value

    @property
    def a6(self) -> SurfacePolynomialCoeffParameter:
        """Sixth aspheric coefficient, for :math:`r^12` term."""
        return self._a6

    @a6.setter
    def a6(self, value: ConvertableToRealScalarQuantityTy):
        self._a6.value = value

    @property
    def a7(self) -> SurfacePolynomialCoeffParameter:
        """Seventh aspheric coefficient, for :math:`r^14` term."""
        return self._a7

    @a7.setter
    def a7(self, value: ConvertableToRealScalarQuantityTy):
        self._a7.value = value

    @property
    def a8(self) -> SurfacePolynomialCoeffParameter:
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


Ty_ExtAsphCoeffs = RealArrayTy | RealArrayQuantityTy | dict[int, ConvertableToRealScalarQuantityTy]


def _parse_ext_even_asph_coeffs(
    coeffs: Ty_ExtAsphCoeffs, max_order: int, min_terms: int = 0, opsys=None
) -> RealArrayQuantityTy:
    if isinstance(coeffs, dict):
        if not coeffs:
            return lens_quantity(np.zeros(min_terms), opsys=opsys)

        max_radial_order = max(max(coeffs.keys()), min_terms * 2)
        if max_radial_order > max_order:
            raise ValueError(f"Maximum radial order for coefficients is {max_order}.")
        if any(order % 2 != 0 for order in coeffs.keys()):
            raise ValueError("All radial orders must be even integers.")

        arr = np.zeros(max_radial_order // 2, dtype=np.float64)
        for order, value in coeffs.items():
            index = order // 2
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


@dataclass(init=False, frozen=True)
class ExtendedEvenAsphereData(SurfaceData):
    """Data associated with an Extended Even Aspheric lens surface."""

    norm_radius: RealQuantityTy = Quantity(100.0, "mm")
    coeffs: DoubleArrayQuantityTy = Quantity(np.array([]), "mm")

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
        coeffs: Ty_ExtAsphCoeffs | None = None,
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
        object.__setattr__(self, "coeffs", _parse_ext_even_asph_coeffs(coeffs, max_order=240))


class ExtendedEvenAsphere(_BaseEvenAsphere[ExtendedEvenAsphereData]):
    """A sequential extended even aspheric surface type."""

    data_class_type = ExtendedEvenAsphereData

    _api_data_name = "ISurfaceExtendedAsphere"

    _param_metadata = {
        **Surface._param_metadata,
        "norm_radius": _ParameterInfo(NormalizationRadiusParameter, "TheData.NormRadiusCell"),
        "num_terms": _ParameterInfo(NumPolynomialTermsParameter, "TheData.NumberOfTermsCell", max_terms=240),
    }

    def _reset_dynamic_param_metadata(self):
        super()._reset_dynamic_param_metadata()
        for n in range(1, self.num_terms.value + 1):
            self._dynamic_param_metadata[f"a{n}"] = _ParameterInfo(
                NormalizedSurfacePolynomialCoeffParameter,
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

    @property
    def coeffs(self):
        """A :class:`numpy.ndarray` of references to each aspheric term."""
        return super().coeffs

    @coeffs.setter
    def coeffs(self, values: Ty_ExtAsphCoeffs):
        qv = _parse_ext_even_asph_coeffs(values, max_order=240, opsys=self.opsys)
        self.num_terms = qv.m.size
        for n in range(1, self.num_terms.value + 1):
            getattr(self, f"_a{n}").value = qv.m[n - 1]

    def get_alpha(self, n: int) -> NormalizedSurfacePolynomialCoeffParameter:
        """Get the aspheric coefficient parameter for the :math:`r^{2n}` term.

        Parameters
        ----------
        n : int
            The coefficient index, corresponding to the :math:`r^{2n}` term.

        Returns
        -------
        coeff_param : :class:`.NormalizedSurfacePolynomialCoeffParameter`
            The aspheric coefficient parameter for the specified term.
        """
        if n < 1 or n > self.num_terms.value:
            raise ValueError(f"Coefficient index must be between 1 and {self.num_terms.value}.")
        return getattr(self, f"_a{n}")

    def get_radial_order(self, n: int) -> NormalizedSurfacePolynomialCoeffParameter:
        """Get the aspheric coefficient parameter for the :math:`r^{n}` term.

        Parameters
        ----------
        n : int
            The radial order, which must be an even integer.

        Returns
        -------
        coeff_param : :class:`.NormalizedSurfacePolynomialCoeffParameter`
            The aspheric coefficient parameter for the specified term.
        """
        if n % 2 != 0 or n < 2:
            raise ValueError("Radial order must be an even integer greater than or equal to 2.")
        if n // 2 > self.num_terms.value:
            raise ValueError(f"Radial order {n} exceeds the highest power term: {2 * self.num_terms.value}.")
        return getattr(self, f"_a{n // 2}")


@dataclass(init=False, frozen=True)
class QTypeAsphereData(SurfaceData):
    """Data associated with a Q-Type Aspheric lens surface."""

    qtype: Literal["Qbfs", "Qcon"] = "Qbfs"
    norm_radius: RealQuantityTy = Quantity(1.0, "mm")
    coeffs: DoubleArrayQuantityTy = Quantity(np.array([]), "mm")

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
        chip_zone: ConvertableToRealScalarQuantityTy = 0.0,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        coating: str = "",
        conic: RealValueOrQuantityTy = 0.0,
        material: str = "",
        mech_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        qtype: Literal["Qbfs", "Qcon", 0, 1] = "Qbfs",
        norm_radius: ConvertableToRealScalarQuantityTy = 1.0,
        coeffs: Ty_ExtAsphCoeffs | None = None,
    ):
        """Construct the Q-Type aspheric surface data."""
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
        object.__setattr__(self, "coeffs", _parse_ext_even_asph_coeffs(coeffs, max_order=100, min_terms=2))


class QTypeAsphere(_BaseAsphere[QTypeAsphereData]):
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

    def _reset_dynamic_param_metadata(self):
        super()._reset_dynamic_param_metadata()
        for n in range(self.num_terms.value):
            self._dynamic_param_metadata[f"a{n}"] = _ParameterInfo(
                NormalizedSurfacePolynomialCoeffParameter,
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

    @property
    def coeffs(self):
        """A :class:`numpy.ndarray` of references to each aspheric term."""
        return super().coeffs

    @coeffs.setter
    def coeffs(self, values: Ty_ExtAsphCoeffs):
        qv = _parse_ext_even_asph_coeffs(values, max_order=100, min_terms=2, opsys=self.opsys)
        self.num_terms = qv.m.size
        for n in range(self.num_terms.value):
            getattr(self, f"_a{n}").value = qv.m[n]

    def get_alpha(self, n: int) -> NormalizedSurfacePolynomialCoeffParameter:
        """Get the aspheric coefficient parameter for the :math:`r^{2n}` term.

        Parameters
        ----------
        n : int
            The coefficient index, corresponding to the :math:`r^{2n}` term.

        Returns
        -------
        coeff_param : :class:`.NormalizedSurfacePolynomialCoeffParameter`
            The aspheric coefficient parameter for the specified term.
        """
        if n < 0 or n > self.num_terms.value:
            raise ValueError(f"Coefficient index must be between 0 and {self.num_terms.value}.")
        return getattr(self, f"_a{n}")

    def get_radial_order(self, n: int) -> NormalizedSurfacePolynomialCoeffParameter:
        """Get the aspheric coefficient parameter for the :math:`r^{n}` term.

        Parameters
        ----------
        n : int
            The radial order, which must be an even integer.

        Returns
        -------
        coeff_param : :class:`.NormalizedSurfacePolynomialCoeffParameter`
            The aspheric coefficient parameter for the specified term.
        """
        if n % 2 != 0 or n < 0:
            raise ValueError("Radial order must be an even integer greater than or equal to 0.")
        if n // 2 > self.num_terms.value:
            raise ValueError(f"Radial order {n} exceeds the highest power term: {2 * self.num_terms.value}.")
        return getattr(self, f"_a{n // 2}")


@dataclass(init=False, frozen=True)
class OddAsphereData(SurfaceData):
    """Data associated with an Odd Aspheric lens surface."""

    a1: RealQuantityTy = Quantity(0.0)
    a2: RealQuantityTy = Quantity(0.0, "mm**-1")
    a3: RealQuantityTy = Quantity(0.0, "mm**-2")
    a4: RealQuantityTy = Quantity(0.0, "mm**-3")
    a5: RealQuantityTy = Quantity(0.0, "mm**-4")
    a6: RealQuantityTy = Quantity(0.0, "mm**-5")
    a7: RealQuantityTy = Quantity(0.0, "mm**-6")
    a8: RealQuantityTy = Quantity(0.0, "mm**-7")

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
        chip_zone: ConvertableToRealScalarQuantityTy = 0.0,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        coating: str = "",
        conic: RealValueOrQuantityTy = 0.0,
        material: str = "",
        mech_sdia: ConvertableToRealScalarQuantityTy = 0.0,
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
        """Construct the odd aspheric surface data."""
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


class OddAsphere(_BaseOddAsphere[OddAsphereData]):
    """A sequential odd aspheric surface type."""

    data_class_type = OddAsphereData

    _api_data_name = "ISurfaceOddAsphere"

    _param_metadata = {
        **Surface._param_metadata,
        "a1": _ParameterInfo(SurfacePolynomialCoeffParameter, "TheData.NthOrderTermCell", 1, radial_order=1),
        "a2": _ParameterInfo(SurfacePolynomialCoeffParameter, "TheData.NthOrderTermCell", 2, radial_order=2),
        "a3": _ParameterInfo(SurfacePolynomialCoeffParameter, "TheData.NthOrderTermCell", 3, radial_order=3),
        "a4": _ParameterInfo(SurfacePolynomialCoeffParameter, "TheData.NthOrderTermCell", 4, radial_order=4),
        "a5": _ParameterInfo(SurfacePolynomialCoeffParameter, "TheData.NthOrderTermCell", 5, radial_order=5),
        "a6": _ParameterInfo(SurfacePolynomialCoeffParameter, "TheData.NthOrderTermCell", 6, radial_order=6),
        "a7": _ParameterInfo(SurfacePolynomialCoeffParameter, "TheData.NthOrderTermCell", 7, radial_order=7),
        "a8": _ParameterInfo(SurfacePolynomialCoeffParameter, "TheData.NthOrderTermCell", 8, radial_order=8),
    }

    @property
    def a1(self) -> SurfacePolynomialCoeffParameter:
        """First aspheric coefficient, for :math:`r^1` term."""
        return self._a1

    @a1.setter
    def a1(self, value: ConvertableToRealScalarQuantityTy):
        self._a1.value = value

    @property
    def a2(self) -> SurfacePolynomialCoeffParameter:
        """Second aspheric coefficient, for :math:`r^2` term."""
        return self._a2

    @a2.setter
    def a2(self, value: ConvertableToRealScalarQuantityTy):
        self._a2.value = value

    @property
    def a3(self) -> SurfacePolynomialCoeffParameter:
        """Third aspheric coefficient, for :math:`r^3` term."""
        return self._a3

    @a3.setter
    def a3(self, value: ConvertableToRealScalarQuantityTy):
        self._a3.value = value

    @property
    def a4(self) -> SurfacePolynomialCoeffParameter:
        """Fourth aspheric coefficient, for :math:`r^4` term."""
        return self._a4

    @a4.setter
    def a4(self, value: ConvertableToRealScalarQuantityTy):
        self._a4.value = value

    @property
    def a5(self) -> SurfacePolynomialCoeffParameter:
        """Fifth aspheric coefficient, for :math:`r^5` term."""
        return self._a5

    @a5.setter
    def a5(self, value: ConvertableToRealScalarQuantityTy):
        self._a5.value = value

    @property
    def a6(self) -> SurfacePolynomialCoeffParameter:
        """Sixth aspheric coefficient, for :math:`r^6` term."""
        return self._a6

    @a6.setter
    def a6(self, value: ConvertableToRealScalarQuantityTy):
        self._a6.value = value

    @property
    def a7(self) -> SurfacePolynomialCoeffParameter:
        """Seventh aspheric coefficient, for :math:`r^7` term."""
        return self._a7

    @a7.setter
    def a7(self, value: ConvertableToRealScalarQuantityTy):
        self._a7.value = value

    @property
    def a8(self) -> SurfacePolynomialCoeffParameter:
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


def _parse_ext_odd_asph_coeffs(coeffs: Ty_ExtAsphCoeffs, opsys=None) -> RealArrayQuantityTy:
    if isinstance(coeffs, dict):
        if not coeffs:
            return lens_quantity(np.array([]), opsys=opsys)

        max_radial_order = max(coeffs.keys())
        if max_radial_order > 240:
            raise ValueError("Maximum radial order for extended odd asphere coefficients is 240.")

        arr = np.zeros(max_radial_order, dtype=np.float64)
        for order, value in coeffs.items():
            arr[order - 1] = float(lens_quantity(value, opsys=opsys).m)
        return lens_quantity(arr, opsys=opsys)
    else:
        qv = lens_quantity(coeffs, opsys=opsys)
        return qv


@dataclass(init=False, frozen=True)
class ExtendedOddAsphereData(SurfaceData):
    """Data associated with an Extended Odd Aspheric lens surface."""

    norm_radius: RealQuantityTy = Quantity(100.0, "mm")
    coeffs: DoubleArrayQuantityTy = Quantity(np.array([]), "mm")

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
        coeffs: Ty_ExtAsphCoeffs | None = None,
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
        object.__setattr__(self, "coeffs", _parse_ext_odd_asph_coeffs(coeffs))


class ExtendedOddAsphere(_BaseOddAsphere[ExtendedOddAsphereData]):
    """A sequential extended odd aspheric surface type."""

    data_class_type = ExtendedOddAsphereData

    _api_data_name = "ISurfaceExtendedOddAsphere"

    _param_metadata = {
        **Surface._param_metadata,
        "norm_radius": _ParameterInfo(NormalizationRadiusParameter, "TheData.NormRadiusCell"),
        "num_terms": _ParameterInfo(NumPolynomialTermsParameter, "TheData.NumberOfTermsCell", max_terms=240),
    }

    def _reset_dynamic_param_metadata(self):
        super()._reset_dynamic_param_metadata()
        for n in range(1, self.num_terms.value + 1):
            self._dynamic_param_metadata[f"a{n}"] = _ParameterInfo(
                NormalizedSurfacePolynomialCoeffParameter,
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

    @property
    def coeffs(self):
        """A :class:`numpy.ndarray` of references to each aspheric term."""
        return super().coeffs

    @coeffs.setter
    def coeffs(self, values: Ty_ExtAsphCoeffs):
        qv = _parse_ext_odd_asph_coeffs(values, opsys=self.opsys)
        self.num_terms = qv.m.size
        for n in range(1, self.num_terms.value + 1):
            getattr(self, f"_a{n}").value = qv.m[n - 1]

    def get_alpha(self, n: int) -> NormalizedSurfacePolynomialCoeffParameter:
        """Get the aspheric coefficient parameter for the :math:`r^{n}` term.

        Parameters
        ----------
        n : int
            The coefficient index, corresponding to the :math:`r^{n}` term.

        Returns
        -------
        coeff_param : :class:`.NormalizedSurfacePolynomialCoeffParameter`
            The aspheric coefficient parameter for the specified term.
        """
        if n < 1 or n > self.num_terms.value:
            raise ValueError(f"Coefficient index must be between 1 and {self.num_terms.value}.")
        return getattr(self, f"_a{n}")

    def get_radial_order(self, n: int) -> NormalizedSurfacePolynomialCoeffParameter:
        """Get the aspheric coefficient parameter for the :math:`r^{n}` term.

        Parameters
        ----------
        n : int
            The radial order, which must be an even integer.

        Returns
        -------
        coeff_param : :class:`.NormalizedSurfacePolynomialCoeffParameter`
            The aspheric coefficient parameter for the specified term.
        """
        if n < 1:
            raise ValueError("Radial order must be a positive integer.")
        if n > self.num_terms.value:
            raise ValueError(f"Radial order {n} exceeds the highest power term: {self.num_terms.value}.")
        return getattr(self, f"_a{n}")
