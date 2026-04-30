"""Non-sequential optical system wrapper class and associated logic."""

from dataclasses import dataclass
import logging
from pathlib import Path
import tempfile
from typing import TYPE_CHECKING, Callable, Generator, Literal, Optional, Sequence, Union, cast, overload

from rich.table import Table as _rich_Table

from ..enums import NscObjectType
from ..env import logtrace, temp_action_system_status_log_verbosity, tighten_log_level
from ..nsc_objects import NscObject, NscObjectData
from ..nsc_objects._mapper import wrap_nsc_object
from ..nsc_objects.detectors import DetectorObject
from ..nsc_objects.detectors.rectangle import BaseDetectorRectangleObjectData
from ..nsc_objects.sources import SourceObject, SourceObjectData
from ..sysdata import NscSystemData
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy
from ..utilities.data import BaseFrozenData
from ..utilities.net import raise_if_disconnected
from .base import OpticalSystem

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure
    from pyvista import Plotter
    from pyvista.jupyter import JupyterBackendOptions
    from rich.console import OverflowMethod

    from ..analyses import NscSystemAnalyses
    from ..enums.nscobjects import _Ty_ProxyNscObjectTypes
    from ..nsc_objects.detectors.rectangle import (
        DetectorColorObject,
        DetectorColorObjectData,
        DetectorRectangleObject,
        DetectorRectangleObjectData,
    )
    from ..nsc_objects.nscobj import ProxyNscObject
    from ..nsc_objects.nullobj import NullObject, NullObjectData
    from ..nsc_objects.plane_geometries import (
        AnnulusObject,
        AnnulusObjectData,
        EllipseObject,
        EllipseObjectData,
        RectangleObject,
        RectangleObjectData,
        TriangleObject,
        TriangleObjectData,
    )
    from ..nsc_objects.sources.ellipse import SourceEllipseObject, SourceEllipseObjectData
    from ..nsc_objects.sources.point import SourcePointObject, SourcePointObjectData
    from ..nsc_objects.sources.volume import SourceVolumeEllipseObject, SourceVolumeEllipseObjectData
    from ..nsc_objects.standard import (
        StandardLensObject,
        StandardLensObjectData,
        StandardSurfaceObject,
        StandardSurfaceObjectData,
    )
    from ..nsc_objects.stops import (
        StopEllipticalObject,
        StopEllipticalObjectData,
        StopRectangularObject,
        StopRectangularObjectData,
    )
    from ..results.outputs.tools.tracing import StructuredMultiRayCollection, StructuredRaySegmentArray
    from ..tools import NscSystemTools

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class NscDrawRayTraceOptions(BaseFrozenData):
    """Options for the automatic ray trace visualization in :meth:`.NscSystem.draw`."""

    num_rays_per_source: int | dict[str, int] | None = None
    use_polarization: bool = False
    enable_splitting: bool = False
    enable_scattering: bool = False
    ray_filter: str | None = None


class NscSystem(OpticalSystem[NscObject, NscObjectData, NscSystemData]):
    """A non-sequential optical system.

    See :ref:`working_with_nonseq_sys` for details and examples on using this class.
    """

    def _init_data(self):
        self._sysdata = NscSystemData(self.TheSystem.SystemData, self)
        self._refresh_all_containers()

    def _check_index(self, index: int) -> int:
        if index < 1 or index > self.num_objects:
            raise ValueError(f"Index {index} is not in object range [1, {self.num_objects}]")

        return index - 1

    def _refresh_container(self):
        super()._refresh_container()

        NCE = self.NCE
        with temp_action_system_status_log_verbosity("Off"):
            for i in range(NCE.NumberOfObjects):
                NCERow = NCE.GetObjectAt(i + 1)
                if NCERow is None:
                    raise RuntimeError(f"Could not retrieve NCE Row number: {i + 1}")

                self._append_component(wrap_nsc_object(NCERow, self))
        self._auto_check_status("StructuralChanges")

    @property
    def analyses(self) -> "NscSystemAnalyses":
        """An interface to open and run non-sequential analyses on the optical system."""
        from ..analyses import NscSystemAnalyses

        return NscSystemAnalyses(self)

    @property
    def is_seq(self) -> Literal[False]:
        """Whether the system is in sequential mode."""
        return False

    @property
    def num_objects(self) -> int:
        """Number of NSC objects in the system."""
        return len(self)

    @property
    def num_sources(self) -> int:
        """Number of source objects in the system."""
        return sum(1 for obj in self if obj.is_source)

    @property
    def num_detectors(self) -> int:
        """Number of detector objects in the system."""
        return sum(1 for obj in self if obj.is_detector)

    @property
    def system_data(self) -> NscSystemData:
        """Get the wrapped system explorer data."""
        return super().system_data

    @property
    def tools(self) -> "NscSystemTools":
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

    @staticmethod
    def _change_NCERow_type(NCERow, obj_type: NscObjectType):
        if obj_type.value != int(NCERow.Type):
            prev_type = NscObjectType(int(NCERow.Type))
            NCERow.ChangeType(NCERow.GetObjectTypeSettings(type(NCERow.Type)(obj_type.value)))
            logtrace(
                logger,
                "Changed nsc object type of NCERow number %d from %s -> %s",
                NCERow.ObjectNumber,
                prev_type.name,
                obj_type.name,
            )

    # fmt: off
    # Overloads keyed on specific NscObjectType enums
    @overload
    def append(self, obj_type: Literal[NscObjectType.NullObject, "NullObject"], *, data: None = ..., key: str | None = ..., **kwargs) -> "NullObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.StandardLens, "StandardLens"], *, data: None = ..., key: str | None = ..., **kwargs) -> "StandardLensObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.StandardSurface, "StandardSurface"], *, data: None = ..., key: str | None = ..., **kwargs) -> "StandardSurfaceObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.StopElliptical, "StopElliptical"], *, data: None = ..., key: str | None = ..., **kwargs) -> "StopEllipticalObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.StopRectangular, "StopRectangular"], *, data: None = ..., key: str | None = ..., **kwargs) -> "StopRectangularObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceEllipse, "SourceEllipse"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceEllipseObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourcePoint, "SourcePoint"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourcePointObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceVolumeElliptical, "SourceVolumeElliptical"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceVolumeEllipseObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.DetectorRectangle, "DetectorRectangle"], *, data: None = ..., key: str | None = ..., **kwargs) -> "DetectorRectangleObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.DetectorColor, "DetectorColor"], *, data: None = ..., key: str | None = ..., **kwargs) -> "DetectorColorObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.Annulus, "Annulus"], *, data: None = ..., key: str | None = ..., **kwargs) -> "AnnulusObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.Ellipse, "Ellipse"], *, data: None = ..., key: str | None = ..., **kwargs) -> "EllipseObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.Rectangle, "Rectangle"], *, data: None = ..., key: str | None = ..., **kwargs) -> "RectangleObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.Triangle, "Triangle"], *, data: None = ..., key: str | None = ..., **kwargs) -> "TriangleObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: "_Ty_ProxyNscObjectTypes", *, data: None = ..., key: str | None = ..., **kwargs) -> "ProxyNscObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: NscObjectType | str = ..., *, data: None = ..., key: str | None = ..., **kwargs) -> NscObject: ... # noqa: E501
    # Overloads keyed on specific NscObjectData subclasses
    @overload
    def append(self, *, data: "NullObjectData", key: str | None = ..., **kwargs) -> "NullObject": ... # noqa: E501
    @overload
    def append(self, *, data: "StandardLensObjectData", key: str | None = ..., **kwargs) -> "StandardLensObject": ... # noqa: E501
    @overload
    def append(self, *, data: "StandardSurfaceObjectData", key: str | None = ..., **kwargs) -> "StandardSurfaceObject": ... # noqa: E501
    @overload
    def append(self, *, data: "StopEllipticalObjectData", key: str | None = ..., **kwargs) -> "StopEllipticalObject": ... # noqa: E501
    @overload
    def append(self, *, data: "StopRectangularObjectData", key: str | None = ..., **kwargs) -> "StopRectangularObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceEllipseObjectData", key: str | None = ..., **kwargs) -> "SourceEllipseObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourcePointObjectData", key: str | None = ..., **kwargs) -> "SourcePointObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceVolumeEllipseObjectData", key: str | None = ..., **kwargs) -> "SourceVolumeEllipseObject": ... # noqa: E501
    @overload
    def append(self, *, data: "DetectorRectangleObjectData", key: str | None = ..., **kwargs) -> "DetectorRectangleObject": ... # noqa: E501
    @overload
    def append(self, *, data: "DetectorColorObjectData", key: str | None = ..., **kwargs) -> "DetectorColorObject": ... # noqa: E501
    @overload
    def append(self, *, data: "AnnulusObjectData", key: str | None = ..., **kwargs) -> "AnnulusObject": ... # noqa: E501
    @overload
    def append(self, *, data: "EllipseObjectData", key: str | None = ..., **kwargs) -> "EllipseObject": ... # noqa: E501
    @overload
    def append(self, *, data: "RectangleObjectData", key: str | None = ..., **kwargs) -> "RectangleObject": ... # noqa: E501
    @overload
    def append(self, *, data: "TriangleObjectData", key: str | None = ..., **kwargs) -> "TriangleObject": ... # noqa: E501
    # fmt: on

    def append(
        self,
        obj_type: NscObjectType | str | None = None,
        data: NscObjectData | None = None,
        key: str | None = None,
        **kwargs,
    ) -> NscObject:
        """Append a new NSC object at the end of the optical system.

        If neither `obj_type` nor `data` are specified, then the object type of the added
        NSC object will default to a :class:`.NullObject`.

        Parameters
        ----------
        obj_type : :class:`.NscObjectType` | str
            Optional type of object to add. Use this alongside the relevant `kwargs` to
            add a specific object type.

        data : :class:`.NscObjectData`
            Optional object specific data. Specifying this will change the added object
            type to correspond to the type associated with the object data. This is an
            alternative to giving `obj_type` and `kwargs`.

        key : str, optional
            Optional alias / key to assign to the object.

        kwargs : Keyword Arguments
            Keyword arguments to use alongside the specified `obj_type` for setting
            object specific data for the added object.

        Returns
        -------
        obj : :class:`.NscObject`
            The object which was added.

        Raises
        ------
        ValueError
            If both `obj_type` and `data` are given as not-None arguments.

        RuntimeError
            If the object could not be added via the underlying ZOS-API.

        Examples
        --------
        Add a :class:`.NullObject` with default values:
        >>> opsys.append()

        Add a :class:`.DetectorRectangle` object by specifying the object type and relevant parameters:
        >>> opsys.append("DetectorRectangle", x_half_width=5, y_half_width=8)
        or
        >>> opsys.append(data=zmx.nsc_objects.DetectorRectangleObjectData(x_half_width=5, y_half_width=8))

        Add an object with units explicitly given in the parameters:
        >>> opsys.append("StopElliptical", clear_sdia_x="3 cm", clear_sdia_y=zmx.Quantity(1.2, "inch"))

        Add an object with the same data (a copy) of an existing object:
        >>> opsys.append(data=opsys[1].getdata())

        Modify an object after appending it:
        >>> obj = opsys.append("StandardLens")
        >>> obj.front_curv = 0.1
        >>> obj.back_curv = -0.2
        """
        if obj_type and data:
            raise ValueError("Cannot specify both 'obj_type' and 'data'!")

        if obj_type:
            if isinstance(obj_type, str):
                obj_type = NscObjectType[obj_type]
        else:
            obj_type = data.obj_type if data else NscObjectType.NullObject
        obj_type.verify_version()

        NCERow = self.NCE.AddObject()
        if NCERow is None:
            raise RuntimeError(f"Failed to add {obj_type.name} object to system '{self.name}'")

        logtrace(logger, "Added NCERow object to system '%s'", self.name)
        self._change_NCERow_type(NCERow, obj_type)

        obj = wrap_nsc_object(NCERow, self).setdata(data, **kwargs)  # pyright: ignore[reportArgumentType]
        logger.info("Added a new %s object at the end of system '%s'", obj_type.name, self.name)
        return self._append_component(obj, key=key)

    def filter_detectors(self) -> Generator[DetectorObject, None, None]:
        """Retrieve an iterator yielding all NSC objects in the system which are detectors.

        Yields
        ------
        detector : :class:`.DetectorObject`
            Each detector object in the system is yielded one at a time.
        """
        for obj in self:
            if obj.is_detector:
                yield cast(DetectorObject, obj)

    def filter_sources(self) -> Generator[SourceObject, None, None]:
        """Retrieve an iterator yielding all NSC objects in the system which are sources.

        Yields
        ------
        source : :class:`.SourceObject`
            Each source object in the system is yielded one at a time.
        """
        for obj in self:
            if obj.is_source:
                yield cast(SourceObject, obj)

    # fmt: off
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.NullObject, "NullObject"]) -> "NullObject": ...
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.StandardLens, "StandardLens"]) -> "StandardLensObject": ...
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.StandardSurface, "StandardSurface"]) -> "StandardSurfaceObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.StopElliptical, "StopElliptical"]) -> "StopEllipticalObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.StopRectangular, "StopRectangular"]) -> "StopRectangularObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceEllipse, "SourceEllipse"]) -> "SourceEllipseObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourcePoint, "SourcePoint"]) -> "SourcePointObject": ...
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceVolumeElliptical, "SourceVolumeElliptical"]) -> "SourceVolumeEllipseObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.DetectorRectangle, "DetectorRectangle"]) -> "DetectorRectangleObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.DetectorColor, "DetectorColor"]) -> "DetectorColorObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.Annulus, "Annulus"]) -> "AnnulusObject": ...
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.Ellipse, "Ellipse"]) -> "EllipseObject": ...
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.Rectangle, "Rectangle"]) -> "RectangleObject": ...
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.Triangle, "Triangle"]) -> "TriangleObject": ...
    @overload
    def find_type(self, obj_type: "_Ty_ProxyNscObjectTypes") -> "ProxyNscObject": ...  # noqa: E501
    @overload
    def find_type(self, obj_type: NscObjectType | str) -> NscObject: ...
    # fmt: on

    def find_type(self, obj_type: NscObjectType | str):
        """Find the first NSC object in the system of the specified type.

        Parameters
        ----------
        obj_type : :class:`.NscObjectType` | str
            The type of object to find.

        Returns
        -------
        object : :class:`.NscObject`
            The first object of the specified type.

        Raises
        ------
        StopIteration
            If no object of the specified type is found.

        Examples
        --------
        Find the first :class:`.AnnulusObject` in the system:
        >>> opsys.find_type(zmx.NscObjectType.Annulus)

        Find the first :class:`.StandardSurfaceObject` in the system by specifying the type as a string:
        >>> opsys.find_type("StandardSurface")
        """
        if isinstance(obj_type, str):
            obj_type = NscObjectType[obj_type]

        for obj in self:
            if obj.obj_type == obj_type:
                return obj

        raise StopIteration(f"No object of type '{obj_type.name}' found in system '{self.name}'")

    # fmt: off
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.NullObject, "NullObject"]) -> Generator["NullObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.StandardLens, "StandardLens"]) -> Generator["StandardLensObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.StandardSurface, "StandardSurface"]) -> Generator["StandardSurfaceObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.StopElliptical, "StopElliptical"]) -> Generator["StopEllipticalObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.StopRectangular, "StopRectangular"]) -> Generator["StopRectangularObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceEllipse, "SourceEllipse"]) -> Generator["SourceEllipseObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourcePoint, "SourcePoint"]) -> Generator["SourcePointObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceVolumeElliptical, "SourceVolumeElliptical"]) -> Generator["SourceVolumeEllipseObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.DetectorRectangle, "DetectorRectangle"]) -> Generator["DetectorRectangleObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.DetectorColor, "DetectorColor"]) -> Generator["DetectorColorObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.Annulus, "Annulus"]) -> Generator["AnnulusObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.Ellipse, "Ellipse"]) -> Generator["EllipseObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.Rectangle, "Rectangle"]) -> Generator["RectangleObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.Triangle, "Triangle"]) -> Generator["TriangleObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: "_Ty_ProxyNscObjectTypes") -> Generator["ProxyNscObject", None, None]: ...  # noqa: E501
    @overload
    def filter_type(self, obj_type: NscObjectType | str) -> Generator[NscObject, None, None]: ... # noqa: E501
    # fmt: on

    def filter_type(self, obj_type: NscObjectType | str):
        """Filter NSC objects in the system by the specified type.

        Parameters
        ----------
        obj_type : :class:`.NscObjectType` | str
            The type of object to filter by.

        Yields
        ------
        obj : :class:`.NscObject`
            Each object of the specified type in the system is yielded one at a time.

        Examples
        --------
        Filter all :class:`.SourceEllipseObject` objects in the system:
        >>> source_ellipses = list(opsys.filter_type(zmx.NscObjectType.SourceEllipse))

        Filter all objects of type :class:`.SourcePointObject` using a string:
        >>> source_points = list(opsys.filter_type("SourcePoint"))
        """
        if isinstance(obj_type, str):
            obj_type = NscObjectType[obj_type]

        for obj in self:
            if obj.obj_type == obj_type:
                yield obj

    # fmt: off
    # Overloads keyed on specific NscObjectType enums
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.NullObject, "NullObject"], *, data: None = ..., key: str | None = ..., **kwargs) -> "NullObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.StandardLens, "StandardLens"], *, data: None = ..., key: str | None = ..., **kwargs) -> "StandardLensObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.StandardSurface, "StandardSurface"], *, data: None = ..., key: str | None = ..., **kwargs) -> "StandardSurfaceObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.StopElliptical, "StopElliptical"], *, data: None = ..., key: str | None = ..., **kwargs) -> "StopEllipticalObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.StopRectangular, "StopRectangular"], *, data: None = ..., key: str | None = ..., **kwargs) -> "StopRectangularObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceEllipse, "SourceEllipse"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceEllipseObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourcePoint, "SourcePoint"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourcePointObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceVolumeElliptical, "SourceVolumeElliptical"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceVolumeEllipseObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.DetectorRectangle, "DetectorRectangle"], *, data: None = ..., key: str | None = ..., **kwargs) -> "DetectorRectangleObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.DetectorColor, "DetectorColor"], *, data: None = ..., key: str | None = ..., **kwargs) -> "DetectorColorObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.Annulus, "Annulus"], *, data: None = ..., key: str | None = ..., **kwargs) -> "AnnulusObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.Ellipse, "Ellipse"], *, data: None = ..., key: str | None = ..., **kwargs) -> "EllipseObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.Rectangle, "Rectangle"], *, data: None = ..., key: str | None = ..., **kwargs) -> "RectangleObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.Triangle, "Triangle"], *, data: None = ..., key: str | None = ..., **kwargs) -> "TriangleObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: "_Ty_ProxyNscObjectTypes", *, data: None = ..., key: str | None = ..., **kwargs) -> "ProxyNscObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: NscObjectType | str = ..., *, data: None = ..., key: str | None = ..., **kwargs) -> NscObject: ... # noqa: E501
    # Overloads keyed on specific NscObjectData subclasses
    @overload
    def insert(self, index: int, *, data: "NullObjectData", key: str | None = ..., **kwargs) -> "NullObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "StandardLensObjectData", key: str | None = ..., **kwargs) -> "StandardLensObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "StandardSurfaceObjectData", key: str | None = ..., **kwargs) -> "StandardSurfaceObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "StopEllipticalObjectData", key: str | None = ..., **kwargs) -> "StopEllipticalObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "StopRectangularObjectData", key: str | None = ..., **kwargs) -> "StopRectangularObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceEllipseObjectData", key: str | None = ..., **kwargs) -> "SourceEllipseObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourcePointObjectData", key: str | None = ..., **kwargs) -> "SourcePointObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceVolumeEllipseObjectData", key: str | None = ..., **kwargs) -> "SourceVolumeEllipseObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "DetectorRectangleObjectData", key: str | None = ..., **kwargs) -> "DetectorRectangleObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "DetectorColorObjectData", key: str | None = ..., **kwargs) -> "DetectorColorObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "AnnulusObjectData", key: str | None = ..., **kwargs) -> "AnnulusObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "EllipseObjectData", key: str | None = ..., **kwargs) -> "EllipseObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "RectangleObjectData", key: str | None = ..., **kwargs) -> "RectangleObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "TriangleObjectData", key: str | None = ..., **kwargs) -> "TriangleObject": ... # noqa: E501
    # fmt: on

    def insert(
        self,
        index: int,
        obj_type: NscObjectType | str | None = None,
        data: NscObjectData | None = None,
        key: str | None = None,
        **kwargs,
    ) -> NscObject:
        """Insert a new NSC object at the specified index of the optical system.

        If neither `obj_type` nor `data` are specified, then the object type of the inserted
        object will default to a :class:`.NullObject`.

        Parameters
        ----------
        index : int
            Object number at which to insert the new object.

        obj_type : :class:`.NscObjectType` | str
            Optional type of object to add. Use this alongside the relevant `kwargs` to
            add a specific object.

        data : :class:`.NscObjectData`
            Optional object specific data. Specifying this will change the inserted object
            type to correspond to the type associated with the object data.

        key : str, optional
            Optional alias / key to assign to the object.

        kwargs : Keyword Arguments
            Keyword arguments to use alongside the specified `obj_type` for setting
            object specific data for the added object.

        Returns
        -------
        object : :class:`.NscObject`
            The object which was inserted.

        Raises
        ------
        ValueError
            If `obj` is a number which is not in the expected range.

            If both `obj_type` and `data` are given as not-None arguments.

        RuntimeError
            If the object could not be inserted via the underlying ZOS-API.
        """
        self._check_index(index)

        if obj_type and data:
            raise ValueError("Cannot specify both 'obj_type' and 'data'!")

        if obj_type:
            if isinstance(obj_type, str):
                obj_type = NscObjectType[obj_type]
        else:
            obj_type = data.obj_type if data else NscObjectType.NullObject
        obj_type.verify_version()

        NCERow = self.NCE.InsertNewObjectAt(index)
        if NCERow is None:
            raise RuntimeError(f"Failed to insert {obj_type.name} object at index {index} of system '{self.name}'")

        logtrace(logger, "Inserted a new %s object at index %d of system '%s'", obj_type.name, index, self.name)
        self._change_NCERow_type(NCERow, obj_type)

        obj = wrap_nsc_object(NCERow, self).setdata(data, **kwargs)  # pyright: ignore[reportArgumentType]
        logger.info("Inserted a new %s object at index %d of system '%s'", obj_type.name, index, self.name)
        return self._insert_component(obj, key=key)

    def reload_all(self) -> int:
        """Reload all NSC objects in the system which depend on external data file(s).

        Returns
        -------
        num_reloaded : int
            The number of objects which were reloaded.
        """
        self.NCE.ReloadAllObjects()
        return sum(int(obj._supports_reloading) for obj in self)

    def remove(self, comp: NscObject | str | int) -> NscObjectData:
        """Remove a NSC object from the system.

        .. hint::

            You can also use the ``del`` statement on the system to remove an object. For
            example:

            .. code:: python

                del opsys[5]
                # is equivalent to
                opsys.remove(5)

                del opsys["rear"]
                # is equivalent to
                opsys.remove(opsys["rear"])

        Parameters
        ----------
        obj : :class:`.NscObject` | str | int
            The object, object name, or number of the object, to remove.

        Returns
        -------
        data : :class:`.NscObjectData`
            The data associated with the removed object.

        Raises
        ------
        ValueError
            If `obj` is a number which is not in the expected range.

        RuntimeError
            If the object could not be removed via the underlying ZOS-API.
        """
        obj = comp
        if isinstance(obj, NscObject):
            obj = obj.number
        else:
            obj = self[obj].number

        index = self._check_index(obj)
        data = self._comps[index].getdata()

        if not self.NCE.RemoveObjectAt(obj):
            raise RuntimeError(f"Failed to remove object number {obj} from system '{self.name}'")

        logger.info("Removed object number %d (%s) from system '%s'", obj, data.description, self.name)
        return self._remove_component(obj, data)

    def draw(
        self,
        plotter: Optional["Plotter"] = None,
        title: str | bool = True,
        color: str | None = "gray",
        color_by: Literal["object"] | None = None,
        cmap: Optional[Union[str, "Colormap"]] = None,
        surface_opacity: float | dict[int, float] | None = 0.85,
        rays: Optional[
            Union[
                "StructuredMultiRayCollection",
                "StructuredRaySegmentArray",
                Sequence[Union["StructuredRaySegmentArray", "StructuredMultiRayCollection"]],
                bool,
                NscDrawRayTraceOptions,
            ]
        ] = True,
        ray_color: str = "gold",
        ray_color_by: Literal["segment", "wavelength", "source"] | None = "segment",
        ray_cmap: Optional[Union[str, "Colormap"]] = None,
        ray_opacity: float = 1.0,
        ray_line_width: float = 1.0,
        ray_render_lines_as_tubes: bool = True,
        ray_tube_radius: float | None = None,
        ray_split_on_level_reset: bool = True,
        ray_max: int | None = None,
        mark_ray_intercepts: bool | Literal["only"] = False,
        show_edges: bool = False,
        smooth_shading: bool = True,
        show_scalar_bar: bool = False,
        lighting: bool = True,
        off_screen: bool = False,
        show: bool = True,
        jupyter_backend: Optional["JupyterBackendOptions"] = None,
        **kwargs,
    ) -> "Plotter":
        """Visualize the optical system using a mesh export of the shaded model triangles.

        Parameters
        ----------
        plotter : :class:`pyvista.Plotter`, optional
            The plotter instance to use for visualization. If None, a new plotter will be created.

            Default: None

        title : str | bool
            The title of the plot. If True, uses the system title or file name.

            Default: True

        color : str | None
            The color to use for the surface meshes. Ignored if `color_by` is specified.

            Default: "gray"

        color_by : {"object"} | None
            The attribute to color surface meshes by.

            Default: None, which colors all meshes the same color specified by `color`.

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            The colormap to use for surface mesh coloring. Ignored if `color_by` is None. The default
            colormap is defined by the underlying plotting library.

            Default: None

        surface_opacity : float | dict[int, float] | None
            The opacity of the surfaces.

            - If a float, this opacity is applied to all objects.
            - If a dict, keys are object numbers and values are per-object opacity fractions.
                The key ``-1`` acts as a default for objects not explicitly listed.

            Default: 0.85

        rays : ray-like data or ray trace options
            The rays to visualize. This can be either:

            - A single :class:`StructuredMultiRayCollection` or :class:`StructuredRaySegmentArray`.
            - A sequence of :class:`StructuredMultiRayCollection` or :class:`StructuredRaySegmentArray` objects, for
              visualizing multiple ray sets in the same plot.
            - A :class:`NscDrawRayTraceOptions` object, which specifies options for performing an automatic ray trace
              to obtain rays for visualization.
            - A boolean, where True means to perform an automatic ray trace with default options (equivalent to
              using a :class:`NscDrawRayTraceOptions` object with default values) and False means to not visualize
              any rays.

            Default: True, which means to perform an automatic ray trace with default options.

        ray_color : str
            The color of the rays. Ignored if `ray_color_by` is specified.

            Default: "gold", though this is ignored if `ray_color_by` is not changed from the default "segment".

        ray_color_by : {"segment", "wavelength", "source"} | None
            The attribute to color rays by.

            Default: "segment", which colors rays by their individual segments, resulting in rays which change color
            at each surface interaction.

        ray_cmap : str | :class:`matplotlib.colors.Colormap` | None
            The colormap to use for rays. Ignored if `ray_color_by` is None. The default colormap is defined
            by the underlying plotting library.

            Default: None

        ray_opacity : float
            The opacity of the rays.

            Default: 1.0

        ray_line_width : float
            The line width of the rays.

            Default: 1.0

        ray_render_lines_as_tubes : bool
            Whether to render rays as tubes.

            Default: False

        ray_tube_radius : float | None
            The radius of the ray tubes.

            Default: None

        ray_split_on_level_reset : bool
            Whether to split rays on level reset.

            Default: False

        ray_max : int | None
            The maximum number of rays to visualize.

            Default: None

        mark_ray_intercepts : bool | "only" = False
            Whether to mark ray intercept points on the shaded model mesh. If there are no
            rays then this option is ignored.

            - ``False``: draw only the ray line segments.
            - ``True``: draw both ray line segments and intercept points.
            - ``"only"``: draw only intercept points.

            Default: False

        show_edges : bool
            Whether to show edges.

            Default: False

        smooth_shading : bool
            Whether to use smooth shading.

            Default: True

        show_scalar_bar : bool
            Whether to show the scalar bar.

            Default: True

        lighting : bool
            Whether to use lighting.

            Default: True

        off_screen : bool
            Whether to render off-screen.

            Default: False

        show : bool
            Whether to show the plot.

            Default: True

        **kwargs
            Additional keyword arguments.

        Returns
        -------
        pl : :class:`pyvista.Plotter`
            The plotter instance used for visualization.
        """
        if title == True:
            title = self.title or f"Visualization of '{self.filepath.name}'"
        with tighten_log_level("WARNING"):
            if rays is True or isinstance(rays, NscDrawRayTraceOptions):
                if rays is True:
                    rays = NscDrawRayTraceOptions()

                # If rays are not given, perform an automatic ray trace (using the number of layout rays
                # for each source) to obtain rays for visualization.
                with self.temp_params():
                    from ..tools.arghelpers import ZRDFileOption

                    for source in self.filter_sources():
                        if rays.num_rays_per_source is not None:
                            if isinstance(rays.num_rays_per_source, dict):
                                source.num_analysis_rays = rays.num_rays_per_source.get(
                                    source.name, rays.num_rays_per_source.get("*", source.num_layout_rays.value)
                                )
                            else:
                                source.num_analysis_rays = rays.num_rays_per_source
                        else:
                            source.num_analysis_rays = source.num_layout_rays.value

                    if sum(source.num_analysis_rays.value for source in self.filter_sources()) > 0:
                        with tempfile.NamedTemporaryFile(suffix=".zrd") as tmp_f:
                            rayfile_name = Path(tmp_f.name).name

                        trace_out = self.tools.run_nsc_ray_trace(
                            show_progress=False,
                            rayfile=ZRDFileOption(rayfile_name),
                            use_pol=rays.use_polarization,
                            split_rays=rays.enable_splitting,
                            scatter_rays=rays.enable_scattering,
                            ray_filter=rays.ray_filter,
                        )
                        rays = trace_out.read_all_rays()
                        trace_out.delete_zrd()
                    else:
                        rays = None

            if rays is False:
                rays = None

            return self.tools.run_shaded_model_visualization_export().pvplot(
                plotter=plotter,
                title=title,
                color=color,
                color_by=color_by,
                cmap=cmap,
                surface_opacity=surface_opacity,
                rays=rays,
                ray_color=ray_color,
                ray_color_by=ray_color_by,
                ray_cmap=ray_cmap,
                ray_opacity=ray_opacity,
                ray_line_width=ray_line_width,
                ray_render_lines_as_tubes=ray_render_lines_as_tubes,
                ray_tube_radius=ray_tube_radius,
                ray_split_on_level_reset=ray_split_on_level_reset,
                ray_max=ray_max,
                mark_ray_intercepts=mark_ray_intercepts,
                show_edges=show_edges,
                smooth_shading=smooth_shading,
                show_scalar_bar=show_scalar_bar,
                lighting=lighting,
                off_screen=off_screen,
                show=show,
                jupyter_backend=jupyter_backend,
                **kwargs,
            )

    # fmt: off
    @overload
    def static_draw(
        self,
        mode: Literal["3d layout"],
        *,
        fig: Optional["Figure"] = None,
        resolution: tuple[int, int] = (1280, 720),
        zrd_file: Path | str | None = None,
        ray_filter: str | None = None,
        use_polarization: bool = False,
        fletch_rays: bool = False,
        surf_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        ray_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        color_rays_by: Literal["source", "wave number", "wavelength", "segment"] = "segment",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        camera_elev: ConvertableToRealScalarQuantityTy = 45,
        camera_azim: ConvertableToRealScalarQuantityTy = 35,
        camera_roll: ConvertableToRealScalarQuantityTy = -30,
        invert: bool | Literal["auto"] = "auto",
        save_path: Optional[Path | str] = None,
        show: bool = True,
    ) -> tuple["Figure", "Axes"]: ...
    @overload # noqa: E301
    def static_draw(
        self,
        mode: Literal["shaded model"],
        *,
        fig: Optional["Figure"] = None,
        resolution: tuple[int, int] = (1280, 720),
        zrd_file: Path | str | None = None,
        ray_filter: str | None = None,
        use_polarization: bool = False,
        fletch_rays: bool = False,
        surf_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        ray_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        color_rays_by: Literal["source", "wave number", "wavelength", "segment"] = "segment",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        camera_elev: ConvertableToRealScalarQuantityTy = 45,
        camera_azim: ConvertableToRealScalarQuantityTy = 35,
        camera_roll: ConvertableToRealScalarQuantityTy = -30,
        opacity: Literal["ignore", "consider", "50%"] = "50%",
        brightness: ConvertableToRealScalarQuantityTy = "50%",
        invert: bool | Literal["auto"] = "auto",
        save_path: Optional[Path | str] = None,
        show: bool = True,
    ) -> tuple["Figure", "Axes"]: ...
    # fmt: on

    def static_draw(
        self,
        mode: Literal["3d layout", "shaded model"],
        *,
        fig: Optional["Figure"] = None,
        resolution: tuple[int, int] = (1280, 720),
        zrd_file: Path | str | None = None,
        ray_filter: str | None = None,
        use_polarization: bool = False,
        fletch_rays: bool = False,
        surf_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        ray_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        color_rays_by: Literal["source", "wave number", "wavelength", "segment"] = "segment",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        camera_elev: ConvertableToRealScalarQuantityTy = 45,
        camera_azim: ConvertableToRealScalarQuantityTy = 35,
        camera_roll: ConvertableToRealScalarQuantityTy = -30,
        invert: bool | Literal["auto"] = "auto",
        save_path: Optional[Path | str] = None,
        show: bool = True,
        **kwargs,
    ) -> tuple["Figure", "Axes"]:
        """Generate a layout image of the system in the specified mode (3D layout or shaded model).

        Parameters
        ----------
        fig : :class:`matplotlib.figure.Figure`, optional
            The figure in which to plot the layout. If ``None``, a new figure will be created.

            Default: None

        resolution : tuple[int, int]
            The resolution of the exported layout image, in pixels, as a tuple of (x_pixels, y_pixels).

            Default: (1280, 720)

        zrd_file : Path | str | None
            The ZRD file to use for the export.

            Default: None

        ray_filter : str | None
            The setting for the ray filter in the export.

            Default: None

        use_polarization : bool
            Whether to use polarization in the export.

            Default: False

        fletch_rays : bool
            Whether to fletch rays in the export.

            Default: False

        delete_vignetted : bool
            Whether to delete vignetted rays in the export.

            Default: False

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the export.

            Default: "standard"

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the export.

            Default: "standard"

        color_rays_by : {"source", "wave number", "wavelength", "segment"}
            The setting for coloring rays by source, wave number, wavelength, or segment in the export.

            Default: "segment"

        split_nsc_rays : bool
            Whether to split non-sequential component rays in the export.

            Default: False

        scatter_nsc_rays : bool
            Whether to scatter non-sequential component rays in the export.

            Default: False

        camera_elev : float | int | :class:`pint.Quantity`
            The camera elevation angle in degrees for the export.

            Default: 45

        camera_azim : float | int | :class:`pint.Quantity`
            The camera azimuth angle in degrees for the export.

            Default: 35

        camera_roll : float | int | :class:`pint.Quantity`
            The camera roll angle in degrees for the export.

            Default: -30

        invert : bool | Literal["auto"]
            Whether to automatically invert the layout image colors. If "auto", the image will
            be inverted if the plotting mode is set to "dark" in matplotlib.

            Default: "auto"

        save_path : Path | str, optional
            Optional path at which to save the generated layout image. If ``None``, the
            image will not be saved to disk.

            Default: None

        show : bool
            Whether to display the generated plot immediately.

            Default: True

        Returns
        -------
        fig, ax : tuple[:class:`matplotlib.figure.Figure`, :class:`matplotlib.axes.Axes`]
            The figure and axes containing the generated layout plot.
        """
        with tempfile.NamedTemporaryFile(suffix=".png") as tmp_f:
            out_file = tmp_f.name

        xpixels, ypixels = resolution
        with tighten_log_level("WARNING"):
            match mode:
                case "3d layout":
                    out = self.tools.run_3d_layout_export(
                        output_file=out_file,
                        xpixels=xpixels,
                        ypixels=ypixels,
                        zrd_file=zrd_file,
                        ray_filter=ray_filter,
                        use_polarization=use_polarization,
                        fletch_rays=fletch_rays,
                        surf_line_thickness=surf_line_thickness,
                        ray_line_thickness=ray_line_thickness,
                        color_rays_by=color_rays_by,
                        split_nsc_rays=split_nsc_rays,
                        scatter_nsc_rays=scatter_nsc_rays,
                        camera_elev=camera_elev,
                        camera_azim=camera_azim,
                        camera_roll=camera_roll,
                    )
                case "shaded model":
                    out = self.tools.run_shaded_model_export(
                        output_file=out_file,
                        xpixels=xpixels,
                        ypixels=ypixels,
                        zrd_file=zrd_file,
                        ray_filter=ray_filter,
                        use_polarization=use_polarization,
                        fletch_rays=fletch_rays,
                        surf_line_thickness=surf_line_thickness,
                        ray_line_thickness=ray_line_thickness,
                        color_rays_by=color_rays_by,
                        split_nsc_rays=split_nsc_rays,
                        scatter_nsc_rays=scatter_nsc_rays,
                        camera_elev=camera_elev,
                        camera_azim=camera_azim,
                        camera_roll=camera_roll,
                        opacity=kwargs.pop("opacity", "50%"),
                        brightness=kwargs.pop("brightness", "50%"),
                    )
            fig, ax = out.plot(fig=fig, invert=invert, show=show)
            out.delete_image_file()

        if save_path is not None:
            fig.savefig(save_path)
            logger.info("Saved layout figure to: '%s'", Path(save_path).resolve())
        return fig, ax

    def tabulate(
        self,
        enable_cmaps: bool = True,
        strip_zero_columns: bool = False,
        overflow: "OverflowMethod" = "fold",
        row_styler: Optional[Callable[[NscObject], str]] = None,
        show: bool = True,
        double_fmt=".5g",
        **kwargs,
    ) -> dict[NscObjectType | str, _rich_Table]:
        """Construct tables of the object data.

        Parameters
        ----------
        enable_cmaps : bool
            Whether to enable colormap-based styling for numeric parameters in the tables.

            Default: True

        strip_zero_columns : bool
            Whether to remove columns which contain only zero values from the tables.

            Default: False

        overflow : {"fold", "crop", "ellipsis", "ignore"}
            The overflow handling method for each table column.

            Default: "fold"

        row_styler : Callable[[:class:`.NscObject`], str], optional
            An optional function which, given an NSC object, returns a string representing
            the style to apply to the corresponding row in each table.

            Default: None

        show : bool
            Whether to display the generated tables via a :func:`rich.print` call.

            Default: True

        double_fmt : str
            The format specifier for displaying floating point values in each table.

            Default: ``".5g"``

        kwargs: Keyword Arguments
            Arguments to forward to each :class:`rich.table.Table` constructor.

        Returns
        -------
        tables : dict[:class:`.NscObjectType` | str, :class:`rich.table.Table`]
            A dictionary mapping each object type (and a special key ``"*"`` for the base
            object data) to the corresponding generated rich table.
        """
        return cast(
            dict[NscObjectType | str, _rich_Table],
            self._tabulate_base(
                enable_cmaps=enable_cmaps,
                strip_zero_columns=strip_zero_columns,
                overflow=overflow,
                categories={"sources": SourceObjectData, "flat_rect_detectors": BaseDetectorRectangleObjectData},
                row_styler=row_styler,
                show=show,
                double_fmt=double_fmt,
                **kwargs,
            ),
        )
