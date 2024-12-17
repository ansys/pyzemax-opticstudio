"""Coordinate break surface types and associated logic."""

from dataclasses import dataclass
import math
from typing import Literal

import numpy as np

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.coord import DecenterParameter, TiltParameter
from ..utilities.strings import quoted
from ..utilities.units import lens_quantity, to_quantity
from .surface import Surface, SurfaceData


@dataclass(init=False, frozen=True)
class CoordinateBreakData(SurfaceData):
    """Data associated with a coordinate break surface."""

    xdec: Quantity = Quantity(0.0, "mm")
    ydec: Quantity = Quantity(0.0, "mm")
    xtilt: Quantity = Quantity(0.0, "degrees")
    ytilt: Quantity = Quantity(0.0, "degrees")
    ztilt: Quantity = Quantity(0.0, "degrees")
    order: Literal["decenter_tilt", "tilt_decenter"] = "decenter_tilt"

    _surf_type = SurfaceType.CoordinateBreak

    _name_formatter = {
        **SurfaceData._name_formatter,
        "xdec": "Decenter X",
        "ydec": "Decenter Y",
        "xtilt": "Tilt about X",
        "ytilt": "Tilt about Y",
        "ztilt": "Tilt about Z",
    }

    _value_formatter = {
        **SurfaceData._value_formatter,
        "order": lambda v: quoted(v.replace("_", " -> ")),
    }

    def __init__(
        self,
        thickness: Quantity | float | str = 0.0,
        xdec: Quantity | float | str = 0.0,
        ydec: Quantity | float | str = 0.0,
        xtilt: Quantity | float | str = 0.0,
        ytilt: Quantity | float | str = 0.0,
        ztilt: Quantity | float | str = 0.0,
        order: Literal["decenter_tilt", "tilt_decenter"] = "decenter_tilt",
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


class CoordinateBreak(Surface):
    """A sequential coordinate break surface type."""

    data_class_type = CoordinateBreakData

    _disabled_params = (
        "chip_zone",
        "clear_sdia",
        "coating",
        "conic",
        "material",
        "mech_sdia",
        "radius",
        "tce",
    )

    def _init_params(self):
        from .. import _SESSION

        super()._init_params()

        Data = _SESSION.zos.ZOSAPI.Editors.LDE.ISurfaceCoordinateBreak(self.TheLDERow.SurfaceData)
        self.__xdec = DecenterParameter(self, Data.Decenter_X_Cell, "x")
        self.__ydec = DecenterParameter(self, Data.Decenter_Y_Cell, "y")
        self.__xtilt = TiltParameter(self, Data.TiltAbout_X_Cell, "x")
        self.__ytilt = TiltParameter(self, Data.TiltAbout_Y_Cell, "y")
        self.__ztilt = TiltParameter(self, Data.TiltAbout_Z_Cell, "z")

    @property
    def order(self) -> Literal["decenter_tilt", "tilt_decenter"]:
        """Order of transformation."""
        from .. import _SESSION

        Data = _SESSION.zos.ZOSAPI.Editors.LDE.ISurfaceCoordinateBreak(self.TheLDERow.SurfaceData)
        order = int(Data.Order)
        match order:
            case 0:
                return "decenter_tilt"
            case _:
                return "tilt_decenter"

    @order.setter
    def order(self, value: Literal["decenter_tilt", "tilt_decenter"]):
        from .. import _SESSION

        Data = _SESSION.zos.ZOSAPI.Editors.LDE.ISurfaceCoordinateBreak(self.TheLDERow.SurfaceData)
        match value:
            case "decenter_tilt":
                Data.Order = 0
            case "tilt_decenter":
                Data.Order = 1
            case _:
                raise ValueError(
                    f"Expected order to be either 'decenter_tilt' or 'tilt_decenter', but got {value}"
                )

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

        See :meth:`.Surface.sag` for parameter and return object details.
        """
        opsys = self.opsys
        x = lens_quantity(x, opsys=opsys).m
        y = lens_quantity(y, opsys=opsys).m
        return lens_quantity(0.0 * (x + y), opsys=opsys)
