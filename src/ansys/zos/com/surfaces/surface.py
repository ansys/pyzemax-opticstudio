"""Base surface type and associated logic."""

import abc
from dataclasses import dataclass, fields
import math
import warnings

from ..enums import SurfaceType
from ..utilities.misc import classproperty


# TODO (sjr) Should consider making attributes frozen? That might make it easier when changing the
#            fields to Parameter objects.
@dataclass
class SurfaceData(abc.ABC):
    """Data common to all sequential surfaces."""

    chip_zone: float = 0.0
    clear_sdia: float = 0.0
    coating: str = ""
    comment: str = ""
    conic: float = 0.0
    material: str = ""
    mech_sdia: float = 0.0
    radius: float = math.inf
    tce: float = 0.0
    thickness: float = 0.0

    _surf_type = SurfaceType.Standard

    def __str__(self) -> str:
        """Make a string representation of the surface data."""
        return f"""{self.surf_type.name}
    Comment     : {self.comment}
    Radius      : {self.radius}
    Thickness   : {self.thickness}
    Material    : {self.material}
    Coating     : {self.coating}
    Clear SDIA  : {self.clear_sdia}
    Mech  SDIA  : {self.mech_sdia}
    Conic       : {self.conic}
    TCE         : {self.tce}"""

    @classproperty
    def surf_type(cls) -> SurfaceType:
        """Retrieve the :class:`.SurfaceType` literal."""
        return cls._surf_type


class Surface(abc.ABC):
    """Abstract base type for a sequential mode surface."""

    data_class_type = SurfaceData

    def __init__(self, LDERow):
        """Construct the surface from the underlying ``ILDERow`` object."""
        self.__LDERow = LDERow

    # TODO (sjr) Add any other necessary property wrappers, see ILDERow for reference. In particular, need
    #            wrappers for all the <>Data properties now (e.g., ApertureData, TiltDecenterData, ...)

    # TODO (sjr) Need to figure out how to neatly implement changing the surface type

    # TODO (sjr) Will probably end up changing some of these properties to return a Parameter
    #            instance. This would be a new class which encapsulates the value, units, and
    #            solve type of the property.

    def __str__(self):
        """Make a string representation of the surface, containing associated surface data."""
        special = ""
        if self.is_object:
            special = ", OBJECT"
        elif self.is_stop:
            special = ", STOP"
        elif self.is_image:
            special = ", IMAGE"

        return f"Surface {self.number}{special}: {str(self.getdata())}"

    @property
    def chip_zone(self):
        """Chip zone value."""
        return float(self.LDERow.ChipZone)

    @chip_zone.setter
    def chip_zone(self, value: float):
        self.LDERow.ChipZone = float(value)

    @property
    def clear_sdia(self):
        """Clear semi-diameter of the surface."""
        return float(self.LDERow.SemiDiameter)

    @clear_sdia.setter
    def clear_sdia(self, value: float):
        self.LDERow.SemiDiameter = float(value)

    # TODO (sjr) Coating, and material, should probably be some specialized Parameter types with
    #            pre-filled available lists of options, rather than being an arbitrary string

    @property
    def coating(self):
        """Coating applied to the surface."""
        return str(self.LDERow.Comment)

    @coating.setter
    def coating(self, value: str):
        self.LDERow.Coating = str(value)

    @property
    def comment(self):
        """Comment label given to the surface."""
        return str(self.LDERow.Comment)

    @comment.setter
    def comment(self, value: str):
        self.LDERow.Comment = str(value)

    @property
    def conic(self):
        """Conic constant value."""
        return float(self.LDERow.Conic)

    @conic.setter
    def conic(self, value: float):
        self.LDERow.Conic = float(value)

    @property
    def has_coating(self):
        """Whether a coating has been applied to the surface."""
        return self.coating != ""

    @property
    def has_material(self):
        """Whether a material has been applied to the surface."""
        return self.material != ""

    @property
    def is_flat(self):
        """Whether the surface is flat (i.e., has infinite-valued :attr:`.Surface.radius`)."""
        return math.isinf(self.radius)

    @property
    def is_ignored(self):
        """Whether the surface is currently being ignored."""
        return bool(self.LDERow.TypeData.IgnoreSurface)

    @property
    def is_image(self):
        """Whether this is the image surface."""
        return bool(self.LDERow.IsImage)

    @property
    def is_object(self):
        """Whether this is the object surface."""
        return bool(self.LDERow.IsObject)

    @property
    def is_stop(self):
        """Whether this is the stop surface."""
        return bool(self.LDERow.IsStop)

    @property
    def material(self):
        """Material applied to the surface."""
        return str(self.LDERow.Material)

    @material.setter
    def material(self, value: str):
        self.LDERow.Material = str(value)

    @property
    def mech_sdia(self):
        """Mechanical semi-diameter of the surface."""
        return float(self.LDERow.MechanicalSemiDiameter)

    @mech_sdia.setter
    def mech_sdia(self, value: float):
        self.LDERow.MechanicalSemiDiameter = float(value)

    @property
    def number(self):
        """Number of the surface in the underlying Lens Data Editor."""
        return int(self.LDERow.SurfaceNumber)

    @property
    def radius(self):
        """Radius of curvature of the surface."""
        return float(self.LDERow.Radius)

    @radius.setter
    def radius(self, value: float):
        self.LDERow.Radius = float(value)

    @property
    def surf_id(self):
        """Integer ID value."""
        return int(self.LDERow.SurfaceId)

    @property
    def surf_type(self) -> SurfaceType:
        """The :class:`.SurfaceType` literal corresponding to this surface."""
        return self.data_class_type.surf_type

    @property
    def tce(self):
        """TCE value."""
        return float(self.LDERow.TCE)

    @tce.setter
    def tce(self, value: float):
        self.LDERow.TCE = float(value)

    @property
    def thickness(self):
        """Thickness of the surface."""
        return float(self.LDERow.Thickness)

    @thickness.setter
    def thickness(self, value: float):
        self.LDERow.Thickness = float(value)

    @property
    def LDERow(self):
        """The underlying LDE row object.

        Type: ``ZOSAPI.Editors.LDE.ILDERow``
        """
        return self.__LDERow

    def flatten(self):
        """Flatten the surface, setting the :attr:`.Surface.radius` to infinite."""
        self.radius = math.inf

    def ignore(self):
        """Ignore this surface."""
        self.LDERow.TypeData.IgnoreSurface = True

    def make_mirror(self):
        """Set the surface material to mirror."""
        self.material = "MIRROR"

    def set_as_stop(self):
        """Set this surface to be the stop surface."""
        if self.is_stop:
            warnings.warn("This surface is already the stop surface.")
        else:
            if not self.LDERow.TypeData.CanBeStop:
                raise RuntimeError(f"Surface number {self.number} cannot be the stop surface!")

            self.LDERow.IsStop = True

    def getdata(self) -> SurfaceData:
        """Get a copy of the data associated with the surface.

        Returns
        -------
        data : :class:`.SurfaceData`
            The derived surface data object specific to this surface type.
        """
        data = self.data_class_type()
        for field in fields(data):
            setattr(data, field.name, getattr(self, field.name))
        return data

    def setdata(self, data: SurfaceData = None, **kwargs):
        """Assign values to multiple properties in one call.

        Parameters
        ----------
        data : :class:`.SurfaceData`
            The derived surface data object specific to this surface type.

        kwargs : Keyword Arguments
            Arguments corresponding to parameters of the surface.

        Returns
        -------
        surface : :class:`.Surface`
            This surface object (`self`).
        """
        if data is not None:
            for field in fields(data):
                if field.name in kwargs:
                    warnings.warn(
                        f"{field.name} given in both 'data' and 'kwargs', the entry of the "
                        "former will be overridden by the entry in the latter."
                    )
                setattr(self, field.name, getattr(data, field.name))

        for arg, value in kwargs.items():
            setattr(self, arg, value)

        return self
