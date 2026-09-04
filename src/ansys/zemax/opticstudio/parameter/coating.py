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

"""Coating parameter classes."""

from ..enums.logs import ActionSystemStatusLogVerbosity
from ..enums.parameters import ParameterCategory
from ..utilities.net import raise_if_disconnected
from ..utilities.strings import suggest_matches
from .base import StringParameter


class CoatingParameter(StringParameter):
    """A coating type parameter."""

    _name = "Coating"

    _category = ParameterCategory.Coating

    _static_cell_proxy_name = "TheCoatingData"
    _static_cell_proxy_attr = "Coating"

    _value_severity = ActionSystemStatusLogVerbosity.MajorValueChanges

    def __bool__(self) -> bool:
        """Check if a coating has been applied."""
        return self.is_enabled and bool(self.value) and self.value != "None"

    # TODO (sjr) Add support for the layer multipliers + offsets. That stuff could
    #            be quite tricky to wrap up neatly, so will leave to a later date.

    @property
    @raise_if_disconnected
    def TheCoatingData(self):
        """The underlying surface coating data object.

        Type: ``ZOSAPI.Editors.LDE.ILDECoatingData``
        """
        return self.owner.TheRow.CoatingData  # pyright: ignore[reportAttributeAccessIssue]

    def _default_validator(self, name: str, value: str) -> str:  # pyright: ignore[reportIncompatibleMethodOverride]
        if not value:
            return "None"

        value = str(value)
        available = self.get_available()
        if value not in available:
            msg = f"'{value}' is invalid for parameter {name}."
            if close_matches := suggest_matches(value, available):
                msg += " " + close_matches
            msg += "\n\nAvailable coatings are: " + ", ".join(available)
            raise ValueError(msg)

        return value

    def clear(self):
        """Remove the coating."""
        self.value = ""

    def get_available(self) -> tuple[str, ...]:
        """Get all the available coating name options that can be chosen.

        Returns
        -------
        coatings : tuple[str, ...]
            The names of all available coatings.
        """
        return tuple(self.TheCoatingData.GetAvailableCoatings())
