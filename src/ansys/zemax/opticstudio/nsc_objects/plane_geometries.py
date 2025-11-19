"""Non-sequential 2D geometry objects."""

from dataclasses import dataclass

from .. import Quantity
from ..enums import NscObjectType
from ..parameter.base import _ParameterInfo
from ..parameter.coord import PositionParameter
from ..parameter.sdia import (
    HalfWidthParameter,
    MaxHalfWidthParameter,
    MinHalfWidthParameter,
)
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.units import lens_quantity
from .nscobj import NscObject, NscObjectData


@dataclass(init=False, frozen=True)
class AnnulusObjectData(NscObjectData):
    """Data for an annulus geometry object."""

    min_half_width_x: RealQuantityTy = Quantity(0.0, "mm")
    min_half_width_y: RealQuantityTy = Quantity(0.0, "mm")
    max_half_width_x: RealQuantityTy = Quantity(1.0, "mm")
    max_half_width_y: RealQuantityTy = Quantity(1.0, "mm")

    _obj_type = NscObjectType.Annulus

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0,
        y: ConvertableToRealScalarQuantityTy = 0,
        z: ConvertableToRealScalarQuantityTy = 0,
        tx: ConvertableToRealScalarQuantityTy = 0,
        ty: ConvertableToRealScalarQuantityTy = 0,
        tz: ConvertableToRealScalarQuantityTy = 0,
        material: str = "",
        min_half_width_x: ConvertableToRealScalarQuantityTy = 0.0,
        min_half_width_y: ConvertableToRealScalarQuantityTy = 0.0,
        max_half_width_x: ConvertableToRealScalarQuantityTy = 1.0,
        max_half_width_y: ConvertableToRealScalarQuantityTy = 1.0,
    ):
        """Construct the annulus geometry object data."""
        super().__init__(
            material=material,
            x=x,
            y=y,
            z=z,
            tx=tx,
            ty=ty,
            tz=tz,
        )
        object.__setattr__(self, "min_half_width_x", lens_quantity(min_half_width_x))
        object.__setattr__(self, "min_half_width_y", lens_quantity(min_half_width_y))
        object.__setattr__(self, "max_half_width_x", lens_quantity(max_half_width_x))
        object.__setattr__(self, "max_half_width_y", lens_quantity(max_half_width_y))


class AnnulusObject(NscObject):
    """Non-sequential annulus geometry object."""

    data_class_type = AnnulusObjectData

    _api_data_name = "IObjectAnnulus"

    _param_metadata = {
        **NscObject._param_metadata,
        "min_half_width_x": _ParameterInfo(
            MinHalfWidthParameter, "TheData.MinXHalfWidthCell", axis="x"
        ),
        "min_half_width_y": _ParameterInfo(
            MinHalfWidthParameter, "TheData.MinYHalfWidthCell", axis="y"
        ),
        "max_half_width_x": _ParameterInfo(
            MaxHalfWidthParameter, "TheData.MaxXHalfWidthCell", axis="x"
        ),
        "max_half_width_y": _ParameterInfo(
            MaxHalfWidthParameter, "TheData.MaxYHalfWidthCell", axis="y"
        ),
    }

    @property
    def min_half_width_x(self) -> MinHalfWidthParameter:
        """The minimum half-width in the x direction."""
        return self._min_half_width_x

    @min_half_width_x.setter
    def min_half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._min_half_width_x = value

    @property
    def min_half_width_y(self) -> MinHalfWidthParameter:
        """The minimum half-width in the y direction."""
        return self._min_half_width_y

    @min_half_width_y.setter
    def min_half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._min_half_width_y = value

    @property
    def max_half_width_x(self) -> MaxHalfWidthParameter:
        """The maximum half-width in the x direction."""
        return self._max_half_width_x

    @max_half_width_x.setter
    def max_half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._max_half_width_x = value

    @property
    def max_half_width_y(self) -> MaxHalfWidthParameter:
        """The maximum half-width in the y direction."""
        return self._max_half_width_y

    @max_half_width_y.setter
    def max_half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._max_half_width_y = value


@dataclass(init=False, frozen=True)
class EllipseObjectData(NscObjectData):
    """Data for an ellipse geometry object."""

    half_width_x: RealQuantityTy = Quantity(1.0, "mm")
    half_width_y: RealQuantityTy = Quantity(1.0, "mm")

    _obj_type = NscObjectType.Ellipse

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0,
        y: ConvertableToRealScalarQuantityTy = 0,
        z: ConvertableToRealScalarQuantityTy = 0,
        tx: ConvertableToRealScalarQuantityTy = 0,
        ty: ConvertableToRealScalarQuantityTy = 0,
        tz: ConvertableToRealScalarQuantityTy = 0,
        material: str = "",
        half_width_x: ConvertableToRealScalarQuantityTy = 1.0,
        half_width_y: ConvertableToRealScalarQuantityTy = 1.0,
    ):
        """Construct the ellipse geometry object data."""
        super().__init__(
            material=material,
            x=x,
            y=y,
            z=z,
            tx=tx,
            ty=ty,
            tz=tz,
        )
        object.__setattr__(self, "half_width_x", lens_quantity(half_width_x))
        object.__setattr__(self, "half_width_y", lens_quantity(half_width_y))


class EllipseObject(NscObject):
    """Non-sequential ellipse geometry object."""

    data_class_type = EllipseObjectData

    _api_data_name = "IObjectEllipse"

    _param_metadata = {
        **NscObject._param_metadata,
        "half_width_x": _ParameterInfo(HalfWidthParameter, "TheData.XHalfWidthCell", axis="x"),
        "half_width_y": _ParameterInfo(HalfWidthParameter, "TheData.YHalfWidthCell", axis="y"),
    }

    @property
    def half_width_x(self) -> HalfWidthParameter:
        """The half-width in the x direction."""
        return self._half_width_x

    @half_width_x.setter
    def half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_x = value

    @property
    def half_width_y(self) -> HalfWidthParameter:
        """The half-width in the y direction."""
        return self._half_width_y

    @half_width_y.setter
    def half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_y = value


@dataclass(init=False, frozen=True)
class RectangleObjectData(NscObjectData):
    """Data for a rectangle geometry object."""

    half_width_x: RealQuantityTy = Quantity(1.0, "mm")
    half_width_y: RealQuantityTy = Quantity(1.0, "mm")

    _obj_type = NscObjectType.Rectangle

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0,
        y: ConvertableToRealScalarQuantityTy = 0,
        z: ConvertableToRealScalarQuantityTy = 0,
        tx: ConvertableToRealScalarQuantityTy = 0,
        ty: ConvertableToRealScalarQuantityTy = 0,
        tz: ConvertableToRealScalarQuantityTy = 0,
        material: str = "",
        half_width_x: ConvertableToRealScalarQuantityTy = 1.0,
        half_width_y: ConvertableToRealScalarQuantityTy = 1.0,
    ):
        """Construct the rectangle geometry object data."""
        super().__init__(
            material=material,
            x=x,
            y=y,
            z=z,
            tx=tx,
            ty=ty,
            tz=tz,
        )
        object.__setattr__(self, "half_width_x", lens_quantity(half_width_x))
        object.__setattr__(self, "half_width_y", lens_quantity(half_width_y))


class RectangleObject(NscObject):
    """Non-sequential rectangle geometry object."""

    data_class_type = RectangleObjectData

    _api_data_name = "IObjectRectangle"

    _param_metadata = {
        **NscObject._param_metadata,
        "half_width_x": _ParameterInfo(HalfWidthParameter, "TheData.XHalfWidthCell", axis="x"),
        "half_width_y": _ParameterInfo(HalfWidthParameter, "TheData.YHalfWidthCell", axis="y"),
    }

    @property
    def half_width_x(self) -> HalfWidthParameter:
        """The half-width in the x direction."""
        return self._half_width_x

    @half_width_x.setter
    def half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_x = value

    @property
    def half_width_y(self) -> HalfWidthParameter:
        """The half-width in the y direction."""
        return self._half_width_y

    @half_width_y.setter
    def half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_y = value


@dataclass(init=False, frozen=True)
class TriangleObjectData(NscObjectData):
    """Data for a triangle geometry object."""

    x1: RealQuantityTy = Quantity(1.0, "mm")
    y1: RealQuantityTy = Quantity(1.0, "mm")
    x2: RealQuantityTy = Quantity(1.0, "mm")
    y2: RealQuantityTy = Quantity(1.0, "mm")
    x3: RealQuantityTy = Quantity(1.0, "mm")
    y3: RealQuantityTy = Quantity(1.0, "mm")

    _obj_type = NscObjectType.Triangle

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0,
        y: ConvertableToRealScalarQuantityTy = 0,
        z: ConvertableToRealScalarQuantityTy = 0,
        tx: ConvertableToRealScalarQuantityTy = 0,
        ty: ConvertableToRealScalarQuantityTy = 0,
        tz: ConvertableToRealScalarQuantityTy = 0,
        material: str = "",
        x1: ConvertableToRealScalarQuantityTy = 0.0,
        y1: ConvertableToRealScalarQuantityTy = 0.0,
        x2: ConvertableToRealScalarQuantityTy = 1.0,
        y2: ConvertableToRealScalarQuantityTy = 0.0,
        x3: ConvertableToRealScalarQuantityTy = 0.0,
        y3: ConvertableToRealScalarQuantityTy = 1.0,
    ):
        """Construct the triangle geometry object data."""
        super().__init__(
            material=material,
            x=x,
            y=y,
            z=z,
            tx=tx,
            ty=ty,
            tz=tz,
        )
        object.__setattr__(self, "x1", lens_quantity(x1))
        object.__setattr__(self, "y1", lens_quantity(y1))
        object.__setattr__(self, "x2", lens_quantity(x2))
        object.__setattr__(self, "y2", lens_quantity(y2))
        object.__setattr__(self, "x3", lens_quantity(x3))
        object.__setattr__(self, "y3", lens_quantity(y3))


class TriangleObject(NscObject):
    """Non-sequential triangle geometry object."""

    data_class_type = TriangleObjectData

    _api_data_name = "IObjectTriangle"

    _param_metadata = {
        **NscObject._param_metadata,
        "x1": _ParameterInfo(PositionParameter, "TheData.X1Cell", axis="x", number=1),
        "y1": _ParameterInfo(PositionParameter, "TheData.Y1Cell", axis="y", number=1),
        "x2": _ParameterInfo(PositionParameter, "TheData.X2Cell", axis="x", number=2),
        "y2": _ParameterInfo(PositionParameter, "TheData.Y2Cell", axis="y", number=2),
        "x3": _ParameterInfo(PositionParameter, "TheData.X3Cell", axis="x", number=3),
        "y3": _ParameterInfo(PositionParameter, "TheData.Y3Cell", axis="y", number=3),
    }

    @property
    def x1(self) -> PositionParameter:
        """The x coordinate of vertex 1."""
        return self._x1

    @x1.setter
    def x1(self, value: ConvertableToRealScalarQuantityTy):
        self._x1 = value

    @property
    def y1(self) -> PositionParameter:
        """The y coordinate of vertex 1."""
        return self._y1

    @y1.setter
    def y1(self, value: ConvertableToRealScalarQuantityTy):
        self._y1 = value

    @property
    def x2(self) -> PositionParameter:
        """The x coordinate of vertex 2."""
        return self._x2

    @x2.setter
    def x2(self, value: ConvertableToRealScalarQuantityTy):
        self._x2 = value

    @property
    def y2(self) -> PositionParameter:
        """The y coordinate of vertex 2."""
        return self._y2

    @y2.setter
    def y2(self, value: ConvertableToRealScalarQuantityTy):
        self._y2 = value

    @property
    def x3(self) -> PositionParameter:
        """The x coordinate of vertex 3."""
        return self._x3

    @x3.setter
    def x3(self, value: ConvertableToRealScalarQuantityTy):
        self._x3 = value

    @property
    def y3(self) -> PositionParameter:
        """The y coordinate of vertex 3."""
        return self._y3

    @y3.setter
    def y3(self, value: ConvertableToRealScalarQuantityTy):
        self._y3 = value
