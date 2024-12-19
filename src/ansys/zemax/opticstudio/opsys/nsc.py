"""Non-sequential optical system wrapper class and associated logic."""

from collections.abc import Callable
import logging
import numbers
from typing import Iterator
import warnings

from ..enums import NscObjectType
from ..nsc_objects import NscObject, NscObjectData
from ..nsc_objects.sources import SourceObject
from ..nsc_objects.tools import wrap_nsc_object
from ..sysdata import NscSystemData
from ..utilities.com import raise_if_disconnected
from ..utilities.misc import get_key
from .base import OpticalSystem

logger = logging.getLogger(__name__)


_ADD_REMOVE_WARNING_MSG = (
    "There are currently known limitations when adding / inserting / removing objects "
    "via PyZemax. You may find that NscObject objects which you previously cached will not "
    "be updated correctly, and aliases may point to a different NscObject than the one "
    "which was previously set. This warning will be removed once these issues are resolved."
)


class NscSystem(OpticalSystem):
    """A non-sequential optical system.

    NSC objects can be accessed via dict-like lookup, specifying either an integer (for NSC object
    number) or a string (for an alias to the NSC object).The alias string for a surface can be set
    via this class, using :meth:`.NscSystem.alias_object`.

    This class supports iteration via generator expressions, such that looping over an instance of this
    class will yield each NSC object in-turn (in the order in which they are defined in the underlying
    NCE). This then allows complex filtering and other related Pythonic patterns. For example, you could
    use comprehensions to, e.g., get all the sources of the system:

    .. code:: python

        opsys: zmx.typing.NscSystem = zos.primary_system

        # Get a list of all the sources defined in the system
        sources = [obj for obj in opsys if obj.is_source]

        # If you wanted a list of the sources sorted in order of descending number of analysis rays:
        sources = sorted((obj for obj in opsys if obj.is_source), key=lambda obj: -obj.num_analysis_rays)
    """

    def __init__(self, TheSystem):
        """Construct the non-sequential optical system."""
        super().__init__(TheSystem)
        self._aliases: dict[str, NscObject] = {}

        self.__sysdata = NscSystemData(self.TheSystem.SystemData, self)

    def __getitem__(self, key: str | int) -> NscObject:
        """Access a NSC object by its NCE number, aliased name, or comment."""
        if isinstance(key, str):
            if sk := self._aliases.get(key):
                return sk

            try:
                return next(filter(lambda obj: obj.comment == key, self))
            except StopIteration:
                raise KeyError(
                    f"Could not find any NSC object with alias / comment '{key}' in system '{self.name}'"
                )

        try:
            key = int(key)
        except ValueError:
            raise TypeError(f"Expected key to be of type str | int, but got: {type(key)}")

        if key < 1 or key > self.num_objects:
            raise ValueError(f"Index {key} is not in object range [1, {self.num_objects}]")

        NCERow = self.NCE.GetObjectAt(key)
        if NCERow is None:
            raise RuntimeError(f"Could not retrieve NCE Row number: {key}")

        return wrap_nsc_object(NCERow, self)

    def __delitem__(self, key: str | int):
        """Remove an object from the system by its NCE number, aliased name, or comment."""
        self.remove_object(self[key])

    def __iter__(self):
        """Enable iterable support via a generator over all objects."""
        for i in range(self.num_objects):
            yield self[i + 1]

    def __reversed__(self):
        """Enable iterable support via a generator over all objects in reverse order."""
        for i in range(self.num_objects - 1, -1, -1):
            yield self[i + 1]

    def __len__(self) -> int:
        """Get the number of NSC objects in the system."""
        return self.num_objects

    def __str__(self) -> str:
        """Make a string representation of all objects in the system, in NCE order."""
        s = super().__str__()
        for obj in self:
            s += "\n\n"
            # Check if this object has an alias name...
            if alias := get_key(self._aliases, lambda o: o.number == obj.number):
                # ... and prepend it in ["<alias>"] format if so
                s += f'["{alias}"]'
            s += str(obj)
        return s

    def _ipython_key_completions_(self):
        return self._aliases.keys()

    @property
    def analyses(self):
        """An interface to open and run non-sequential analyses on the optical system."""
        from ..analyses import NscSystemAnalyses

        return NscSystemAnalyses(self)

    @property
    def num_objects(self):
        """Number of NSC objects in the system."""
        return int(self.NCE.NumberOfObjects)

    @property
    def system_data(self) -> NscSystemData:
        """Get the wrapped system explorer data."""
        return self.__sysdata

    @property
    def tools(self):
        """An interface to open and run non-sequential tools on the optical system."""
        from ..tools import NscSystemTools

        return NscSystemTools(self)

    @property
    @raise_if_disconnected
    def NCE(self):
        """The underlying Non-Sequential Component Editor object.

        Type: ``ZOSAPI.Editors.NCE.INonSeqEditor``
        """
        return self.TheSystem.NCE

    @staticmethod
    def _change_NCERow_type(NCERow, obj_type: NscObjectType):
        if obj_type.value != int(NCERow.Type):
            prev_type = NscObjectType(int(NCERow.Type))
            NCERow.ChangeType(NCERow.GetObjectTypeSettings(type(NCERow.Type)(obj_type.value)))
            logger.trace(
                "Changed NCERow number %d from %s -> %s",
                prev_type.name,
                obj_type.name,
            )

    def add_object(
        self,
        obj_type: NscObjectType | str = None,
        data: NscObjectData = None,
        key: str = None,
        **kwargs,
    ):
        """Append a new NSC object at the end of the optical system.

        If neither `obj_type` nor `data` are specified, then the object type of the added
        NSC object will default to a :class:`.NullObject`.

        Parameters
        ----------
        obj_type : :class:`.NscObjectType` | str
            Optional type of object to add. Use this alongside the relevant `kwargs` to
            add a specific object type.

        data : :class:`.NscObjectData`
            Optional object specific data. Specifying this will change the added object
            type to correspond to the type associated with the object data. This is an
            alternative to giving `obj_type` and `kwargs`.

        key : str, optional
            Optional alias / key to assign to the object.

        kwargs : Keyword Arguments
            Keyword arguments to use alongside the specified `obj_type` for setting
            object specific data for the added object.

        Returns
        -------
        obj : :class:`.NscObject`
            The object which was added.

        Raises
        ------
        ex_v : ValueError
            If both `obj_type` and `data` are given as not-None arguments.

        ex_r : RuntimeError
            If the object could not be added via the underlying ZOS-API.
        """
        if obj_type and data:
            raise ValueError("Cannot specify both 'obj_type' and 'data'!")

        if obj_type:
            if isinstance(obj_type, str):
                obj_type = getattr(NscObjectType, obj_type)
        else:
            obj_type = data.obj_type if data else NscObjectType.NullObject

        NCERow = self.NCE.AddObject()
        if NCERow is None:
            raise RuntimeError(f"Failed to add {obj_type.name} surface to system '{self.name}'")

        logger.warning(_ADD_REMOVE_WARNING_MSG)

        logger.trace("Added NCERow object to system '%s'", self.name)
        self._change_NCERow_type(NCERow, obj_type)

        obj = wrap_nsc_object(NCERow, self).setdata(data, **kwargs)
        logger.info("Added a new %s object at the end of system '%s'", obj_type.name, self.name)
        if key:
            self.alias_object(key, obj)

        return obj

    def alias_object(self, key: str, obj: NscObject | int):
        """Set an alias / key for the specified NSC object.

        This method enables convenient access to any object via a dict-like
        interface to this class.

        Parameters
        ----------
        key : str
            Alias name to use as a key for looking up the object in the future.

        obj : :class:`.NscObject` | int
            The object, or number of the object, to associate with the key.

        Raises
        ------
        ex_v : ValueError
            If `key` is one of the reserved object names.

            If `object` is a number which is not in the expected range.

        Examples
        --------
        Alias the first object with non-zero tilt angles:

        .. code:: python

            opsys.alias(
                "first_tilted",
                opsys.find(lambda obj: obj.tx != 0 or obj.ty != 0 or obj.tz != 0)
            )
            # can now access this object with:
            ft_obj = opsys["first_tilted"]
            # or
            ft_obj = opsys.get("first_tilted")
        """
        if isinstance(obj, numbers.Integral):
            if obj < 1 or obj > self.num_objects:
                raise ValueError(f"Object number {obj} is not in range [1, {self.num_objects}]")

            obj = self[obj]

        if nsc_obj := self._aliases.get(key):
            warnings.warn(
                f"Key '{key}' currently aliases object number {nsc_obj.number}, "
                f"replacing this with object number {obj.number}."
            )

        self._aliases[key] = obj
        logger.info(
            "Object number %d can now be aliased with: '%s' in system '%s'",
            obj.number,
            key,
            self.name,
        )

    def clear_aliases(self):
        """Remove all object aliases."""
        self._aliases.clear()

    def filter_detectors(self):
        """Retrieve an iterator yielding all NSC objects in the system which are detectors.

        Returns
        -------
        detectors : Iterator[:class:`.DetectorObject`]
            An iterator yielding detector objects.
        """
        return filter(lambda obj: obj.is_detector, self)

    def filter_sources(self) -> Iterator[SourceObject]:
        """Retrieve an iterator yielding all NSC objects in the system which are sources.

        Returns
        -------
        sources : Iterator[:class:`.SourceObject`]
            An iterator yielding source objects.
        """
        return filter(lambda obj: obj.is_source, self)

    def find(self, predicate: Callable[[NscObject], bool]) -> NscObject | None:
        """Find the first NSC object for which the unary `predicate` returns true.

        This is functionally equivalent to:

        .. code:: python

            opsys = zos.primary_system
            obj = next((obj for obj in opsys if predicate(obj)), None)

        Parameters
        ----------
        predicate : Callable[[Surface], bool]
            A unary predicate, taking a single :class:`.NscObject` instance and returning
            a bool value.

        Returns
        -------
        obj : :class:`.NscObject`
            The object, or ``None`` if `predicate` was false for all objects.

        Raises
        ------
        ex_t : TypeError
            If the given `predicate` is not a callable object.

        Examples
        --------
        Get the first object which is not Null:

        .. code:: python

            first_non_null = opsys.find(lambda obj: obj.obj_type != zmx.NscObjectType.NullObject)
        """
        if not callable(predicate):
            raise TypeError(
                "The predicate must be a unary function taking NscObject and returning bool"
            )

        return next(filter(predicate, self), None)

    def get(self, key: str | int | Callable[[NscObject], bool]) -> NscObject | None:
        """Get an object by its alias, number, comment, or by a unary predicate.

        This is an alternative to using the ``[]`` operator, where (like a dict) this method
        will return ``None`` if `key` is invalid rather than raising an exception.

        Parameters
        ----------
        key : str | int | Callable[[NscObject], bool]
            The alias name, object number, object comment, or a unary predicate. If the latter
            is used, the function call will be equivalent to :meth:`.NscSystem.find`.

        Returns
        -------
        obj : :class:`.NscObject`
            The NSC object, or ``None`` if `key` was invalid.
        """
        if callable(key):
            return self.find(key)
        try:
            return self[key]
        except:
            return None

    def insert_object(
        self,
        index: int,
        obj_type: NscObjectType | str = None,
        data: NscObjectData = None,
        key: str = None,
        **kwargs,
    ):
        """Insert a new NSC object at the specified index of the optical system.

        If neither `obj_type` nor `data` are specified, then the object type of the inserted
        object will default to a :class:`.NullObject`.

        Parameters
        ----------
        index : int
            Object number at which to insert the new object.

        obj_type : :class:`.NscObjectType` | str
            Optional type of object to add. Use this alongside the relevant `kwargs` to
            add a specific object.

        data : :class:`.NscObjectData`
            Optional object specific data. Specifying this will change the inserted object
            type to correspond to the type associated with the object data.

        key : str, optional
            Optional alias / key to assign to the object.

        kwargs : Keyword Arguments
            Keyword arguments to use alongside the specified `obj_type` for setting
            object specific data for the added object.

        Returns
        -------
        object : :class:`.NscObject`
            The object which was inserted.

        Raises
        ------
        ex_v : ValueError
            If `obj` is a number which is not in the expected range.

            If both `obj_type` and `data` are given as not-None arguments.

        ex_r : RuntimeError
            If the object could not be inserted via the underlying ZOS-API.
        """
        if index < 1 or index > self.num_objects:
            raise ValueError(f"Index {index} is not in object range [1, {self.num_objects}]")

        if obj_type and data:
            raise ValueError("Cannot specify both 'obj_type' and 'data'!")

        if obj_type:
            if isinstance(obj_type, str):
                obj_type = getattr(NscObjectType, obj_type)
        else:
            obj_type = data.obj_type if data else NscObjectType.NullObject

        NCERow = self.NCE.InsertNewObjectAt(index)
        if NCERow is None:
            raise RuntimeError(
                f"Failed to insert {obj_type.name} object at index {index} of system '{self.name}'"
            )

        logger.warning(_ADD_REMOVE_WARNING_MSG)

        logger.trace(
            "Inserted a new %s object at index %d of system '%s'", obj_type.name, index, self.name
        )
        self._change_NCERow_type(NCERow, obj_type)

        obj = wrap_nsc_object(NCERow, self).setdata(data, **kwargs)
        logger.info(
            "Inserted a new %s object at index %d of system '%s'", obj_type.name, index, self.name
        )
        if key:
            self.alias_object(key, obj)

        return obj

    def remove_object(self, obj: NscObject | int) -> NscObjectData:
        """Remove a NSC object from the system.

        .. hint::

            You can also use the ``del`` statement on the system to remove an object. For
            example:

            .. code:: python

                del opsys[5]
                # is equivalent to
                opsys.remove_object(5)

                del opsys["rear"]
                # is equivalent to
                opsys.remove_object(opsys["rear"])

        Parameters
        ----------
        obj : :class:`.NscObject` | int
            The object, or number of the object, to remove.

        Returns
        -------
        data : :class:`.NscObjectData`
            The data associated with the removed object.

        Raises
        ------
        ex_v : ValueError
            If `obj` is a number which is not in the expected range.

        ex_r : RuntimeError
            If the object could not be removed via the underlying ZOS-API.
        """
        if isinstance(obj, NscObject):
            obj = obj.number

        if obj < 1 or obj > self.num_objects:
            raise ValueError(f"Object number {obj} is not in object range [1, {self.num_objects}]")

        while k := get_key(self._aliases, lambda o: o.number == obj):
            self._aliases.pop(k)

        data = self[obj].getdata()
        if not self.NCE.RemoveObjectAt(obj):
            raise RuntimeError(f"Failed to remove object number {obj} from system '{self.name}'")

        logger.warning(_ADD_REMOVE_WARNING_MSG)

        logger.info("Removed object number %d from system '%s'", obj, self.name)
        return data
