"""Aspheric surface types and associated logic."""

from dataclasses import dataclass
import math

import numpy as np

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.asphere_coeff import AsphereCoeffParameter
from ..parameter.base import _ParameterInfo
from ..utilities._type_aliases import (
    AnyArrayTy,
    BooleanArrayTy,
    ConvertableToRealScalarQuantityTy,
    DoubleArrayTy,
    RealFlexTy,
    RealQuantityMaybeArrayTy,
    RealQuantityTy,
    RealValueOrQuantityTy,
)
from ..utilities.units import dimensionless_quantity, get_lens_units, lens_quantity, to_quantity
from .surface import Surface, SurfaceData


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


class EvenAsphere(Surface):
    """A sequential even aspheric surface type."""

    data_class_type = EvenAsphereData

    _api_data_name = "ISurfaceEvenAspheric"

    _param_metadata = {
        **Surface._param_metadata,
        "a1": _ParameterInfo(
            AsphereCoeffParameter, "TheData.NthEvenOrderTermCell", 2, radial_order=2
        ),
        "a2": _ParameterInfo(
            AsphereCoeffParameter, "TheData.NthEvenOrderTermCell", 4, radial_order=4
        ),
        "a3": _ParameterInfo(
            AsphereCoeffParameter, "TheData.NthEvenOrderTermCell", 6, radial_order=6
        ),
        "a4": _ParameterInfo(
            AsphereCoeffParameter, "TheData.NthEvenOrderTermCell", 8, radial_order=8
        ),
        "a5": _ParameterInfo(
            AsphereCoeffParameter, "TheData.NthEvenOrderTermCell", 10, radial_order=10
        ),
        "a6": _ParameterInfo(
            AsphereCoeffParameter, "TheData.NthEvenOrderTermCell", 12, radial_order=12
        ),
        "a7": _ParameterInfo(
            AsphereCoeffParameter, "TheData.NthEvenOrderTermCell", 14, radial_order=14
        ),
        "a8": _ParameterInfo(
            AsphereCoeffParameter, "TheData.NthEvenOrderTermCell", 16, radial_order=16
        ),
    }

    @property
    def a1(self) -> AsphereCoeffParameter:
        """First aspheric coefficient, for :math:`r^2` term."""
        return self._a1

    @a1.setter
    def a1(self, value: ConvertableToRealScalarQuantityTy):
        self._a1.value = value

    @property
    def a2(self) -> AsphereCoeffParameter:
        """Second aspheric coefficient, for :math:`r^4` term."""
        return self._a2

    @a2.setter
    def a2(self, value: ConvertableToRealScalarQuantityTy):
        self._a2.value = value

    @property
    def a3(self) -> AsphereCoeffParameter:
        """Third aspheric coefficient, for :math:`r^6` term."""
        return self._a3

    @a3.setter
    def a3(self, value: ConvertableToRealScalarQuantityTy):
        self._a3.value = value

    @property
    def a4(self) -> AsphereCoeffParameter:
        """Fourth aspheric coefficient, for :math:`r^8` term."""
        return self._a4

    @a4.setter
    def a4(self, value: ConvertableToRealScalarQuantityTy):
        self._a4.value = value

    @property
    def a5(self) -> AsphereCoeffParameter:
        """Fifth aspheric coefficient, for :math:`r^10` term."""
        return self._a5

    @a5.setter
    def a5(self, value: ConvertableToRealScalarQuantityTy):
        self._a5.value = value

    @property
    def a6(self) -> AsphereCoeffParameter:
        """Sixth aspheric coefficient, for :math:`r^12` term."""
        return self._a6

    @a6.setter
    def a6(self, value: ConvertableToRealScalarQuantityTy):
        self._a6.value = value

    @property
    def a7(self) -> AsphereCoeffParameter:
        """Seventh aspheric coefficient, for :math:`r^14` term."""
        return self._a7

    @a7.setter
    def a7(self, value: ConvertableToRealScalarQuantityTy):
        self._a7.value = value

    @property
    def a8(self) -> AsphereCoeffParameter:
        """Eighth aspheric coefficient, for :math:`r^16` term."""
        return self._a8

    @a8.setter
    def a8(self, value: ConvertableToRealScalarQuantityTy):
        self._a8.value = value

    @property
    def has_nonzero_terms(self) -> bool:
        """Whether any of the aspheric terms are non-zero."""
        return np.any(self.get_coeff_values() != 0)

    @property
    def coeffs(self) -> AnyArrayTy:
        """A :class:`numpy.ndarray` of references to each aspheric term."""
        return np.array([self.a1, self.a2, self.a3, self.a4, self.a5, self.a6, self.a7, self.a8])

    def get_coeff_values(self) -> DoubleArrayTy:
        """Make a :class:`numpy.ndarray` of the current values of each aspheric term."""
        return np.array(
            [
                float(self.a1),
                float(self.a2),
                float(self.a3),
                float(self.a4),
                float(self.a5),
                float(self.a6),
                float(self.a7),
                float(self.a8),
            ],
            dtype=np.float64,
        )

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
            z += a * r2 ** (i + 1)
        return lens_quantity(z, opsys=opsys)

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        """Boolean mask indicating valid sag points within the even asphere aperture.

        See :meth:`.Surface.sag_mask` for parameter and return object details.
        """
        return self._std_sag_mask(nx, ny)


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


class OddAsphere(Surface):
    """A sequential odd aspheric surface type."""

    data_class_type = OddAsphereData

    _api_data_name = "ISurfaceOddAsphere"

    _param_metadata = {
        **Surface._param_metadata,
        "a1": _ParameterInfo(AsphereCoeffParameter, "TheData.NthOrderTermCell", 1, radial_order=1),
        "a2": _ParameterInfo(AsphereCoeffParameter, "TheData.NthOrderTermCell", 2, radial_order=2),
        "a3": _ParameterInfo(AsphereCoeffParameter, "TheData.NthOrderTermCell", 3, radial_order=3),
        "a4": _ParameterInfo(AsphereCoeffParameter, "TheData.NthOrderTermCell", 4, radial_order=4),
        "a5": _ParameterInfo(AsphereCoeffParameter, "TheData.NthOrderTermCell", 5, radial_order=5),
        "a6": _ParameterInfo(AsphereCoeffParameter, "TheData.NthOrderTermCell", 6, radial_order=6),
        "a7": _ParameterInfo(AsphereCoeffParameter, "TheData.NthOrderTermCell", 7, radial_order=7),
        "a8": _ParameterInfo(AsphereCoeffParameter, "TheData.NthOrderTermCell", 8, radial_order=8),
    }

    @property
    def a1(self) -> AsphereCoeffParameter:
        """First aspheric coefficient, for :math:`r^1` term."""
        return self._a1

    @a1.setter
    def a1(self, value: ConvertableToRealScalarQuantityTy):
        self._a1.value = value

    @property
    def a2(self) -> AsphereCoeffParameter:
        """Second aspheric coefficient, for :math:`r^2` term."""
        return self._a2

    @a2.setter
    def a2(self, value: ConvertableToRealScalarQuantityTy):
        self._a2.value = value

    @property
    def a3(self) -> AsphereCoeffParameter:
        """Third aspheric coefficient, for :math:`r^3` term."""
        return self._a3

    @a3.setter
    def a3(self, value: ConvertableToRealScalarQuantityTy):
        self._a3.value = value

    @property
    def a4(self) -> AsphereCoeffParameter:
        """Fourth aspheric coefficient, for :math:`r^4` term."""
        return self._a4

    @a4.setter
    def a4(self, value: ConvertableToRealScalarQuantityTy):
        self._a4.value = value

    @property
    def a5(self) -> AsphereCoeffParameter:
        """Fifth aspheric coefficient, for :math:`r^5` term."""
        return self._a5

    @a5.setter
    def a5(self, value: ConvertableToRealScalarQuantityTy):
        self._a5.value = value

    @property
    def a6(self) -> AsphereCoeffParameter:
        """Sixth aspheric coefficient, for :math:`r^6` term."""
        return self._a6

    @a6.setter
    def a6(self, value: ConvertableToRealScalarQuantityTy):
        self._a6.value = value

    @property
    def a7(self) -> AsphereCoeffParameter:
        """Seventh aspheric coefficient, for :math:`r^7` term."""
        return self._a7

    @a7.setter
    def a7(self, value: ConvertableToRealScalarQuantityTy):
        self._a7.value = value

    @property
    def a8(self) -> AsphereCoeffParameter:
        """Eighth aspheric coefficient, for :math:`r^8` term."""
        return self._a8

    @a8.setter
    def a8(self, value: ConvertableToRealScalarQuantityTy):
        self._a8.value = value

    @property
    def has_nonzero_terms(self) -> bool:
        """Whether any of the aspheric terms are non-zero."""
        return np.any(self.get_coeff_values() != 0)

    @property
    def coeffs(self) -> AnyArrayTy:
        """A :class:`numpy.ndarray` of references to each aspheric term."""
        return np.array(
            [self.a1, self.a2, self.a3, self.a4, self.a5, self.a6, self.a7, self.a8],
        )

    def get_coeff_values(self) -> DoubleArrayTy:
        """Make a :class:`numpy.ndarray` of the current values of each aspheric term."""
        return np.array(
            [
                float(self.a1),
                float(self.a2),
                float(self.a3),
                float(self.a4),
                float(self.a5),
                float(self.a6),
                float(self.a7),
                float(self.a8),
            ],
            dtype=np.float64,
        )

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
            z += a * r ** (i + 1)
        return lens_quantity(z, opsys=opsys)

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        """Boolean mask indicating valid sag points within the odd asphere aperture.

        See :meth:`.Surface.sag_mask` for parameter and return object details.
        """
        return self._std_sag_mask(nx, ny)
