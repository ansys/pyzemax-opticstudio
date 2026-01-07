"""Base NSC detector object type and associated logic."""

import abc
from dataclasses import dataclass

from ..._typing import TypeVar
from ..nscobj import NscObject, NscObjectData

# TODO (sjr) Implement common detector parameters and properties, as well as
#            useful methods for obtaining detector data.


@dataclass(init=False, frozen=True)
class DetectorObjectData(NscObjectData, abc.ABC):
    """Data common to non-sequential detector objects."""


T_DetectorObjData = TypeVar("T_DetectorObjData", bound=DetectorObjectData, covariant=True, default=DetectorObjectData)


class DetectorObject(NscObject[T_DetectorObjData], abc.ABC):
    """Base class for non-sequential detector objects."""

    data_class_type = DetectorObjectData

    @property
    def is_detector(self):
        """Return true as this NSC object is of detector type."""
        return True

    @property
    def is_source(self):
        """Return false as this NSC object is not of source type."""
        return False
