"""Coating parameter classes."""

import difflib

from ..utilities.net import raise_if_disconnected
from ..utilities.refs import get_owning_opsys
from .base import StringParameter


class CoatingParameter(StringParameter):
    """A coating type parameter."""

    _name = "Coating"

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
        return self.owner.TheRow.CoatingData

    @property
    def value(self) -> str:
        """Get and set the coating by its name.

        Setting to ``None`` or an empty string will remove the coating.
        """
        return str(self.TheCoatingData.Coating)

    @value.setter
    def value(self, value: str):  # pyright: ignore[reportIncompatibleMethodOverride]
        if not value:
            self.clear()
        else:
            available = self.get_available()
            if value not in available:
                msg = f"Coating name '{value}' is invalid."
                if close_matches := difflib.get_close_matches(value, available, n=3, cutoff=0.4):
                    msg += " Did you mean "
                    if len(close_matches) > 1:
                        msg += "any of: "
                    msg += " or ".join(f"'{match}'" for match in close_matches)
                    msg += "?"
                msg += "\n\nUse the method coating.get_available to see which coatings can be used."
                raise ValueError(msg)

            self.TheCoatingData.Coating = str(value)
            get_owning_opsys(self)._auto_check_status("MajorValueChanges")

    def clear(self):
        """Remove the coating."""
        self.TheCoatingData.Coating = ""
        get_owning_opsys(self)._auto_check_status("MajorValueChanges")

    def get_available(self) -> tuple[str]:
        """Get all the available coating name options that can be chosen.

        Returns
        -------
        coatings : tuple[str]
            The names of all available coatings.
        """
        return tuple(self.TheCoatingData.GetAvailableCoatings())
