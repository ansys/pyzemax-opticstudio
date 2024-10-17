"""Point source type and associated logic."""

import abc
from dataclasses import dataclass

from ... import Quantity
from ...enums import NscObjectType
from ...parameter.coord import PositionParameter
from ...parameter.sdia import HalfWidthParameter, MinHalfWidthParameter
from ...parameter.sources import (
    CosineExponentParameter,
    GaussDistributionParameter,
    SourceDistanceParameter,
)
from ...utilities.units import lens_quantity
from .base import SourceObject, SourceObjectData


@dataclass(init=False, frozen=True)
class SourceEllipseObjectData(SourceObjectData):
    """Data associated with a non-sequential source ellipse object."""

    x_half_width: Quantity = Quantity(0.0, "mm")
    y_half_width: Quantity = Quantity(0.0, "mm")
    distance: Quantity = Quantity(0.0, "mm")
    cosine_exp: float = 0.0
    gauss_x: float = 0.0
    gauss_y: float = 0.0
    source_x: Quantity = Quantity(0.0, "mm")
    source_y: Quantity = Quantity(0.0, "mm")
    min_x_half_width: Quantity = Quantity(0.0, "mm")
    min_y_half_width: Quantity = Quantity(0.0, "mm")

    _obj_type = NscObjectType.SourceEllipse

    def __init__(
        self,
        x: Quantity | float | str = 0.0,
        y: Quantity | float | str = 0.0,
        z: Quantity | float | str = 0.0,
        tx: Quantity | float | str = 0.0,
        ty: Quantity | float | str = 0.0,
        tz: Quantity | float | str = 0.0,
        num_analysis_rays: int = 10000,
        num_layout_rays: int = 0,
        power: Quantity | float | str = 1.0,
        wave_number: int = 0,
        x_half_width: Quantity | float | str = 0.0,
        y_half_width: Quantity | float | str = 0.0,
        distance: Quantity | float | str = 0.0,
        cosine_exp: float = 0.0,
        gauss_x: float = 0.0,
        gauss_y: float = 0.0,
        source_x: Quantity | float | str = 0.0,
        source_y: Quantity | float | str = 0.0,
        min_x_half_width: Quantity | float | str = 0.0,
        min_y_half_width: Quantity | float | str = 0.0,
    ):
        """Construct the source ellipse data."""
        super().__init__(
            x=x,
            y=y,
            z=z,
            tx=tx,
            ty=ty,
            tz=tz,
            num_analysis_rays=num_analysis_rays,
            num_layout_rays=num_layout_rays,
            power=power,
            wave_number=wave_number,
        )

        object.__setattr__(self, "x_half_width", lens_quantity(x_half_width))
        object.__setattr__(self, "y_half_width", lens_quantity(y_half_width))
        object.__setattr__(self, "distance", lens_quantity(distance))
        object.__setattr__(self, "cosine_exp", cosine_exp)
        object.__setattr__(self, "gauss_x", gauss_x)
        object.__setattr__(self, "gauss_y", gauss_y)
        object.__setattr__(self, "source_x", source_x)
        object.__setattr__(self, "source_y", source_y)
        object.__setattr__(self, "min_x_half_width", lens_quantity(min_x_half_width))
        object.__setattr__(self, "min_y_half_width", lens_quantity(min_y_half_width))

    def __str__(self) -> str:
        """Make a string representation of the source ellipse object data."""
        return (
            super().__str__()
            + f"""
    X Half-Width      : {self.x_half_width:~P}
    Y Half-Width      : {self.y_half_width:~P}
    Source Distance   : {self.distance:~P}
    Cosine Exponent   : {self.cosine_exp}
    Gauss X           : {self.gauss_x}
    Gauss Y           : {self.gauss_y}
    Source X          : {self.source_x:~P}
    Source Y          : {self.source_y:~P}
    Min. X Half-Width : {self.min_x_half_width:~P}
    Min. Y Half-Width : {self.min_y_half_width:~P}"""
        )


class SourceEllipseObject(SourceObject, abc.ABC):
    """A source ellipse non-sequential object type."""

    data_class_type = SourceEllipseObjectData

    def _init_params(self):
        from ... import _SESSION

        super()._init_params()

        Data = _SESSION.zos.ZOSAPI.Editors.NCE.IObjectSourceEllipse(self.TheNCERow.ObjectData)
        self.__x_half_width = HalfWidthParameter(self, Data.XHalfWidthCell, axis="x")
        self.__y_half_width = HalfWidthParameter(self, Data.YHalfWidthCell, axis="y")
        self.__min_x_half_width = MinHalfWidthParameter(self, Data.MinXHalfWidthCell, axis="x")
        self.__min_y_half_width = MinHalfWidthParameter(self, Data.MinYHalfWidthCell, axis="y")
        self.__source_distance = SourceDistanceParameter(self, Data.SourceDistanceCell)
        self.__cosine_exp = CosineExponentParameter(self, Data.CosineExponentCell)
        self.__gauss_x = GaussDistributionParameter(self, Data.GaussGXCell, axis="x")
        self.__gauss_y = GaussDistributionParameter(self, Data.GaussGYCell, axis="y")
        self.__source_x = PositionParameter(self, Data.SourceXCell, axis="x")
        self.__source_y = PositionParameter(self, Data.SourceYCell, axis="y")

    # TODO (sjr) Add some useful methods / warnings for below depending on what "mode" the source
    #            ellipse is in (e.g., of cosine_exp non-zero then gauss_x, gauss_y ignored, etc.)

    @property
    def cosine_exp(self) -> CosineExponentParameter:
        """Power on the cosine term of the source distribution."""
        return self.__cosine_exp

    @cosine_exp.setter
    def cosine_exp(self, value: float):
        self.__cosine_exp.value = value

    @property
    def distance(self) -> SourceDistanceParameter:
        """Distance along local z-axis from apparent source point to source object."""
        return self.__source_distance

    @distance.setter
    def distance(self, value: Quantity | float | str):
        self.__source_distance.value = value

    @property
    def gauss_x(self) -> GaussDistributionParameter:
        """The x term in the source Gaussian distribution."""
        return self.__gauss_x

    @gauss_x.setter
    def gauss_x(self, value: float):
        self.__gauss_x.value = value

    @property
    def gauss_y(self) -> GaussDistributionParameter:
        """The y term in the source Gaussian distribution."""
        return self.__gauss_y

    @gauss_y.setter
    def gauss_y(self, value: float):
        self.__gauss_y.value = value

    @property
    def source_x(self) -> PositionParameter:
        """X coordinate of the point that emits the rays."""
        return self.__source_x

    @source_x.setter
    def source_x(self, value: Quantity | float | str):
        self.__source_x.value = value

    @property
    def source_y(self) -> PositionParameter:
        """Y coordinate of the point that emits the rays."""
        return self.__source_y

    @source_y.setter
    def source_y(self, value: Quantity | float | str):
        self.__source_y.value = value

    @property
    def x_half_width(self) -> HalfWidthParameter:
        """Half width in the x direction."""
        return self.__x_half_width

    @x_half_width.setter
    def x_half_width(self, value: Quantity | float | str):
        self.__x_half_width.value = value

    @property
    def y_half_width(self) -> HalfWidthParameter:
        """Half width in the y direction."""
        return self.__y_half_width

    @y_half_width.setter
    def y_half_width(self, value: Quantity | float | str):
        self.__y_half_width.value = value

    @property
    def min_x_half_width(self) -> MinHalfWidthParameter:
        """Minimum half width in the x direction."""
        return self.__min_x_half_width

    @min_x_half_width.setter
    def min_x_half_width(self, value: Quantity | float | str):
        self.__min_x_half_width.value = value

    @property
    def min_y_half_width(self) -> MinHalfWidthParameter:
        """Minimum half width in the y direction."""
        return self.__min_y_half_width

    @min_y_half_width.setter
    def min_y_half_width(self, value: Quantity | float | str):
        self.__min_y_half_width.value = value
