"""System field data classes."""

from collections.abc import Callable
import logging
import numbers
import warnings
import weakref

import numpy as np

from ..enums.fields import FieldNormType, FieldType
from ..utilities.com import raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.misc import PrintableBase, get_key
from ..utilities.refs import get_owning_opsys

logger = logging.getLogger(__name__)


# TODO (sjr) Need to implement the SolveType stuff for X, Y properties of this class. Will do this when
#            more generally implementing solve wrappers for parameters.
class Field(PrintableBase):
    """A wrapped system explorer field instance."""

    def __init__(self, TheField, owner):
        """Construct from underlying `IField` object."""
        self.__TheField = TheField
        self.__owner = weakref.ref(owner)

    def __str__(self) -> str:
        """Make a string representation of the field data."""
        special = "" if self.is_active else ", INACTIVE"

        return f"""Field {self.number}{special}:
    X      : {self.x}
    Y      : {self.y}
    Weight : {self.weight}
    VDX    : {self.vdx}
    VDY    : {self.vdy}
    VCX    : {self.vcx}
    VCY    : {self.vcy}
    VAN    : {self.van}
    TAN    : {self.tan}"""

    @property
    def comment(self) -> str:
        """Comment label given to the field."""
        return str(self.TheField.Comment)

    @comment.setter
    def comment(self, value: str):
        self.TheField.Comment = str(value)

    @property
    def is_active(self) -> bool:
        """Whether the wavelength is currently enabled."""
        return bool(self.TheField.IsActive)

    @property
    def name(self) -> str:
        """Name of the field object."""
        return (
            get_key(self.owner._aliases, lambda fld: fld is self or fld.number == self.number)
            or f"F{self.number}"
        )

    @property
    def number(self) -> int:
        """Number of the field in the system explorer."""
        return int(self.TheField.FieldNumber)

    @property
    @raise_if_owner_destroyed("system field data", "field")
    def owner(self):
        """The :class:`.SystemFields` instance which owns this field."""
        return self.__owner()

    @property
    def vdx(self) -> float:
        """Value of vignetting factor VDX."""
        return float(self.TheField.VDX)

    @vdx.setter
    def vdx(self, value: float):
        self.TheField.VDX = float(value)

    @property
    def vdy(self) -> float:
        """Value of vignetting factor VDY."""
        return float(self.TheField.VDY)

    @vdy.setter
    def vdy(self, value: float):
        self.TheField.VDY = float(value)

    @property
    def vcx(self) -> float:
        """Value of vignetting factor VCX."""
        return float(self.TheField.VCX)

    @vcx.setter
    def vcx(self, value: float):
        self.TheField.VCX = float(value)

    @property
    def vcy(self) -> float:
        """Value of vignetting factor VCY."""
        return float(self.TheField.VCY)

    @vcy.setter
    def vcy(self, value: float):
        self.TheField.VCY = float(value)

    @property
    def van(self) -> float:
        """Value of vignetting factor VAN."""
        return float(self.TheField.VAN)

    @van.setter
    def van(self, value: float):
        self.TheField.VAN = float(value)

    @property
    def tan(self) -> float:
        """Value of vignetting factor TAN."""
        return float(self.TheField.TAN)

    @tan.setter
    def tan(self, value: float):
        self.TheField.TAN = float(value)

    @property
    def weight(self) -> float:
        """Weight value associated with the field."""
        return float(self.TheField.Weight)

    @weight.setter
    def weight(self, value: float):
        self.TheField.Weight = float(value)

    @property
    def x(self) -> float:
        """The x-value of the field."""
        return float(self.TheField.X)

    @x.setter
    def x(self, value: float):
        self.TheField.X = float(value)

    @property
    def y(self) -> float:
        """The x-value of the field."""
        return float(self.TheField.Y)

    @y.setter
    def y(self, value: float):
        self.TheField.Y = float(value)

    @property
    @raise_if_disconnected
    def TheField(self):
        """The underlying field object.

        Type: ``ZOSAPI.SystemData.IField``
        """
        return self.__TheField

    def enable(self):
        """Enable this field."""
        self.TheField.ignore = False

    def ignore(self):
        """Ignore this field."""
        self.TheField.Ignore = True


class SystemFields(PrintableBase):
    """A wrapper around the system explorer field data."""

    def __init__(self, TheFields, owner):
        """Construct the system fields wrapper."""
        self.__TheFields = TheFields
        self._aliases: dict[str, Field] = {}

        self.__owner = weakref.ref(owner)

    def __getitem__(self, key: str | int) -> Field:
        """Access a field by its number, or aliased name."""
        if isinstance(key, str):
            return self._aliases[key]

        try:
            key = int(key)
        except ValueError:
            raise TypeError(f"Expected key to be of type str | int, but got: {type(key)}")

        if key < 1 or key > self.num:
            raise ValueError(f"Index {key} is not in field range [1, {self.num}]")

        return Field(self.TheFields.GetField(key), self)

    def __iter__(self):
        """Enable iterable support via a generator over all fields."""
        for i in range(1, self.num + 1):
            yield self[i]

    def __len__(self) -> int:
        """Get the number of fields."""
        return self.num

    def __str__(self):
        """Make a string representation of all the field data."""
        s = f"""Field data, {self.num} fields
Field Type    : {self.field_type.name}
Normalization : {self.norm.name}"""
        for field in self:
            s += "\n\n"
            # Check if this field has an alias name...
            if alias := get_key(self._aliases, lambda f: f.number == field.number):
                # ... and prepend it in ["<alias>"] format if so
                s += f'["{alias}"] '
            s += str(field)
        return s

    def _ipython_key_completions_(self):
        return self._aliases.keys()

    @property
    def aliases(self):
        """Get a dict mapping field aliases to their :class:`.Field` objects."""
        return self._aliases.copy()

    @property
    def field_type(self) -> FieldType:
        """Get and set the field type definition used by all fields."""
        return FieldType(int(self.TheFields.GetFieldType()))

    @field_type.setter
    def field_type(self, value: FieldType | str):
        from .. import _SESSION

        if isinstance(value, str):
            value = getattr(FieldType, value)

        # TODO (sjr) Do I need to also use TheFields.ConvertToFieldType here?
        self.TheFields.SetFieldType(_SESSION.ZOSAPI.SystemData.FieldType(value.value))

    @property
    def maximum_mag(self) -> Field:
        """Get the field object with the maximum field magnitude."""
        return max(self, key=lambda f: f.x * f.x + f.y * f.y)

    @property
    def minimum_mag(self) -> Field:
        """Get the wavelength object with the minimum field magnitude."""
        return min(self, key=lambda f: f.x * f.x + f.y * f.y)

    @property
    def maximum_x(self) -> Field:
        """Get the field object with the maximum field x-value."""
        return max(self, key=lambda f: f.x)

    @property
    def minimum_x(self) -> Field:
        """Get the wavelength object with the minimum field x-value."""
        return min(self, key=lambda f: f.x)

    @property
    def maximum_y(self) -> Field:
        """Get the field object with the maximum field y-value."""
        return max(self, key=lambda f: f.y)

    @property
    def minimum_y(self) -> Field:
        """Get the wavelength object with the minimum field y-value."""
        return min(self, key=lambda f: f.y)

    @property
    def norm(self) -> FieldNormType:
        """Get and set the field normalization type used by all fields."""
        return FieldNormType(int(self.TheFields.Normalization))

    @norm.setter
    def norm(self, value: FieldNormType | str):
        from .. import _SESSION

        if isinstance(value, str):
            value = getattr(FieldNormType, value)

        # TODO (sjr) Do I need to also use TheFields.ConvertToFieldType here?
        self.TheFields.Normalization = _SESSION.ZOSAPI.SystemData.FieldNormalizationType(
            value.value
        )

    @property
    def num(self) -> int:
        """Get the number of fields currently defined in the system."""
        return int(self.TheFields.NumberOfFields)

    @property
    @raise_if_owner_destroyed("system data", "field data")
    def owner(self):
        """The :class:`.SeqSystemData` instance which owns these field data."""
        return self.__owner()

    @property
    @raise_if_disconnected
    def TheFields(self):
        """A reference to the underlying `IFields` object.

        Type: ``ZOSAPI.SystemData.IFields``
        """
        return self.__TheFields

    def add(
        self,
        x: float,
        y: float,
        weight: float = 1.0,
        vdx: float = 0.0,
        vdy: float = 0.0,
        vcx: float = 0.0,
        vcy: float = 0.0,
        van: float = 0.0,
        tan: float = 0.0,
        key: str = None,
    ) -> Field:
        """Append a new field to the system data.

        Parameters
        ----------
        x : float
            The field x-value.

        y : float
            The field y-value.

        weight : float, optional
            Optional weight.

        key : str, optional
            Optional alias / key to assign to the field.

        Returns
        -------
        field : :class:`.Field`
            The field which was added.
        """
        if TheField := self.TheFields.AddField(x, y, weight):
            field = Field(TheField, self)
            field.vdx = vdx
            field.vdy = vdy
            field.vcx = vcx
            field.vcy = vcy
            field.van = van
            field.tan = tan
            if key:
                self.alias(key, field)

            logger.info(
                "Added a new field to system '%s'. Field info: %s",
                get_owning_opsys(self).name,
                field,
            )
            return field

        raise RuntimeError(
            f"Could not add another field to system '{get_owning_opsys(self).name}', "
            f"maximum supported number ({self.num}) reached."
        )

    def alias(self, key: str, field: Field | int):
        """Set an alias / key for the specified field.

        This method enables convenient access to any field via a dict-like
        interface to this class.

        Parameters
        ----------
        key : str
            Alias name to use as a key for looking up the field.

        field : :class:`.Field` | int
            The field, or number of the field, to associate with the key.
        """
        if key.casefold() == "all":
            raise ValueError(f"Cannot use reserved name '{key}' for field aliases")

        if isinstance(field, numbers.Integral):
            if field < 1 or field > self.num:
                raise ValueError(f"Field number {field} is not in range [1, {self.num}]")

            field = self[field]

        if fld := self._aliases.get(key):
            warnings.warn(
                f"Key '{key}' currently aliases field number {fld.number}, "
                f"replacing this with field number {field.number}."
            )

        logger.info(
            "Field number %d can now be aliased with: '%s' in data of system '%s'",
            field.number,
            key,
            get_owning_opsys(self).name,
        )
        self._aliases[key] = field

    def asarray(self, exclude_inactive: bool = False, include_vign_fac: bool = True):
        """Make an array of all field values with their weights and possible vignetting factors.

        The shape of the returned array will be ``(len(fields), m)`` where ``fields`` is this
        object, and ``m`` is 9 if `include_vign_fac` is true or 3 otherwise. Correspondingly, the
        first column contains all the field x-values, the second all the field y-values, whilst the
        third column consists of the associated weights. If `include_vign_fac` is true, then the
        4th-10th columns contain the vignetting factors in the following order: vdx, vdy, vcx, vcy, van, tan.

        Parameters
        ----------
        exclude_inactive: bool, optional; default = False
            Whether to exclude any entries for inactive fields. If this is set to True, then the
            shape of the returned array will be ``(len(fields) - n, m)`` where ``n`` is the
            number of inactive fields.

        Returns
        -------
        arr : :class:`numpy.ndarray`
            An array of shape ``(len(fields), m)`` holding the field values for each field defined in the system.
        """
        n_active = sum(field.is_active for field in self) if exclude_inactive else self.num
        n_cols = 9 if include_vign_fac else 3  # (x,y,weight) + possible (vdx,vdy,vcy,vcy,van,tan)
        arr = np.zeros((n_active, n_cols))
        offset = 0
        for i, f in enumerate(self):
            if exclude_inactive and not f.is_active:
                offset += 1
                continue

            if include_vign_fac:
                arr[i - offset] = f.x, f.y, f.weight, f.vdx, f.vdy, f.vcx, f.vcy, f.van, f.tan
            else:
                arr[i - offset] = f.x, f.y, f.weight

        return arr

    def clear_aliases(self):
        """Remove all field aliases."""
        self._aliases.clear()

    def clear_vignetting(self):
        """Clear all vignetting factors for each field."""
        self.TheFields.ClearVignetting()

    def find(self, predicate: Callable[[Field], bool]) -> Field | None:
        """Find the first field for which the unary `predicate` returns true.

        This is functionally equivalent to:

        .. code:: python

            fields = opsys.system_data.fields
            field = next((fld for fld in fields if predicate(fld)), None)

        Parameters
        ----------
        predicate : Callable[[Field], bool]
            A unary predicate, taking a single :class:`.Field` instance and returning
            a bool value.

        Returns
        -------
        field : :class:`.Field`
            The field object, or ``None`` if `predicate` was false for all fields.
        """
        if not callable(predicate):
            raise TypeError(
                "The predicate must be a unary function taking Field and returning bool"
            )

        return next(filter(predicate, self), None)

    def get(self, key: str | int | Callable[[Field], bool]) -> Field | None:
        """Get a field by its alias, number, or by a unary predicate.

        This is an alternative to using the ``[]`` operator, where (like a dict) this method
        will return ``None`` if `key` is invalid rather than raising an exception.

        Parameters
        ----------
        key : str | int | Callable[[Field], bool]
            The alias name, field number, or a unary predicate. If the latter is used, the
            function call will be equivalent to :meth:`.SystemFields.find`.

        Returns
        -------
        field : :class:`.Field`
            The field object, or ``None`` if `key` was invalid.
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
        x: float,
        y: float,
        weight: float = 1.0,
        vdx: float = 0.0,
        vdy: float = 0.0,
        vcx: float = 0.0,
        vcy: float = 0.0,
        van: float = 0.0,
        tan: float = 0.0,
        key: str = None,
    ) -> Field:
        """Insert a new field to the system data at the specified `index`.

        Parameters
        ----------
        index : int
            Position at which to insert the new field.

        x : float
            The field x-value.

        y : float
            The field y-value.

        weight : float, optional
            Optional weight.

        key : str, optional
            Optional alias / key to assign to the field.

        Returns
        -------
        field : :class:`.Field`
            The field which was added.
        """
        if index < 1 or index > self.num:
            raise ValueError(f"Index {index} is not in field range [1, {self.num}]")

        if TheField := self.TheFields.InsertField(index):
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
            if key:
                self.alias(key, field)

            logger.info(
                "Inserted a new field to system '%s' at index %d. Field info: %s",
                get_owning_opsys(self).name,
                index,
                field,
            )
            return field

        raise RuntimeError("Could not add another field, maximum supported numbed reached.")

    def make_equal_area(self, num: int, maximum: float) -> bool:
        """Replace the existing system fields with new fields spread over an equal area."""
        if num < 1:
            raise ValueError("num argument must be a positive integer")

        self._aliases.clear()
        return bool(self.TheFields.MakeEqualAreaFields(num, maximum))

    def remove(self, field: Field | int) -> tuple[float, float, float]:
        """Remove a field from the system data.

        Parameters
        ----------
        field : :class:`.Field` | int
            The field, or number of the field, to remove.

        Returns
        -------
        data : tuple[float, float, float]
            The x, y, and weight values of the removed field.
        """
        if self.num < 2:
            raise RuntimeError("Only one field is present, it cannot be removed!")

        if isinstance(field, Field):
            field = field.number

        if field < 1 or field > self.num:
            raise ValueError(f"Field number {field} is not in range [1, {self.num}]")

        for k, _ in filter(lambda x: x[1].number == field, self._aliases.items()):
            self._aliases.pop(k)

        fld = self[field]
        x, y, weight = fld.x, fld.y, fld.weight
        self.TheFields.RemoveField(field)
        return x, y, weight

    def set_auto_vignetting(self):
        """Automatically set vignetting factors for each field."""
        self.TheFields.SetVignetting()
