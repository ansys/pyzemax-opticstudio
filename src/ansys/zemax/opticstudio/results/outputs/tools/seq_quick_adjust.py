"""Result classes for Sequential Quick Adjust tool executions."""

from ....enums.tools import ToolType
from ....utilities._type_aliases import RealQuantityTy
from ....utilities.data import derived_frozen_dataclass
from ..base import BaseExecMetadata
from .generic import ToolOutput


@derived_frozen_dataclass
class SeqQuickAdjustExecMetadata(BaseExecMetadata):
    """Sequential quick adjust execution metadata."""

    parameter: str
    criterion: str
    initial_value: RealQuantityTy
    final_value: RealQuantityTy


class SeqQuickAdjustOutput(ToolOutput):
    """Results from the execution of :meth:`.SeqQuickAdjustTool.run`."""

    def __init__(self, metadata: SeqQuickAdjustExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(ToolType.QuickAdjust, metadata, *args, **kwargs)

    @property
    def metadata(self) -> SeqQuickAdjustExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Sequential Quick Adjust Execution"

    def delta_parameter(self) -> RealQuantityTy:
        """Get the change in the adjusted parameter due to quick adjust.

        Returns
        -------
        delta : Quantity
            The change in the adjusted parameter.
        """
        return self.metadata.final_value - self.metadata.initial_value
