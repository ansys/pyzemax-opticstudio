"""Coating parameter classes."""

from .base import Parameter


class CoatingParameter(Parameter):
    """A coating type parameter."""

    def __init__(self, TheCell, TheCoatingData, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(TheCell, enabled)
        self.__TheCoatingData = TheCoatingData

    def __bool__(self) -> bool:
        """Check if a coating has been applied."""
        return self.is_enabled and bool(self.value) and self.value != "None"

    # TODO (sjr) Add support for the layer multipliers + offsets. That stuff could
    #            be quite tricky to wrap up neatly, so will leave to a later date.

    @property
    def TheCoatingData(self):
        """The underlying surface coating data object.

        Type: ``ZOSAPI.Editors.LDE.ILDECoatingData``
        """
        return self.__TheCoatingData

    @property
    def value(self) -> str:
        """Get and set the coating by its name.

        Setting to ``None`` or an empty string will remove the coating.
        """
        return str(self.TheCoatingData.Coating)

    @value.setter
    def value(self, value: str):
        if not self.value:
            self.clear()
        else:
            if value not in self.get_available():
                raise ValueError(
                    f"Coating name '{value}' is invalid. Use the method coating.get_available "
                    "to see which coatings can be used, where coating is this parameter object."
                )
            self.TheCoatingData.Coating = str(value)

    def clear(self):
        """Remove the coating."""
        self.TheCoatingData.Coating = ""

    def get_available(self) -> tuple[str]:
        """Get all the available coating name options that can be chosen.

        Returns
        -------
        coatings : tuple[str]
            The names of all available coatings.
        """
        return tuple(self.TheCoatingData.GetAvailableCoatings())
