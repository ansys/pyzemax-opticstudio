"""Base output object and associated logic."""

import logging

logger = logging.getLogger(__name__)


class Output:
    """Base class for storing any kind of results."""

    def __init__(self, key: str = None, label: str = None):
        """Construct the output."""
        if key is None and label:
            key = label
        elif label is None and key:
            label = key

        self.__key = key
        self.__label = label

    @property
    def description(self) -> str:
        """A brief description of what the output represents."""
        return ""

    @property
    def key(self) -> str | None:
        """The key that was given to the output object on creation."""
        return self.__key

    @property
    def label(self) -> str | None:
        """The label that was given to the output object on creation."""
        return self.__label

    def plot(self, fig=None, title: str | bool = None, **kwargs):
        """Plot the results.

        .. warning::

            Calling this method will only issue a warning, stating that no plotting functionality
            has been defined for the output, if the method has not been overridden in a sub-class.
        """
        logger.warning(
            "Output class %s has no plotting functionality defined.", type(self).__name__
        )
