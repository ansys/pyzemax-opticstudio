"""Polynomial surface types and associated logic."""

from dataclasses import dataclass
from typing import cast

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.asphere_coeff import SurfacePolynomialCoeffParameter
from ..parameter.base import _ParameterInfo
from ..utilities._type_aliases import (
    BooleanArrayTy,
    ConvertableToRealScalarQuantityTy,
    RealFlexTy,
    RealQuantityMaybeArrayTy,
    RealQuantityTy,
)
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
        """Construct the even aspheric surface data."""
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
