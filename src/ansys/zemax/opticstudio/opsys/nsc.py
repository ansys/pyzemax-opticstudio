"""Non-sequential optical system wrapper class and associated logic."""

import logging
import math
from typing import Callable, Iterator, Literal, Optional

import rich
from rich import box as _rich_Box
from rich.table import Table as _rich_Table
from rich.text import Text as _rich_Text

from .. import Quantity
from ..enums import NscObjectType
from ..env import logtrace
from ..nsc_objects import NscObject, NscObjectData
from ..nsc_objects.detectors import DetectorObject
from ..nsc_objects.sources import SourceObject
from ..nsc_objects.tools import get_nsc_object_class, wrap_nsc_object
from ..parameter.base import NumericParameter, Parameter
from ..sysdata import NscSystemData
from ..utilities.net import raise_if_disconnected
from .base import OpticalSystem

logger = logging.getLogger(__name__)


class NscSystem(OpticalSystem[NscObject, NscObjectData, NscSystemData]):
    """A non-sequential optical system.

    NSC objects can be accessed via dict-like lookup, specifying either an integer (for NSC object
    number) or a string (for an alias to the NSC object). The alias string for an object can be set
    via the :attr:`.Component.name` of any held NSC object.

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

    def _init_data(self):
        self._sysdata = NscSystemData(self.TheSystem.SystemData, self)
        self._refresh_all_containers()

    def _check_index(self, index: int) -> int:
        if index < 1 or index > self.num_objects:
            raise ValueError(f"Index {index} is not in object range [1, {self.num_objects}]")

        return index - 1

    def _refresh_container(self):
        super()._refresh_container()

        NCE = self.NCE
        for i in range(NCE.NumberOfObjects):
            NCERow = NCE.GetObjectAt(i + 1)
            if NCERow is None:
                raise RuntimeError(f"Could not retrieve NCE Row number: {i + 1}")

            self._append_component(wrap_nsc_object(NCERow, self))

    @property
    def analyses(self):
        """An interface to open and run non-sequential analyses on the optical system."""
        from ..analyses import NscSystemAnalyses

        return NscSystemAnalyses(self)

    @property
    def is_seq(self) -> Literal[False]:
        """Whether the system is in sequential mode."""
        return False

    @property
    def num_objects(self) -> int:
        """Number of NSC objects in the system."""
        return len(self)

    @property
    def system_data(self) -> NscSystemData:
        """Get the wrapped system explorer data."""
        return super().system_data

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
            logtrace(
                logger,
                "Changed nsc object type of NCERow number %d from %s -> %s",
                NCERow.ObjectNumber,
                prev_type.name,
                obj_type.name,
            )

    def append(
        self,
        obj_type: NscObjectType | str | None = None,
        data: NscObjectData | None = None,
        key: str | None = None,
        **kwargs,
    ) -> NscObject:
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
                obj_type = NscObjectType[obj_type]
        else:
            obj_type = data.obj_type if data else NscObjectType.NullObject
        obj_type.verify_version()

        NCERow = self.NCE.AddObject()
        if NCERow is None:
            raise RuntimeError(f"Failed to add {obj_type.name} surface to system '{self.name}'")

        logtrace(logger, "Added NCERow object to system '%s'", self.name)
        self._change_NCERow_type(NCERow, obj_type)

        obj = wrap_nsc_object(NCERow, self).setdata(data, **kwargs)  # pyright: ignore[reportArgumentType]
        logger.info("Added a new %s object at the end of system '%s'", obj_type.name, self.name)
        return self._append_component(obj, key=key)

    def filter_detectors(self) -> Iterator[DetectorObject]:
        """Retrieve an iterator yielding all NSC objects in the system which are detectors.

        Returns
        -------
        detectors : Iterator[:class:`.DetectorObject`]
            An iterator yielding detector objects.
        """
        return filter(lambda obj: obj.is_detector, self)  # pyright: ignore[reportReturnType]

    def filter_sources(self) -> Iterator[SourceObject]:
        """Retrieve an iterator yielding all NSC objects in the system which are sources.

        Returns
        -------
        sources : Iterator[:class:`.SourceObject`]
            An iterator yielding source objects.
        """
        return filter(lambda obj: obj.is_source, self)  # pyright: ignore[reportReturnType]

    def insert(
        self,
        index: int,
        obj_type: NscObjectType | str | None = None,
        data: NscObjectData | None = None,
        key: str | None = None,
        **kwargs,
    ) -> NscObject:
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
        self._check_index(index)

        if obj_type and data:
            raise ValueError("Cannot specify both 'obj_type' and 'data'!")

        if obj_type:
            if isinstance(obj_type, str):
                obj_type = NscObjectType[obj_type]
        else:
            obj_type = data.obj_type if data else NscObjectType.NullObject
        obj_type.verify_version()

        NCERow = self.NCE.InsertNewObjectAt(index)
        if NCERow is None:
            raise RuntimeError(f"Failed to insert {obj_type.name} object at index {index} of system '{self.name}'")

        logtrace(logger, "Inserted a new %s object at index %d of system '%s'", obj_type.name, index, self.name)
        self._change_NCERow_type(NCERow, obj_type)

        obj = wrap_nsc_object(NCERow, self).setdata(data, **kwargs)  # pyright: ignore[reportArgumentType]
        logger.info("Inserted a new %s object at index %d of system '%s'", obj_type.name, index, self.name)
        return self._insert_component(obj, key=key)

    def remove(self, comp: NscObject | str | int) -> NscObjectData:
        """Remove a NSC object from the system.

        .. hint::

            You can also use the ``del`` statement on the system to remove an object. For
            example:

            .. code:: python

                del opsys[5]
                # is equivalent to
                opsys.remove(5)

                del opsys["rear"]
                # is equivalent to
                opsys.remove(opsys["rear"])

        Parameters
        ----------
        obj : :class:`.NscObject` | int
            The object, object name, or number of the object, to remove.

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
        obj = comp
        if isinstance(obj, NscObject):
            obj = obj.number
        else:
            obj = self[obj].number

        index = self._check_index(obj)
        data = self._comps[index].getdata()

        if not self.NCE.RemoveObjectAt(obj):
            raise RuntimeError(f"Failed to remove object number {obj} from system '{self.name}'")

        logger.info("Removed object number %d (%s) from system '%s'", obj, data.description, self.name)
        return self._remove_component(obj, data)

    def tabulate(
        self,
        row_styler: Optional[Callable[[NscObject], str]] = None,
        show: bool = True,
        double_fmt=".5g",
        **kwargs,
    ) -> tuple[_rich_Table, dict[NscObjectType, _rich_Table]]:
        """Construct a table of the surface data.

        Parameters
        ----------
        row_styler : Callable[[:class:`.NscObject`], str], optional
            An optional function which, given an NSC object, returns a string representing
            the style to apply to the corresponding row in the table.

            Default: None

        show : bool
            Whether to display the generated table via a :func:`rich.print` call.

            Default: True

        double_fmt : str
            The format specifier for displaying floating point values in the table.

            Default: ``".5g"``

        kwargs: Keyword Arguments
            Arguments to forward to the :class:`rich.table.Table` constructor.

        Returns
        -------
        base_table : :class:`rich.table.Table`
            The base table containing common object data for all objects.

        type_tables : dict[:class:`.NscObjectType`, :class:`rich.table.Table`]
            A dictionary mapping each object type (other than Null) to its corresponding
            table containing object-type-specific data.
        """
        import matplotlib.pyplot as plt

        var_limits: dict[str, tuple[float, float]] = {}
        for obj in self:
            for pname, param in obj.get_params_dict().items():
                if not param.is_enabled or not param.is_numeric:
                    continue

                if pname not in var_limits:
                    var_limits[pname] = (float("inf"), -1 * float("inf"))

                min_val, max_val = var_limits[pname]
                val = param.value.m if isinstance(param.value, Quantity) else param.value
                if not math.isinf(val):
                    min_val = min(min_val, val)
                    max_val = max(max_val, val)
                var_limits[pname] = (min_val, max_val)

        kwargs.setdefault("box", _rich_Box.SIMPLE)
        kwargs.setdefault("leading", 1)

        lu = self.lens_units

        base_table = _rich_Table(title=f"Base object data in '{self.name}'", **kwargs)
        base_table.add_column("Number", justify="right", no_wrap=True)
        base_table.add_column("Name", justify="right", no_wrap=True)
        base_table.add_column("Type")
        base_table.add_column("Ref Object #")
        base_table.add_column("Inside Object #")
        base_table.add_column(rf"X \[{lu:~P}]")
        base_table.add_column(rf"Y \[{lu:~P}]")
        base_table.add_column(rf"Z \[{lu:~P}]")
        base_table.add_column("Tilt about X [deg]")
        base_table.add_column("Tilt about Y [deg]")
        base_table.add_column("Tilt about Z [deg]")
        base_table.add_column("Material")

        def _make_value_text(obj: NscObject, name):
            param: Parameter = getattr(obj, f"_{name}")
            if not param.is_enabled:
                return _rich_Text("-")

            val: float = param.value.m if isinstance(param.value, Quantity) else param.value
            if math.isinf(val):
                return _rich_Text("\u221e")  # infinity symbol

            style = ""
            if name in var_limits:
                min_v, max_v = var_limits[name]
                if max_v > min_v:
                    norm_v = (val - min_v) / (max_v - min_v)

                    cmap = plt.get_cmap(param.default_cmap)
                    r, g, b = cmap(norm_v, bytes=True)[:3]
                    style = f"rgb({r},{g},{b})"
            return _rich_Text(f"{val:{double_fmt}}", style=style)

        tables: dict[NscObjectType, _rich_Table] = {}
        for obj in self:
            ref_obj = obj.ref_object
            ins_obj = obj.inside_object
            base_table.add_row(
                str(obj.number),
                obj.name,
                obj.obj_type.name,
                str(ref_obj.number) if ref_obj else "-",
                str(ins_obj.number) if ins_obj else "-",
                _make_value_text(obj, "x"),
                _make_value_text(obj, "y"),
                _make_value_text(obj, "z"),
                _make_value_text(obj, "tx"),
                _make_value_text(obj, "ty"),
                _make_value_text(obj, "tz"),
                obj.material.value if obj.has_material else "",
                style=row_styler(obj) if row_styler else None,
            )

            obj_type = obj.obj_type
            if obj_type == NscObjectType.NullObject:
                continue

            try:
                get_nsc_object_class(obj_type)
            except NotImplementedError:
                logger.warning(
                    "Cannot create detailed table for object %s (type: %s) - "
                    "no wrapper class implemented for this object type yet.",
                    obj.name,
                    obj_type.name,
                )
                continue

            table = tables.get(obj_type)
            if table is None:
                table = _rich_Table(title=f"{obj_type.name} object data in '{self.name}'", **kwargs)
                table.add_column("Number", justify="right", no_wrap=True)
                table.add_column("Name", justify="right", no_wrap=True)

                for pname, param in obj.get_params_dict().items():
                    if pname in NscObject._param_metadata.keys():
                        continue

                    table.add_column(
                        f"{' '.join(param.name.split()[1:]).title()}"
                        + (rf" \[{param._get_units():~P}]" if isinstance(param, NumericParameter) else ""),
                    )
                tables[obj_type] = table

            row_values = [_rich_Text(f"{obj.number}"), _rich_Text(obj.name)]
            for pname, param in obj.get_params_dict().items():
                if pname in NscObject._param_metadata.keys():
                    continue

                row_values.append(_make_value_text(obj, pname))
            table.add_row(*row_values, style=row_styler(obj) if row_styler else None)

        if show:
            if tables:
                rich.print(*([base_table] + list(tables.values())))
            else:
                rich.print(base_table)

        return base_table, tables
