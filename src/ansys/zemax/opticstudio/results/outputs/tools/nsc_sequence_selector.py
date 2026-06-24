"""Result classes for NSC sequence selector tool executions."""

from dataclasses import dataclass
import logging

from ....enums.tools import ToolType
from ....utilities.strings import quoted
from ..base import BaseExecMetadata
from .generic import ToolOutput

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class NscSequenceGenerationExecMetadata(BaseExecMetadata):
    """Non-sequential sequence generation execution metadata."""

    num_sequences: int
    groups: list[str]

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "num_sequences": "Number of Sequences Generated",
        "groups": "Groups Generated",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "groups": lambda groups: ", ".join(quoted(group) for group in groups),
    }


class NscSequenceGenerationOutput(ToolOutput[NscSequenceGenerationExecMetadata]):
    """Results from the execution of sequence generation."""

    def __init__(self, metadata: NscSequenceGenerationExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(ToolType.SequenceSelector, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "NSC Sequence Generation Execution"
