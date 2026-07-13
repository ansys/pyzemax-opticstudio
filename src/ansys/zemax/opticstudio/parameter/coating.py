# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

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
