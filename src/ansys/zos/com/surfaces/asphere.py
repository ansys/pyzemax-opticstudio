"""Aspheric surface types and associated logic."""

from dataclasses import dataclass
import math

import numpy as np

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.asphere_coeff import AsphereCoeffParameter
from ..utilities.units import dimensionless_quantity, get_lens_units, lens_quantity, to_quantity
from .surface import Surface, SurfaceData


@dataclass(init=False, frozen=True)
class EvenAsphereData(SurfaceData):
    """Data associated with a Even Aspheric lens surface."""

    a1: Quantity = Quantity(0.0, "mm**-1")
    a2: Quantity = Quantity(0.0, "mm**-3")
    a3: Quantity = Quantity(0.0, "mm**-5")
    a4: Quantity = Quantity(0.0, "mm**-7")
    a5: Quantity = Quantity(0.0, "mm**-9")
    a6: Quantity = Quantity(0.0, "mm**-11")
    a7: Quantity = Quantity(0.0, "mm**-13")
    a8: Quantity = Quantity(0.0, "mm**-15")

    _surf_type = SurfaceType.EvenAspheric

    def __init__(
        self,
        chip_zone: Quantity | float | str = 0.0,
        clear_sdia: Quantity | float | str = 0.0,
        coating: str = "",
        conic: Quantity | float = 0.0,
        material: str = "",
        mech_sdia: Quantity | float | str = 0.0,
        radius: Quantity | float | str = math.inf,
        tce: Quantity | float = 0.0,
        thickness: Quantity | float | str = 0.0,
        a1: Quantity | float | str = 0.0,
        a2: Quantity | float | str = 0.0,
        a3: Quantity | float | str = 0.0,
        a4: Quantity | float | str = 0.0,
        a5: Quantity | float | str = 0.0,
        a6: Quantity | float | str = 0.0,
        a7: Quantity | float | str = 0.0,
        a8: Quantity | float | str = 0.0,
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

    def __str__(self) -> str:
        """Make a string representation of the surface data."""
        return (
            super().__str__()
            + f"""
    Alpha 1 (r^2)  : {self.a1:~P}
    Alpha 2 (r^4)  : {self.a2:~P}
    Alpha 3 (r^6)  : {self.a3:~P}
    Alpha 4 (r^8)  : {self.a4:~P}
    Alpha 5 (r^10) : {self.a5:~P}
    Alpha 6 (r^12) : {self.a6:~P}
    Alpha 7 (r^14) : {self.a7:~P}
    Alpha 8 (r^16) : {self.a8:~P}"""
        )


class EvenAsphere(Surface):
    """A sequential even aspheric surface type."""

    data_class_type = EvenAsphereData

    def _init_params(self):
        from .. import _SESSION

        super()._init_params()

        Data = _SESSION.zos.ZOSAPI.Editors.LDE.ISurfaceEvenAspheric(self.TheLDERow.SurfaceData)
        self.__a1 = AsphereCoeffParameter(self, Data.NthEvenOrderTermCell(2), 2)
        self.__a2 = AsphereCoeffParameter(self, Data.NthEvenOrderTermCell(4), 4)
        self.__a3 = AsphereCoeffParameter(self, Data.NthEvenOrderTermCell(6), 6)
        self.__a4 = AsphereCoeffParameter(self, Data.NthEvenOrderTermCell(8), 8)
        self.__a5 = AsphereCoeffParameter(self, Data.NthEvenOrderTermCell(10), 10)
        self.__a6 = AsphereCoeffParameter(self, Data.NthEvenOrderTermCell(12), 12)
        self.__a7 = AsphereCoeffParameter(self, Data.NthEvenOrderTermCell(14), 14)
        self.__a8 = AsphereCoeffParameter(self, Data.NthEvenOrderTermCell(16), 16)

    @property
    def a1(self) -> AsphereCoeffParameter:
        """First aspheric coefficient, for :math:`r^2` term."""
        return self.__a1

    @a1.setter
    def a1(self, value: float | Quantity | str):
        self.__a1.value = value

    @property
    def a2(self) -> AsphereCoeffParameter:
        """Second aspheric coefficient, for :math:`r^4` term."""
        return self.__a2

    @a2.setter
    def a2(self, value: float | Quantity | str):
        self.__a2.value = value

    @property
    def a3(self) -> AsphereCoeffParameter:
        """Third aspheric coefficient, for :math:`r^6` term."""
        return self.__a3

    @a3.setter
    def a3(self, value: float | Quantity | str):
        self.__a3.value = value

    @property
    def a4(self) -> AsphereCoeffParameter:
        """Fourth aspheric coefficient, for :math:`r^8` term."""
        return self.__a4

    @a4.setter
    def a4(self, value: float | Quantity | str):
        self.__a4.value = value

    @property
    def a5(self) -> AsphereCoeffParameter:
        """Fifth aspheric coefficient, for :math:`r^10` term."""
        return self.__a5

    @a5.setter
    def a5(self, value: float | Quantity | str):
        self.__a5.value = value

    @property
    def a6(self) -> AsphereCoeffParameter:
        """Sixth aspheric coefficient, for :math:`r^12` term."""
        return self.__a6

    @a6.setter
    def a6(self, value: float | Quantity | str):
        self.__a6.value = value

    @property
    def a7(self) -> AsphereCoeffParameter:
        """Seventh aspheric coefficient, for :math:`r^14` term."""
        return self.__a7

    @a7.setter
    def a7(self, value: float | Quantity | str):
        self.__a7.value = value

    @property
    def a8(self) -> AsphereCoeffParameter:
        """Eighth aspheric coefficient, for :math:`r^16` term."""
        return self.__a8

    @a8.setter
    def a8(self, value: float | Quantity | str):
        self.__a8.value = value

    @property
    def has_nonzero_terms(self) -> bool:
        """Whether any of the aspheric terms are non-zero."""
        return np.any(self.get_coeff_values() != 0)

    @property
    def coeffs(self):
        """A :class:`numpy.ndarray` of references to each aspheric term."""
        return np.array([self.a1, self.a2, self.a3, self.a4, self.a5, self.a6, self.a7, self.a8])

    def get_coeff_values(self):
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

    def sag(self, x: Quantity | float | np.ndarray, y: Quantity | float | np.ndarray) -> Quantity:
        """Sag of the even asphere surface, as measured from the vertex along the local z-axis.

        Parameters
        ----------
        x : :class:`pint.Quantity` | float | :class:`numpy.ndarray`
            X coordinate to compute sag at. This can be a :class:`numpy.ndarray`, which will result in an
            array of returned sag values.

        y : :class:`pint.Quantity` | float | :class:`numpy.ndarray`
            Y coordinate to compute sag at. This can be a :class:`numpy.ndarray`, which will result in an
            array of returned sag values.

        Returns
        -------
        z : :class:`pint.Quantity`
            The sag value(s) as a quantity in lens units.
        """
        opsys = self.opsys
        x = lens_quantity(x, opsys=opsys).m
        y = lens_quantity(y, opsys=opsys).m
        r2 = x**2 + y**2

        z = super().sag(x, y).m
        for i, a in enumerate(self.get_coeff_values()):
            z += a * r2 ** (i + 1)
        return lens_quantity(z, opsys=opsys)


@dataclass(init=False, frozen=True)
class OddAsphereData(SurfaceData):
    """Data associated with an Odd Aspheric lens surface."""

    a1: Quantity = Quantity(0.0)
    a2: Quantity = Quantity(0.0, "mm**-1")
    a3: Quantity = Quantity(0.0, "mm**-2")
    a4: Quantity = Quantity(0.0, "mm**-3")
    a5: Quantity = Quantity(0.0, "mm**-4")
    a6: Quantity = Quantity(0.0, "mm**-5")
    a7: Quantity = Quantity(0.0, "mm**-6")
    a8: Quantity = Quantity(0.0, "mm**-7")

    _surf_type = SurfaceType.OddAsphere

    def __init__(
        self,
        chip_zone: Quantity | float | str = 0.0,
        clear_sdia: Quantity | float | str = 0.0,
        coating: str = "",
        conic: Quantity | float = 0.0,
        material: str = "",
        mech_sdia: Quantity | float | str = 0.0,
        radius: Quantity | float | str = math.inf,
        tce: Quantity | float = 0.0,
        thickness: Quantity | float | str = 0.0,
        a1: Quantity | float | str = 0.0,
        a2: Quantity | float | str = 0.0,
        a3: Quantity | float | str = 0.0,
        a4: Quantity | float | str = 0.0,
        a5: Quantity | float | str = 0.0,
        a6: Quantity | float | str = 0.0,
        a7: Quantity | float | str = 0.0,
        a8: Quantity | float | str = 0.0,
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

    def __str__(self) -> str:
        """Make a string representation of the surface data."""
        return (
            super().__str__()
            + f"""
    Alpha 1 (r^1) : {self.a1:~P}
    Alpha 2 (r^2) : {self.a2:~P}
    Alpha 3 (r^3  : {self.a3:~P}
    Alpha 4 (r^4) : {self.a4:~P}
    Alpha 5 (r^5) : {self.a5:~P}
    Alpha 6 (r^6) : {self.a6:~P}
    Alpha 7 (r^7) : {self.a7:~P}
    Alpha 8 (r^8) : {self.a8:~P}"""
        )


class OddAsphere(Surface):
    """A sequential odd aspheric surface type."""

    data_class_type = OddAsphereData

    def _init_params(self):
        from .. import _SESSION

        super()._init_params()

        Data = _SESSION.zos.ZOSAPI.Editors.LDE.ISurfaceOddAsphere(self.TheLDERow.SurfaceData)
        self.__a1 = AsphereCoeffParameter(self, Data.NthOrderTermCell(1), 1)
        self.__a2 = AsphereCoeffParameter(self, Data.NthOrderTermCell(2), 2)
        self.__a3 = AsphereCoeffParameter(self, Data.NthOrderTermCell(3), 3)
        self.__a4 = AsphereCoeffParameter(self, Data.NthOrderTermCell(4), 4)
        self.__a5 = AsphereCoeffParameter(self, Data.NthOrderTermCell(5), 5)
        self.__a6 = AsphereCoeffParameter(self, Data.NthOrderTermCell(6), 6)
        self.__a7 = AsphereCoeffParameter(self, Data.NthOrderTermCell(7), 7)
        self.__a8 = AsphereCoeffParameter(self, Data.NthOrderTermCell(8), 8)

    @property
    def a1(self) -> AsphereCoeffParameter:
        """First aspheric coefficient, for :math:`r^1` term."""
        return self.__a1

    @a1.setter
    def a1(self, value: float | Quantity | str):
        self.__a1.value = value

    @property
    def a2(self) -> AsphereCoeffParameter:
        """Second aspheric coefficient, for :math:`r^2` term."""
        return self.__a2

    @a2.setter
    def a2(self, value: float | Quantity | str):
        self.__a2.value = value

    @property
    def a3(self) -> AsphereCoeffParameter:
        """Third aspheric coefficient, for :math:`r^3` term."""
        return self.__a3

    @a3.setter
    def a3(self, value: float | Quantity | str):
        self.__a3.value = value

    @property
    def a4(self) -> AsphereCoeffParameter:
        """Fourth aspheric coefficient, for :math:`r^4` term."""
        return self.__a4

    @a4.setter
    def a4(self, value: float | Quantity | str):
        self.__a4.value = value

    @property
    def a5(self) -> AsphereCoeffParameter:
        """Fifth aspheric coefficient, for :math:`r^5` term."""
        return self.__a5

    @a5.setter
    def a5(self, value: float | Quantity | str):
        self.__a5.value = value

    @property
    def a6(self) -> AsphereCoeffParameter:
        """Sixth aspheric coefficient, for :math:`r^6` term."""
        return self.__a6

    @a6.setter
    def a6(self, value: float | Quantity | str):
        self.__a6.value = value

    @property
    def a7(self) -> AsphereCoeffParameter:
        """Seventh aspheric coefficient, for :math:`r^7` term."""
        return self.__a7

    @a7.setter
    def a7(self, value: float | Quantity | str):
        self.__a7.value = value

    @property
    def a8(self) -> AsphereCoeffParameter:
        """Eighth aspheric coefficient, for :math:`r^8` term."""
        return self.__a8

    @a8.setter
    def a8(self, value: float | Quantity | str):
        self.__a8.value = value

    @property
    def has_nonzero_terms(self) -> bool:
        """Whether any of the aspheric terms are non-zero."""
        return np.any(self.get_coeff_values() != 0)

    @property
    def coeffs(self):
        """A :class:`numpy.ndarray` of references to each aspheric term."""
        return np.array(
            [self.a1, self.a2, self.a3, self.a4, self.a5, self.a6, self.a7, self.a8],
        )

    def get_coeff_values(self):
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

    def sag(self, x: Quantity | float | np.ndarray, y: Quantity | float | np.ndarray) -> Quantity:
        """Sag of the odd asphere surface, as measured from the vertex along the local z-axis.

        Parameters
        ----------
        x : :class:`pint.Quantity` | float | :class:`numpy.ndarray`
            X coordinate to compute sag at. This can be a :class:`numpy.ndarray`, which will result in an
            array of returned sag values.

        y : :class:`pint.Quantity` | float | :class:`numpy.ndarray`
            Y coordinate to compute sag at. This can be a :class:`numpy.ndarray`, which will result in an
            array of returned sag values.

        Returns
        -------
        z : :class:`pint.Quantity`
            The sag value(s) as a quantity in lens units.
        """
        opsys = self.opsys
        x = lens_quantity(x, opsys=opsys).m
        y = lens_quantity(y, opsys=opsys).m
        r = np.sqrt(x**2 + y**2)

        z = super().sag(x, y).m
        for i, a in enumerate(self.get_coeff_values()):
            z += a * r ** (i + 1)
        return lens_quantity(z, opsys=opsys)
