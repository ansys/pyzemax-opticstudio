"""Null non-sequential object type."""

from dataclasses import dataclass

from ..enums import NscObjectType
from .nscobj import NscObject, NscObjectData


@dataclass(init=False, frozen=True)
class NullObjectData(NscObjectData):
    """Data associated with a null non-sequential object."""

    _obj_type = NscObjectType.NullObject


class NullObject(NscObject[NullObjectData]):
    """A null non-sequential object type."""

    data_class_type = NullObjectData

    _api_data_name = "NullObject"

    _disabled_params = ("material",)
