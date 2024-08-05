"""Coordinate break surface types and associated logic."""

from dataclasses import dataclass
from enum import Enum
import math

import numpy as np

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.coord import DecenterParameter, TiltParameter
from ..utilities.units import lens_quantity, to_quantity
from .surface import Surface, SurfaceData


class TransformOrder(Enum):
    """Order of transformation operations for coordinate break surfaces.

    - ``DecenterThenTilt``: decenter in x, y first, then tilt about x, y, z, respectively.
    - ``TiltThenDecenter``: tilt about z, y, x, respectively, first, then decenter in x, y.
    """

    DecenterThenTilt = 0
    TiltThenDecenter = 1


@dataclass(init=False, frozen=True)
class CoordinateBreakData(SurfaceData):
    """Data associated with a coordinate break surface."""

    xdec: Quantity = Quantity(0.0, "mm")
    ydec: Quantity = Quantity(0.0, "mm")
    xtilt: Quantity = Quantity(0.0, "degrees")
    ytilt: Quantity = Quantity(0.0, "degrees")
    ztilt: Quantity = Quantity(0.0, "degrees")
    order: TransformOrder = TransformOrder.DecenterThenTilt

    _surf_type = SurfaceType.CoordinateBreak

    def __init__(
        self,
        thickness: Quantity | float | str = 0.0,
        xdec: Quantity | float | str = 0.0,
        ydec: Quantity | float | str = 0.0,
        xtilt: Quantity | float | str = 0.0,
        ytilt: Quantity | float | str = 0.0,
        ztilt: Quantity | float | str = 0.0,
        order: TransformOrder = TransformOrder.DecenterThenTilt,
    ):
        """Construct the coordinate break surface data."""
        super().__init__(
            chip_zone=0,
            clear_sdia=0,
            coating="",
            conic=0,
            material="",
            mech_sdia=0,
            radius=math.inf,
            tce=0,
            thickness=thickness,
        )
        object.__setattr__(self, "xdec", lens_quantity(xdec))
        object.__setattr__(self, "ydec", lens_quantity(ydec))
        object.__setattr__(self, "xtilt", to_quantity(xtilt, "degrees"))
        object.__setattr__(self, "ytilt", to_quantity(ytilt, "degrees"))
        object.__setattr__(self, "ztilt", to_quantity(ztilt, "degrees"))
        object.__setattr__(self, "order", order)

    def __str__(self) -> str:
        """Make a string representation of the surface data."""
        return (
            super().__str__()
            + f"""
    xdec  : {self.xdec:~P}
    ydec  : {self.ydec:~P}
    xtilt : {self.xtilt:~P}
    ytilt : {self.ytilt:~P}
    ztilt : {self.ztilt:~P}"""
        )


class CoordinateBreak(Surface):
    """A sequential coordinate break surface type."""

    data_class_type = CoordinateBreakData

    def __init__(self, LDERow, opsys):
        """Construct the coordinate break surface."""
        super().__init__(
            LDERow,
            opsys,
            disable_params=(
                "chip_zone",
                "clear_sdia",
                "coating",
                "conic",
                "material",
                "mech_sdia",
                "radius",
                "tce",
            ),
        )

    def _init_params(self):
        from .. import _SESSION

        Data = _SESSION.zos.ZOSAPI.Editors.LDE.ISurfaceCoordinateBreak(self.TheLDERow.SurfaceData)
        self.__xdec = DecenterParameter(Data.Decenter_X_Cell)
        self.__ydec = DecenterParameter(Data.Decenter_Y_Cell)
        self.__xtilt = TiltParameter(Data.TiltAbout_X_Cell)
        self.__ytilt = TiltParameter(Data.TiltAbout_Y_Cell)
        self.__ztilt = TiltParameter(Data.TiltAbout_Z_Cell)

    @property
    def order(self) -> TransformOrder:
        """Order of transformation, see :class:`.TransformOrder` for details."""
        from .. import _SESSION

        Data = _SESSION.zos.ZOSAPI.Editors.LDE.ISurfaceCoordinateBreak(self.TheLDERow.SurfaceData)
        order = int(Data.Order)
        if order != 0:
            order = 1

        return TransformOrder(order)

    @order.setter
    def order(self, value: TransformOrder | int):
        from .. import _SESSION

        if isinstance(value, TransformOrder):
            value = value.value

        Data = _SESSION.zos.ZOSAPI.Editors.LDE.ISurfaceCoordinateBreak(self.TheLDERow.SurfaceData)
        Data.Order = int(value)

    @property
    def xdec(self) -> DecenterParameter:
        """Decenter in x-direction."""
        return self.__xdec

    @xdec.setter
    def xdec(self, value: float | Quantity | str):
        self.__xdec.value = value

    @property
    def ydec(self) -> DecenterParameter:
        """Decenter in y-direction."""
        return self.__ydec

    @ydec.setter
    def ydec(self, value: float | Quantity | str):
        self.__ydec.value = value

    @property
    def xtilt(self) -> TiltParameter:
        """Tilt angle about the x-axis."""
        return self.__xtilt

    @xtilt.setter
    def xtilt(self, value: float | Quantity | str):
        self.__xtilt.value = value

    @property
    def ytilt(self) -> TiltParameter:
        """Tilt angle about the y-axis."""
        return self.__ytilt

    @ytilt.setter
    def ytilt(self, value: float | Quantity | str):
        self.__ytilt.value = value

    @property
    def ztilt(self) -> TiltParameter:
        """Tilt angle about the z-axis."""
        return self.__ztilt

    @ztilt.setter
    def ztilt(self, value: float | Quantity | str):
        self.__ztilt.value = value

    def sag(self, x: Quantity | float | np.ndarray, y: Quantity | float | np.ndarray) -> Quantity:
        """Sag of the coordinate break, will always return zero(es).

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
            The sag value(s) as a quantity in lens units. These will always be zero for this surface type.
        """
        opsys = self.opsys
        x = lens_quantity(x, opsys=opsys).m
        y = lens_quantity(y, opsys=opsys).m
        return lens_quantity(0.0 * (x + y), opsys=opsys)
