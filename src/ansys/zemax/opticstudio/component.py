"""Base objects for components of an optical system."""

import abc
from contextlib import contextmanager
from dataclasses import dataclass
import importlib
import logging
from typing import TYPE_CHECKING, Any, Callable, ClassVar, Union

import numpy as np

from ._typing import TypeVar
from .editor_row_base import EditorRowBase, EditorRowData
from .env import logtrace
from .parameter.base import Parameter, _ParameterInfo
from .utilities._type_aliases import DoubleArrayQuantityTy, DoubleArrayTy, RealValueOrQuantityTy
from .utilities.net import get_zosapi_symbol, raise_if_disconnected
from .utilities.strings import indent, quoted

if TYPE_CHECKING:
    from .opsys import NscSystem, SeqSystem

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ComponentData(EditorRowData, abc.ABC):
    """Abstract dataclass for Surface and NSC Object data."""

    _value_formatter = {
        **EditorRowData._value_formatter,
        "material": lambda v: quoted(v) if v and v.casefold() != "none" else None,
    }

    # Mapping of data class field names to split column info for tabulation. The value type
    # should be either a tuple of (parameter name, header string) tuples, or a callable which
    # takes the field value and returns such a tuple.
    _split_field_table_columns: ClassVar[
        dict[str, tuple[tuple[str, str], ...] | Callable[[Any], tuple[tuple[str, str], ...]]]
    ] = {}


T_CompData = TypeVar("T_CompData", bound=ComponentData, covariant=True, default=ComponentData)


class Component(EditorRowBase[T_CompData, Union["SeqSystem", "NscSystem"]], abc.ABC):
    """Abstract base type for Surface and NSC Objects."""

    data_class_type = ComponentData

    _api_data_name: ClassVar[str]

    _param_metadata: ClassVar[dict[str, _ParameterInfo]] = {}
    _disabled_params: ClassVar[tuple[str, ...]] = tuple()

    def __init__(self, Row, opsys):
        """Construct the component."""
        super().__init__(Row, opsys)

        self._dynamic_param_metadata: dict[str, _ParameterInfo] = {}
        self._init_params()

    def __str__(self):
        """Make a string representation of the component, containing associated component data."""
        R, p = self.global_transform
        return (
            super().__str__()
            + "\n\n"
            + indent(f"Global Position : {p:~P}")
            + "\n"
            + indent(f"Global Rotation : {R.tolist()}")
        )

    def _on_add(self):
        """Hook called after the component is added to the system."""
        pass

    def _on_type_change(self):
        """Hook called after the component type is changed."""
        self.opsys._auto_check_status("StructuralChanges")

    def _init_params(self):
        # TODO (sjr) Wrap this in something like with self.__cached_data_handle(), so
        #            that TheData returns a temporarily cached value instead of needing
        #            to retrieve this handle for each parameter. Do same in _reset below.
        for name, info in self._param_metadata.items():
            setattr(
                self,
                f"_{name}",
                info.ptype(
                    owner=self,
                    cell=info.cell,
                    cell_func_args=info.cell_func_args,
                    converter=info.converter,
                    validator=info.validator,
                    enabled=name not in self._disabled_params,
                    **info.kwargs,
                ),
            )

        old_dynamic_param_names = set(self._dynamic_param_metadata.keys())
        self._reset_dynamic_param_metadata()
        for name in old_dynamic_param_names:
            if hasattr(self, f"_{name}") and name not in self._param_metadata:
                delattr(self, f"_{name}")
        for name, info in self._dynamic_param_metadata.items():
            setattr(
                self,
                f"_{name}",
                info.ptype(
                    owner=self,
                    cell=info.cell,
                    cell_func_args=info.cell_func_args,
                    converter=info.converter,
                    validator=info.validator,
                    enabled=name not in self._disabled_params,
                    **info.kwargs,
                ),
            )

    def _reset_dynamic_param_metadata(self):
        self._dynamic_param_metadata = {}

    def _reset_param_handles(self):
        for name in self._param_metadata.keys():
            param: Parameter = getattr(self, name)
            param._reset_cell_handle()
            logtrace(logger, "Updated %s '%s' %s parameter cell handle", self.type_name, self.name, name)

        for name in self._dynamic_param_metadata.keys():
            param: Parameter = getattr(self, name)
            param._reset_cell_handle()
            logtrace(logger, "Updated %s '%s' %s dynamic parameter cell handle", self.type_name, self.name, name)

    def _reset_row_handle(self, off: int):
        super()._reset_row_handle(off)
        self._reset_param_handles()

    @property
    def comment(self):
        """Comment label given to the component."""
        return str(self.TheRow.Comment)  # pyright: ignore[reportAttributeAccessIssue]

    @comment.setter
    def comment(self, value: str):
        self.TheRow.Comment = str(value)  # pyright: ignore[reportAttributeAccessIssue]

    @property
    def global_position(self) -> DoubleArrayQuantityTy:
        """The global coordinates at which the vertex of this component lies."""
        return self.global_transform[1]

    @property
    def global_rotation(self) -> DoubleArrayTy:
        """The global rotation matrix of this component."""
        return self.global_transform[0]

    @property
    def global_transform(self) -> tuple[DoubleArrayTy, DoubleArrayQuantityTy]:
        """The global rotation matrix and coordinates of this component."""
        return self.opsys.construct_global_matrix(self.number)

    @property
    def id_number(self) -> int:
        """Integer ID value for the component."""
        return int(getattr(self.TheRow, f"{self._attr_name}Id"))

    @property
    def opsys(self) -> Union["SeqSystem", "NscSystem"]:
        """The :class:`.OpticalSystem` which owns this component."""
        return self.owner  # pyright: ignore[reportReturnType]

    @property
    @raise_if_disconnected
    def TheData(self):
        """The underlying component data object."""
        DataSym = get_zosapi_symbol(f"Editors.{self._api_editor_name}.{self._api_data_name}")
        return DataSym(getattr(self.TheRow, f"{self._attr_name}Data"))

    def get_params(self) -> tuple[Parameter, ...]:
        """Get a tuple containing all the :class:`.Parameter` objects owned by this component.

        Returns
        -------
        params : tuple[:class:`.Parameter`]
            All the :class:`.Parameter` instances associated with this component.
        """
        # fmt: off
        return (
            tuple(getattr(self, f"_{name}") for name in self._param_metadata.keys()) +
            tuple(getattr(self, f"_{name}") for name in self._dynamic_param_metadata.keys())
        )
        # fmt: on

    def get_params_dict(self) -> dict[str, Parameter]:
        """Get a dictionary containing all the :class:`.Parameter` objects owned by this component.

        Returns
        -------
        params : dict[str, :class:`.Parameter`]
            All the :class:`.Parameter` instances associated with this component, keyed by their names.
        """
        # fmt: off
        return {
            **{name: getattr(self, f"_{name}") for name in self._param_metadata.keys()},
            **{name: getattr(self, f"_{name}") for name in self._dynamic_param_metadata.keys()},
        }
        # fmt: on

    def get_refractive_index(self) -> dict[str, float]:
        """Extract refractive index data for the component.

        Returns
        -------
        data : dict[str, float]
            Refractive index values of the component for each system wavelength name.
        """
        System = importlib.import_module("System")

        opsys = self.opsys
        N = len(opsys.system_data.wavelengths)
        data = np.zeros(N, dtype=np.float64)

        data_NET = System.Array[System.Double](data)
        count = getattr(opsys, self._api_editor_name).GetIndex(self.number, N, data_NET)
        if count != N:
            logger.warning(
                "Only %d index data entries were successfully read; expected %d "
                "reads as this is the number of defined system wavelengths",
                count,
                N,
            )

        data = np.array(data_NET)
        return {wave.name: float(nr) for wave, nr in zip(opsys.system_data.wavelengths, data)}

    @contextmanager
    def temp_params(self):
        """Use temporary parameter values within a context-managed scope.

        Any changes to :class:`.Parameter` values, associated with this component, inside the
        context block will be reversed (to their initial values) on exit from the scope.
        """
        initial_param_values: dict[Parameter, RealValueOrQuantityTy | str] = {}
        try:
            for p in self.get_params():
                initial_param_values[p] = p.value

            yield
        finally:
            for p, v in initial_param_values.items():
                # Setting the value may force lens update, so only reset
                # the parameters which were actually changed
                if p.is_enabled and p.value != v:
                    logger.debug("Resetting parameter %s original value %s", p, v)
                    p.value = v

    def _skip_getdata_member(self, name: str):
        return name in self._disabled_params or name.endswith("curv")

    def _skip_setdata_member(self, name: str):
        return name in self._disabled_params
