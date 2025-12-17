"""Detector rectangle NSC object."""

from dataclasses import dataclass
import numbers

from ... import Quantity
from ...enums import NscObjectType
from ...parameter.base import _ParameterInfo
from ...parameter.detectors import NumPixelsParameter
from ...parameter.sdia import HalfWidthParameter
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.units import lens_quantity
from .base import DetectorObject, DetectorObjectData

# TODO (sjr) Implement the other rectangle detector parameters and properties


@dataclass(init=False, frozen=True)
class DetectorRectangleObjectData(DetectorObjectData):
    """Data associated with a non-sequential detector rectangle object."""

    x_half_width: RealQuantityTy = Quantity(0.0, "mm")
    y_half_width: RealQuantityTy = Quantity(0.0, "mm")
    num_x_pixels: int = 0
    num_y_pixels: int = 0

    _obj_type = NscObjectType.DetectorRectangle

    _name_formatter = {
        **DetectorObjectData._name_formatter,
        "num_x_pixels": "Number of X Pixels",
        "num_y_pixels": "Number of Y Pixels",
    }

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        x_half_width: ConvertableToRealScalarQuantityTy = 1.0,
        y_half_width: ConvertableToRealScalarQuantityTy = 1.0,
        num_x_pixels: int = 1,
        num_y_pixels: int = 1,
    ):
        """Construct the detector rectangle data."""
        super().__init__(material=material, x=x, y=y, z=z, tx=tx, ty=ty, tz=tz)

        if not isinstance(num_x_pixels, numbers.Integral) or num_x_pixels <= 0:
            raise ValueError("num_x_pixels must be a positive integer")
        if not isinstance(num_y_pixels, numbers.Integral) or num_y_pixels <= 0:
            raise ValueError("num_y_pixels must be a positive integer")

        object.__setattr__(self, "x_half_width", lens_quantity(x_half_width))
        object.__setattr__(self, "y_half_width", lens_quantity(y_half_width))
        object.__setattr__(self, "num_x_pixels", num_x_pixels)
        object.__setattr__(self, "num_y_pixels", num_y_pixels)


class DetectorRectangleObject(DetectorObject):
    """Non-sequential detector rectangle object."""

    data_class_type = DetectorRectangleObjectData

    _api_data_name = "IObjectDetectorRectangle"

    _param_metadata = {
        **DetectorObject._param_metadata,
        "x_half_width": _ParameterInfo(HalfWidthParameter, "TheData.XHalfWidthCell", axis="x"),
        "y_half_width": _ParameterInfo(HalfWidthParameter, "TheData.YHalfWidthCell", axis="y"),
        "num_x_pixels": _ParameterInfo(NumPixelsParameter, "TheData.NumberXPixelsCell", axis="x"),
        "num_y_pixels": _ParameterInfo(NumPixelsParameter, "TheData.NumberYPixelsCell", axis="y"),
    }

    @property
    def num_x_pixels(self) -> NumPixelsParameter:
        """Number of pixels in the x direction."""
        return self._num_x_pixels

    @num_x_pixels.setter
    def num_x_pixels(self, value: int):
        self._num_x_pixels.value = value

    @property
    def num_y_pixels(self) -> NumPixelsParameter:
        """Number of pixels in the y direction."""
        return self._num_y_pixels

    @num_y_pixels.setter
    def num_y_pixels(self, value: int):
        self._num_y_pixels.value = value

    @property
    def x_half_width(self) -> HalfWidthParameter:
        """Half width in the x direction."""
        return self._x_half_width

    @x_half_width.setter
    def x_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._x_half_width.value = value

    @property
    def y_half_width(self) -> HalfWidthParameter:
        """Half width in the y direction."""
        return self._y_half_width

    @y_half_width.setter
    def y_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._y_half_width.value = value
