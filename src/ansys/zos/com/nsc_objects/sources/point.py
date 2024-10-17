"""Point source type and associated logic."""

import abc
from dataclasses import dataclass

from ... import Quantity
from ...enums import NscObjectType
from ...parameter.sources import ConeAngleParameter
from ...utilities.units import to_quantity
from .base import SourceObject, SourceObjectData


@dataclass(init=False, frozen=True)
class SourcePointObjectData(SourceObjectData):
    """Data associated with a non-sequential source point object."""

    cone_angle: Quantity = Quantity(0.0, "deg")

    _obj_type = NscObjectType.SourcePoint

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
        cone_angle: Quantity | float | str = 0.0,
    ):
        """Construct the source point data."""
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

        object.__setattr__(self, "cone_angle", to_quantity(cone_angle, "deg"))

    def __str__(self) -> str:
        """Make a string representation of the source point object data."""
        return (
            super().__str__()
            + f"""
    Cone Angle : {self.cone_angle:~P}"""
        )


class SourcePointObject(SourceObject, abc.ABC):
    """A point source non-sequential object type."""

    data_class_type = SourcePointObjectData

    def _init_params(self):
        from ... import _SESSION

        super()._init_params()

        Data = _SESSION.zos.ZOSAPI.Editors.NCE.IObjectSourcePoint(self.TheNCERow.ObjectData)
        self.__cone_angle = ConeAngleParameter(self, Data.ConeAngleCell)

    @property
    def cone_angle(self) -> ConeAngleParameter:
        """The cone angle value."""
        return self.__cone_angle

    @cone_angle.setter
    def cone_angle(self, value: Quantity | float | str):
        self.__cone_angle.value = value
