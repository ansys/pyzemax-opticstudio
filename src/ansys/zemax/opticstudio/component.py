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

"""Base objects for components of an optical system."""

import abc
from dataclasses import dataclass
import importlib
import logging
from typing import TYPE_CHECKING, Any, Callable, ClassVar, Optional, Union

import numpy as np

from ._typing import TypeVar
from .editor_row_base import EditorRowBase, EditorRowData
from .utilities._type_aliases import DoubleArrayQuantityTy, DoubleArrayTy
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

    _api_data_name: ClassVar[Optional[str]] = None

    def __str__(self) -> str:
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
        """Perform necessary operations after the component is added to the system."""
        pass

    def _on_type_change(self):
        """Perform necessary operations after the component type is changed."""
        self.opsys._auto_check_status("StructuralChanges")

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
        api_data_name = self._api_data_name
        if not api_data_name:
            from .enums.nscobjects import NscObjectType

            # Note: workaround for PolygonObject which has a different API data name format. This
            # can be removed once a dedicated wrapper for PolygonObject is implemented.
            if self.data_type == NscObjectType.PolygonObject:
                api_data_name = f"IObjectPolygon"
            else:
                api_data_name = f"I{self._attr_name}{self.data_type.name}"
        DataSym = get_zosapi_symbol(f"Editors.{self._api_editor_name}.{api_data_name}")
        return DataSym(getattr(self.TheRow, f"{self._attr_name}Data"))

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
