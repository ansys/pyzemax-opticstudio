# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""System field data classes."""

from collections.abc import Callable
from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING, Iterator
import weakref

import numpy as np
from pint.facets.plain import PlainUnit

from .. import Unit
from ..editor_row_base import EditorRowBase, EditorRowData
from ..enums.fields import FieldNormType, FieldType
from ..env import _TRACE_LOG_LEVEL, logtrace, temp_action_system_status_log_verbosity
from ..parameter.base import _ParameterInfo
from ..parameter.fields import (
    SystemFieldTANParameter,
    SystemFieldVANParameter,
    SystemFieldVCXParameter,
    SystemFieldVCYParameter,
    SystemFieldVDXParameter,
    SystemFieldVDYParameter,
    SystemFieldWeightParameter,
    SystemFieldXParameter,
    SystemFieldYParameter,
)
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy, StructArrayTy
from ..utilities.misc import PrintableBase, classproperty
from ..utilities.net import raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.refs import get_owning_opsys
from ..utilities.strings import indent
from ..utilities.units import to_quantity

if TYPE_CHECKING:
    from .seqsd import SeqSystemData

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class FieldData(EditorRowData):
    """Frozen data associated with a system :class:`.Field` object."""

    x: RealQuantityTy
    """The x-coordinate of the field."""
    y: RealQuantityTy
    """The y-coordinate of the field."""
    weight: float
    """The weight of the field."""
    vdx: float
    """The vignetting factor VDX of the field."""
    vdy: float
    """The vignetting factor VDY of the field."""
    vcx: float
    """The vignetting factor VCX of the field."""
    vcy: float
    """The vignetting factor VCY of the field."""
    van: float
    """The vignetting factor VAN of the field."""
    tan: float
    """The vignetting factor TAN of the field."""

    _name_formatter = {
        **EditorRowData._name_formatter,
        "vdx": "VDX",
        "vdy": "VDY",
        "vcx": "VCX",
        "vcy": "VCY",
        "van": "VAN",
        "tan": "TAN",
    }

    @property
    def description(self) -> str:
        """A brief description of the field data."""
        xs = self.format_value("x", spec=".3f")
        ys = self.format_value("y", spec=".3f")
        return f"(x, y) = ({xs}, {ys})"


class Field(EditorRowBase[FieldData, "SystemFields"]):
    """A wrapped system explorer field instance."""

    data_class_type = FieldData

    _type_name = "Field"

    _api_row_getter = "TheFields.GetField"

    _param_metadata = {
        **EditorRowBase._param_metadata,
        "x": _ParameterInfo(SystemFieldXParameter),
        "y": _ParameterInfo(SystemFieldYParameter),
        "weight": _ParameterInfo(SystemFieldWeightParameter),
        "vdx": _ParameterInfo(SystemFieldVDXParameter),
        "vdy": _ParameterInfo(SystemFieldVDYParameter),
        "vcx": _ParameterInfo(SystemFieldVCXParameter),
        "vcy": _ParameterInfo(SystemFieldVCYParameter),
        "van": _ParameterInfo(SystemFieldVANParameter),
        "tan": _ParameterInfo(SystemFieldTANParameter),
    }

    @property
    def _special_str(self) -> str:
        return " (INACTIVE)" if not self.is_active else super()._special_str

    @property
    def comment(self) -> str:
        """Comment label given to the field."""
        return str(self.TheField.Comment)

    @comment.setter
    def comment(self, value: str):
        self.TheField.Comment = str(value)

    @property
    def is_active(self) -> bool:
        """Whether the field is currently enabled."""
        return bool(self.TheField.IsActive)

    @property
    def vdx(self) -> SystemFieldVDXParameter:
        """Value of vignetting factor VDX."""
        return self._vdx

    @vdx.setter
    def vdx(self, value: float):
        self._vdx.value = value

    @property
    def vdy(self) -> SystemFieldVDYParameter:
        """Value of vignetting factor VDY."""
        return self._vdy

    @vdy.setter
    def vdy(self, value: float):
        self._vdy.value = value

    @property
    def vcx(self) -> SystemFieldVCXParameter:
        """Value of vignetting factor VCX."""
        return self._vcx

    @vcx.setter
    def vcx(self, value: float):
        self._vcx.value = value

    @property
    def vcy(self) -> SystemFieldVCYParameter:
        """Value of vignetting factor VCY."""
        return self._vcy

    @vcy.setter
    def vcy(self, value: float):
        self._vcy.value = value

    @property
    def van(self) -> SystemFieldVANParameter:
        """Value of vignetting factor VAN."""
        return self._van

    @van.setter
    def van(self, value: float):
        self._van.value = value

    @property
    def tan(self) -> SystemFieldTANParameter:
        """Value of vignetting factor TAN."""
        return self._tan

    @tan.setter
    def tan(self, value: float):
        self._tan.value = value

    @property
    def weight(self) -> SystemFieldWeightParameter:
        """Weight value associated with the field."""
        return self._weight

    @weight.setter
    def weight(self, value: float):
        self._weight.value = value

    @property
    def x(self) -> SystemFieldXParameter:
        """The x-value of the field."""
        return self._x

    @x.setter
    def x(self, value: ConvertableToRealScalarQuantityTy):
        self._x.value = value

    @property
    def y(self) -> SystemFieldYParameter:
        """The y-value of the field."""
        return self._y

    @y.setter
    def y(self, value: ConvertableToRealScalarQuantityTy):
        self._y.value = value

    @property
    @raise_if_disconnected
    def TheField(self):
        """The underlying field object.

        Type: ``ZOSAPI.SystemData.IField``
        """
        return self.TheRow

    def enable(self):
        """Enable this field."""
        self.TheField.ignore = False

    def ignore(self):
        """Ignore this field."""
        self.TheField.Ignore = True


class SystemFields(PrintableBase):
    """A wrapper around the system explorer field data."""

    __reserved_field_names = ("all", "diff_lim")

    def __init__(self, TheFields, owner: "SeqSystemData"):
        """Initialize the system fields wrapper."""
        self.__TheFields = TheFields
        self.__owner = weakref.ref(owner)

        self._fields: list[Field] = []
        self._refresh_container()

    def __getitem__(self, key: str | int) -> Field:
        """Access a field by its number, or aliased name.

        Parameters
        ----------
        key : str | int
            The field number (1-indexed), or the field alias name.

        Returns
        -------
        field : :class:`.Field`
            The field object corresponding to ``key``.

        Raises
        ------
        KeyError
            If ``key`` is not a valid field number or alias name.
        TypeError
            If ``key`` is not a string or integer.
        """
        if isinstance(key, str):
            try:
                return next(f for f in self if f.name == key)
            except StopIteration:
                raise KeyError()

        try:
            key = int(key)
        except ValueError:
            raise TypeError(f"Expected key to be of type str | int, but got: {type(key)}")

        return self._fields[self._check_index(key)]

    def __delitem__(self, key: Field | str | int):
        """Remove a field from the system data."""
        self.remove(key)

    def __iter__(self) -> Iterator[Field]:
        """Get an iterator for the field list."""
        return iter(self._fields)

    def __reversed__(self):
        """Get a reverse iterator for the field list."""
        return reversed(self._fields)

    def __len__(self) -> int:
        """Get the number of fields."""
        return len(self._fields)

    def __str__(self) -> str:
        """Make a string representation of all the field data."""
        s = f"""Field data, {self.num} fields
    Field Type    : {self.field_type.name}
    Normalization : {self.norm.name}\n\n"""
        return s + "\n\n".join(indent(str(field)) for field in self)

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        return tuple(f.name for f in self)

    @classproperty
    def reserved_aliases(cls) -> tuple[str, ...]:
        """Reserved names for fields, these cannot be used as custom aliases."""
        return cls.__reserved_field_names

    @property
    def field_type(self) -> FieldType:
        """Get and set the field type definition used by all fields."""
        return FieldType(int(self.TheFields.GetFieldType()))

    @field_type.setter
    def field_type(self, value: FieldType | str):
        from .. import _SESSION

        if isinstance(value, str):
            value = FieldType[value]

        # TODO (sjr) Do I need to also use TheFields.ConvertToFieldType here?
        self.TheFields.SetFieldType(_SESSION.ZOSAPI.SystemData.FieldType(value.value))

    @property
    def maximum_mag(self) -> Field:
        """Get the field object with the maximum field magnitude."""
        return max(self, key=lambda f: f.x.value.m * f.x.value.m + f.y.value.m * f.y.value.m)

    @property
    def minimum_mag(self) -> Field:
        """Get the field object with the minimum field magnitude."""
        return min(self, key=lambda f: f.x.value.m * f.x.value.m + f.y.value.m * f.y.value.m)

    @property
    def maximum_x(self) -> Field:
        """Get the field object with the maximum field x-value."""
        return max(self, key=lambda f: f.x.value.m)

    @property
    def minimum_x(self) -> Field:
        """Get the field object with the minimum field x-value."""
        return min(self, key=lambda f: f.x.value.m)

    @property
    def maximum_y(self) -> Field:
        """Get the field object with the maximum field y-value."""
        return max(self, key=lambda f: f.y.value.m)

    @property
    def minimum_y(self) -> Field:
        """Get the field object with the minimum field y-value."""
        return min(self, key=lambda f: f.y.value.m)

    @property
    def norm(self) -> FieldNormType:
        """Get and set the field normalization type used by all fields."""
        return FieldNormType(int(self.TheFields.Normalization))

    @norm.setter
    def norm(self, value: FieldNormType | str):
        from .. import _SESSION

        if isinstance(value, str):
            value = FieldNormType[value]

        # TODO (sjr) Do I need to also use TheFields.ConvertToFieldType here?
        self.TheFields.Normalization = _SESSION.ZOSAPI.SystemData.FieldNormalizationType(value.value)

    @property
    def num(self) -> int:
        """Get the number of fields currently defined in the system."""
        return len(self)

    @property
    def units(self) -> PlainUnit:
        """The units of the fields."""
        match self.field_type:
            case FieldType.Angle | FieldType.TheodoliteAngle:
                return Unit("degrees")
            case FieldType.ObjectHeight | FieldType.ParaxialImageHeight | FieldType.RealImageHeight:
                return get_owning_opsys(self).lens_units

    @property
    @raise_if_owner_destroyed("system data", "field data")
    def owner(self) -> "SeqSystemData":
        """The :class:`.SeqSystemData` instance which owns these field data."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    @raise_if_disconnected
    def TheFields(self):
        """A reference to the underlying ``IFields`` object.

        Type: ``ZOSAPI.SystemData.IFields``
        """
        return self.__TheFields

    def _check_index(self, index: int):
        if index < 1 or index > self.num:
            raise ValueError(f"Field number {index} is not in range [1, {self.num}]")

        return index - 1

    def _clear_container(self):
        for field in self._fields:
            field._invalidate()
        self._fields.clear()
        logtrace(logger, "Cleared internal fields list.")

    def _refresh_container(self):
        self._clear_container()

        Fields = self.TheFields
        with temp_action_system_status_log_verbosity("Off"):
            for i in range(Fields.NumberOfFields):
                Fld = Fields.GetField(i + 1)
                if Fld is None:
                    raise RuntimeError(f"Could not retrieve Field number: {i + 1}")

                self._append_field(Field(Fld, self))

        try:
            get_owning_opsys(self)._auto_check_status("StructuralChanges")
        except AttributeError:
            pass

    def _append_field(self, field: Field, key: str | None = None):
        from .. import _SESSION

        self._fields.append(field)
        if not _SESSION.attempting_connection and logger.isEnabledFor(_TRACE_LOG_LEVEL):
            logtrace(logger, "Appended field (%s) to internal list (size: %d)", field.description, len(self))
        if key:
            field.name = key

        try:
            get_owning_opsys(self)._auto_check_status("StructuralChanges")
        except AttributeError:
            pass
        return field

    def _insert_field(self, field: Field, key: str | None = None):
        index = self._check_index(field.number)
        for fld in self._fields[index:]:  # increment subsequent field row handles
            fld._reset_row_handle(off=1)
        self._fields.insert(index, field)
        if logger.isEnabledFor(_TRACE_LOG_LEVEL):
            logtrace(
                logger,
                "Inserted field (%s) at index %d of internal list (size: %d)",
                field.description,
                index,
                len(self),
            )
        if key:
            field.name = key

        try:
            get_owning_opsys(self)._auto_check_status("StructuralChanges")
        except AttributeError:
            pass
        return field

    def _remove_field(self, number: int, data: FieldData):
        index = self._check_index(number)
        for field in self._fields[(index + 1) :]:  # decrement subsequent field row handles
            field._reset_row_handle(off=-1)
        self._fields[index]._invalidate()
        del self._fields[index]
        if logger.isEnabledFor(_TRACE_LOG_LEVEL):
            logtrace(
                logger,
                "Deleted field (%s) at index %d, from internal list (size: %d)",
                data.description,
                index,
                len(self),
            )

        try:
            get_owning_opsys(self)._auto_check_status("StructuralChanges")
        except AttributeError:
            pass
        return data

    def append(
        self,
        x: ConvertableToRealScalarQuantityTy,
        y: ConvertableToRealScalarQuantityTy,
        weight: float = 1.0,
        vdx: float = 0.0,
        vdy: float = 0.0,
        vcx: float = 0.0,
        vcy: float = 0.0,
        van: float = 0.0,
        tan: float = 0.0,
        key: str | None = None,
    ) -> Field:
        """Append a new field to the system data.

        Parameters
        ----------
        x : :class:`pint.Quantity` | float | int | str
            The field x-value.

            If a value is specified without units, it is assumed to be in :attr:`.SystemFields.units`.

        y : :class:`pint.Quantity` | float | int | str
            The field y-value.

            If a value is specified without units, it is assumed to be in :attr:`.SystemFields.units`.

        weight : float
            Optional weight.

            Default: 1.0

        vdx, vdy, vcx, vcy, van, tan : float
            Optional vignetting factors.

            Default: 0.0 for each

        key : str | None
            Optional alias / key to assign to the field.

            Default: None

        Returns
        -------
        field : :class:`.Field`
            The field which was added.
        """
        x = float(to_quantity(x, self.units).m)
        y = float(to_quantity(y, self.units).m)

        opsys = get_owning_opsys(self)
        TheField = self.TheFields.AddField(x, y, weight)
        if TheField is None:
            raise RuntimeError(
                f"Could not add another field to system '{opsys.name}', "
                f"maximum supported number ({self.num}) reached."
            )

        logtrace(logger, "Added Field object to system '%s'", opsys.name)
        field = Field(TheField, self)
        field.vdx = vdx
        field.vdy = vdy
        field.vcx = vcx
        field.vcy = vcy
        field.van = van
        field.tan = tan
        field = self._append_field(field, key=key)
        logger.info("Added a new field to system '%s'; field info: %s", opsys.name, field.description)

        return field

    def asarray(self, units: str | PlainUnit | None = None, exclude_inactive: bool = False) -> StructArrayTy:
        """Make a structured array of all field values with their weights and vignetting factors.

        Parameters
        ----------
        units : str | pint.Unit | None
            Units to convert field values to.

            Default: None, such that no conversion is performed.

        exclude_inactive: bool
            Whether to exclude any entries for inactive fields.

            Default: False

        Returns
        -------
        arr : :class:`numpy.ndarray`
            A structured array with columns labelled with their respective field properties.
        """
        if not units:
            units = self.units

        n_active = sum(field.is_active for field in self) if exclude_inactive else self.num
        data = np.zeros(
            n_active,
            dtype=np.dtype(
                [
                    ("x", float),
                    ("y", float),
                    ("weight", float),
                    ("vdx", float),
                    ("vdy", float),
                    ("vcx", float),
                    ("vcy", float),
                    ("van", float),
                    ("tan", float),
                ]
            ),
        )
        for name in data.dtype.names:  # pyright: ignore[reportOptionalIterable]
            arr = data[name]
            for i, field in enumerate(self):
                v = getattr(field, name)
                if name == "x" or name == "y":
                    v = v.value.to(units).m
                else:
                    v = float(v)
                arr[i] = v

        return data

    def clear_vignetting(self):
        """Clear all vignetting factors for each field."""
        self.TheFields.ClearVignetting()

    def find(self, predicate: Callable[[Field], bool]) -> Field | None:
        """Find the first field for which the unary ``predicate`` returns true.

        This is functionally equivalent to:

        .. code:: python

            fields = opsys.system_data.fields
            field = next((fld for fld in fields if predicate(fld)), None)

        Parameters
        ----------
        predicate : Callable[[:class:`.Field`], bool]
            A unary predicate, taking a single :class:`.Field` instance and returning
            a bool value.

        Returns
        -------
        field : :class:`.Field` | None
            The field object, or ``None`` if ``predicate`` was false for all fields.
        """
        if not callable(predicate):
            raise TypeError("The predicate must be a unary function taking Field and returning bool")

        return next(filter(predicate, self), None)

    def get(self, key: str | int | Callable[[Field], bool]) -> Field | None:
        """Get a field by its alias, number, or by a unary predicate.

        This is an alternative to using the ``[]`` operator, where (like a dict) this method
        returns ``None`` if ``key`` is invalid rather than raising an exception.

        Parameters
        ----------
        key : str | int | Callable[[:class:`.Field`], bool]
            The alias name, field number, or a unary predicate. If the latter is used, the
            function call is equivalent to :meth:`.SystemFields.find`.

        Returns
        -------
        field : :class:`.Field` | None
            The field object, or ``None`` if ``key`` was invalid.
        """
        if callable(key):
            return self.find(key)
        try:
            return self[key]
        except:
            return None

    def insert(
        self,
        index: int,
        x: ConvertableToRealScalarQuantityTy,
        y: ConvertableToRealScalarQuantityTy,
        weight: float = 1.0,
        vdx: float = 0.0,
        vdy: float = 0.0,
        vcx: float = 0.0,
        vcy: float = 0.0,
        van: float = 0.0,
        tan: float = 0.0,
        key: str | None = None,
    ) -> Field:
        """Insert a new field to the system data at the specified ``index``.

        Parameters
        ----------
        index : int
            Position at which to insert the new field (1-based index).

        x : :class:`pint.Quantity` | float | int | str
            The field x-value.

            If a value is specified without units, it is assumed to be in :attr:`.SystemFields.units`.

        y : :class:`pint.Quantity` | float | int | str
            The field y-value.

            If a value is specified without units, it is assumed to be in :attr:`.SystemFields.units`.

        weight : float
            Optional weight.

            Default: 1.0

        vdx, vdy, vcx, vcy, van, tan : float
            Optional vignetting factors.

            Default: 0.0 for each

        key : str | None
            Optional alias / key to assign to the field.

            Default: None

        Returns
        -------
        field : :class:`.Field`
            The field which was added.
        """
        self._check_index(index)

        x = float(to_quantity(x, self.units).m)
        y = float(to_quantity(y, self.units).m)

        opsys = get_owning_opsys(self)
        TheField = self.TheFields.InsertFieldAt(index)
        if TheField is None:
            raise RuntimeError(f"Failed to insert field at index {index} of system '{opsys.name}'")

        logtrace(
            logger,
            "Inserted Field object at index %d of system '%s'",
            index,
            opsys.name,
        )
        field = Field(TheField, self)
        field.x = x
        field.y = y
        field.weight = weight
        field.vdx = vdx
        field.vdy = vdy
        field.vcx = vcx
        field.vcy = vcy
        field.van = van
        field.tan = tan
        field = self._insert_field(field, key=key)
        logger.info(
            "Inserted a new field at index %d of system '%s'; field info: %s",
            index,
            opsys.name,
            field.description,
        )

        return field

    def make_equal_area(self, num: int, maximum: ConvertableToRealScalarQuantityTy) -> bool:
        """Replace the existing system fields with new fields spread over an equal area.

        Parameters
        ----------
        num : int
            The number of fields to create.

        maximum : :class:`pint.Quantity` | float | int | str
            The maximum field value.

            If a value is specified without units, it is assumed to be in :attr:`.SystemFields.units`.

        Returns
        -------
        success : bool
            True if the fields were successfully replaced, False otherwise.
        """
        if num < 1:
            raise ValueError("num argument must be a positive integer")

        max_quantity = float(to_quantity(maximum, self.units).m)
        success = bool(self.TheFields.MakeEqualAreaFields(num, max_quantity))
        if success:
            opsys = get_owning_opsys(self)
            self._refresh_container()
            logger.info(
                "Any previous Field references have been invalidated for system '%s'",
                opsys.name,
            )
            logger.info(
                "New fields in system '%s':\n\n%s",
                opsys.name,
                "\n\n".join(str(fld) for fld in self),
            )

        return success

    def remove(self, field: Field | str | int) -> FieldData:
        """Remove a field from the system data.

        Parameters
        ----------
        field : :class:`.Field` | str | int
            The field, field name, or number of the field, to remove.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

        Returns
        -------
        data : :class:`.FieldData`
            A copy of the data associated with the removed field.
        """
        if self.num == 1:
            raise RuntimeError("Only one field is present, it cannot be removed!")

        if isinstance(field, Field):
            field = field.number
        else:
            field = self[field].number

        index = self._check_index(field)
        data = self._fields[index].getdata()

        opsys = get_owning_opsys(self)
        if not self.TheFields.RemoveField(field):
            raise RuntimeError(f"Failed to remove field number {field} from system '{opsys.name}'")

        logger.info("Removed field number %d (%s) from system '%s'", field, data.description, opsys.name)
        return self._remove_field(field, data)

    def set_auto_vignetting(self):
        """Automatically set vignetting factors for each field."""
        self.TheFields.SetVignetting()
