"""Base NSC source object type and associated logic."""

import abc
from dataclasses import dataclass
import numbers

from ... import Quantity
from ...parameter.sources import NumRaysParameter, PowerParameter, WavenumberParameter
from ...utilities.units import to_quantity
from ..nscobj import NscObject, NscObjectData


@dataclass(init=False, frozen=True)
class SourceObjectData(NscObjectData, abc.ABC):
    """Data common to non-sequential source objects."""

    num_analysis_rays: int = 0
    num_layout_rays: int = 0
    power: Quantity = Quantity(0.0, "W")
    wave_number: int = 0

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
    ):
        """Construct the source data."""
        super().__init__(material="", x=x, y=y, z=z, tx=tx, ty=ty, tz=tz)

        if not isinstance(num_analysis_rays, numbers.Integral) or num_analysis_rays < 0:
            raise ValueError("num_analysis_rays must be a non-negative integer")
        if not isinstance(num_layout_rays, numbers.Integral) or num_layout_rays < 0:
            raise ValueError("num_layout_rays must be a non-negative integer")

        power = to_quantity(power, "W")
        if power.m < 0.0:
            raise ValueError("power must be a non-negative value")

        object.__setattr__(self, "num_analysis_rays", num_analysis_rays)
        object.__setattr__(self, "num_layout_rays", num_layout_rays)
        object.__setattr__(self, "power", power)
        object.__setattr__(self, "wave_number", wave_number)

    def __str__(self) -> str:
        """Make a string representation of the source object data."""
        return (
            super().__str__()
            + f"""
    Num. Analysis Rays : {self.num_analysis_rays}
    Num. Layout Rays   : {self.num_layout_rays}
    Power              : {self.power:~P}
    Wave Number        : {self.wave_number}"""
        )


class SourceObject(NscObject, abc.ABC):
    """Abstract base type for a non-sequential mode source object."""

    data_class_type = SourceObjectData

    _disabled_params = ("material",)

    def _init_params(self):
        from ... import _SESSION

        super()._init_params()

        Data = _SESSION.zos.ZOSAPI.Editors.NCE.IObjectSources(self.TheNCERow.ObjectData)
        self.__num_analysis_rays = NumRaysParameter(
            self, Data.NumberOfAnalysisRaysCell, rays_type="analysis"
        )
        self.__num_layout_rays = NumRaysParameter(
            self, Data.NumberOfLayoutRaysCell, rays_type="layout"
        )
        self.__power = PowerParameter(self, Data.PowerCell)
        self.__wave_number = WavenumberParameter(self, Data.WaveNumberCell)

    def is_source(self):
        """Return true as this NSC object is of source type."""
        return True

    @property
    def num_analysis_rays(self) -> NumRaysParameter:
        """Number of analysis rays that the source will produce."""
        return self.__num_analysis_rays

    @num_analysis_rays.setter
    def num_analysis_rays(self, value: int):
        self.__num_analysis_rays.value = value

    @property
    def num_layout_rays(self) -> NumRaysParameter:
        """Number of layout rays that the source will produce."""
        return self.__num_layout_rays

    @num_layout_rays.setter
    def num_layout_rays(self, value: int):
        self.__num_layout_rays.value = value

    @property
    def power(self) -> PowerParameter:
        """Total power of the source."""
        return self.__power

    @power.setter
    def power(self, value: Quantity | float | str):
        self.__power.value = value

    @property
    def wave_number(self) -> WavenumberParameter:
        """Number of the wave source will produce (or zero for randomized polychromatic)."""
        return self.__wave_number

    @wave_number.setter
    def wave_number(self, value: int):
        self.__wave_number.value = value
