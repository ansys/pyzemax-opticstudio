"""Result classes for Sequential Quick Focus tool executions."""

from ....enums.tools import ToolType
from ....utilities._type_aliases import RealQuantityTy
from ....utilities.data import derived_frozen_dataclass
from ..base import BaseExecMetadata
from .generic import ToolOutput


@derived_frozen_dataclass
class SeqQuickFocusExecMetadata(BaseExecMetadata):
    """Sequential quick focus execution metadata."""

    criterion: str
    use_centroid: bool
    initial_back_thickness: RealQuantityTy
    final_back_thickness: RealQuantityTy

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "criterion": "Criterion",
        "use_centroid": "Used Centroid",
        "initial_back_thickness": "Initial Back Thickness",
        "final_back_thickness": "Final Back Thickness",
    }


class SeqQuickFocusOutput(ToolOutput):
    """Results from the execution of :meth:`.SeqQuickFocus.run`."""

    def __init__(self, metadata: SeqQuickFocusExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(ToolType.QuickFocus, metadata, *args, **kwargs)

    @property
    def metadata(self) -> SeqQuickFocusExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Sequential Quick Focus Execution"

    def delta_back_thickness(self) -> RealQuantityTy:
        """Get the change in back surface thickness due to quick focus.

        Returns
        -------
        delta : Quantity
            The change in back surface thickness.
        """
        return self.metadata.final_back_thickness - self.metadata.initial_back_thickness
