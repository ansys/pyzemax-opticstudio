"""Non-sequential optical system wrapper class and associated logic."""


from ..sysdata import NscSystemData
from ..utilities.com import raise_if_disconnected
from .base import OpticalSystem


# TODO (sjr) This is just barebones atm, obviously lots to do here but will wait until SeqSystem is
#            mostly done as will likely have a better idea of how NscSystem can be implemented then.
class NscSystem(OpticalSystem):
    """A non-sequential optical system."""

    def __init__(self, TheSystem):
        """Construct the non-sequential optical system."""
        super().__init__(TheSystem)

        self.__sysdata = NscSystemData(self.TheSystem.SystemData, self)

    def __len__(self) -> int:
        """Get the number of NSC objects in the system."""
        return self.num_objects

    @property
    def analyses(self):
        """An interface to open and run non-sequential analyses on the optical system."""
        from ..analyses import NscSystemAnalyses

        return NscSystemAnalyses(self)

    @property
    def num_objects(self):
        """Number of NSC objects in the system."""
        return int(self.NCE.NumberOfObjects)

    @property
    def system_data(self) -> NscSystemData:
        """Get the wrapped system explorer data."""
        return self.__sysdata

    @property
    def tools(self):
        """An interface to open and run non-sequential tools on the optical system."""
        from ..tools import NscSystemTools

        return NscSystemTools(self)

    @property
    @raise_if_disconnected
    def NCE(self):
        """The underlying Non-Sequential Component Editor object.

        Type: ``ZOSAPI.Editors.NCE.INonSeqEditor``
        """
        return self.TheSystem.NCE
