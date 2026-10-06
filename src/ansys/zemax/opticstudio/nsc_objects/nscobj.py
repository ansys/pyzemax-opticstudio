# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Base NSC object type and associated logic."""

import abc
from contextlib import contextmanager
from dataclasses import dataclass, field
import logging
import math
from typing import TYPE_CHECKING, Any, ClassVar, Generator, Literal, Optional, Union, overload
import warnings

import numpy as np

from .. import Quantity
from .._typing import TypeVar
from ..component import Component, ComponentData
from ..enums import NscObjectType
from ..env import logdetail, tighten_log_level
from ..parameter.base import _ParameterInfo
from ..parameter.coord import PositionParameter, TiltParameter
from ..parameter.material import MaterialParameter
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    RealQuantityTy,
)
from ..utilities.misc import classproperty
from ..utilities.strings import indent
from ..utilities.units import lens_quantity, to_quantity, value_magnitude

if TYPE_CHECKING:
    from ..enums.nscobjects import _Ty_ProxyNscObjectTypes
    from ..opsys.nsc import NscSystem
    from .detectors.polar import DetectorPolarObject
    from .detectors.rectangle import DetectorColorObject, DetectorRectangleObject
    from .faces import NscObjectFaces
    from .nullobj import NullObject
    from .plane_geometries import AnnulusObject, EllipseObject, RectangleObject, TriangleObject
    from .sources.diffractive import SourceDiffractiveObject
    from .sources.diode import SourceDiodeObject
    from .sources.ellipse import SourceEllipseObject
    from .sources.filament import SourceFilamentObject
    from .sources.file import (
        SourceDLLObject,
        SourceEULUMDATFileObject,
        SourceFileObject,
        SourceIESNAFileObject,
        SourceImportedObject,
    )
    from .sources.gauss import SourceGaussianObject
    from .sources.point import SourcePointObject
    from .sources.radial import SourceRadialObject
    from .sources.ray import SourceRayObject
    from .sources.rectangle import SourceRectangleObject
    from .sources.reference import SourceReferenceObject
    from .sources.tube import SourceTubeObject
    from .sources.two_angle import SourceTwoAngleObject
    from .sources.volume import SourceVolumeCylindricalObject, SourceVolumeEllipseObject, SourceVolumeRectangularObject
    from .standard import StandardLensObject, StandardSurfaceObject
    from .stops import StopEllipticalObject, StopRectangularObject

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class NscObjectData(ComponentData, abc.ABC):
    """Data common to all non-sequential objects."""

    x: RealQuantityTy = Quantity(0.0, "mm")
    """Local x coordinate of the object vertex."""
    y: RealQuantityTy = Quantity(0.0, "mm")
    """Local y coordinate of the object vertex."""
    z: RealQuantityTy = Quantity(0.0, "mm")
    """Local z coordinate of the object vertex."""
    tx: RealQuantityTy = Quantity(0.0, "deg")
    """Tilt angle about the local x axis."""
    ty: RealQuantityTy = Quantity(0.0, "deg")
    """Tilt angle about the local y axis."""
    tz: RealQuantityTy = Quantity(0.0, "deg")
    """Tilt angle about the local z axis."""
    material: str = ""
    """Material name applied to the object."""

    _obj_type: ClassVar[Optional[NscObjectType]] = None

    _name_formatter = {
        **ComponentData._name_formatter,
        "tx": "Tilt about X",
        "ty": "Tilt about Y",
        "tz": "Tilt about Z",
    }

    def __init__(
        self,
        material: str = "",
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the object data.

        Parameters
        ----------
        material : str
            Material name applied to the object.

            Default: "", meaning no material is applied.

        x : :class:`pint.Quantity` | float | int | str
            Local x coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        y : :class:`pint.Quantity` | float | int | str
            Local y coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        z : :class:`pint.Quantity` | float | int | str
            Local z coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tx : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local x axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        ty : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local y axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        tz : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local z axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.
        """
        # Note: have to use use object.__setattr__ here to bypass immutability
        #       otherwise enforced by using frozen=True in dataclass declaration
        object.__setattr__(self, "x", lens_quantity(x))
        object.__setattr__(self, "y", lens_quantity(y))
        object.__setattr__(self, "z", lens_quantity(z))
        object.__setattr__(self, "tx", to_quantity(tx, "deg"))
        object.__setattr__(self, "ty", to_quantity(ty, "deg"))
        object.__setattr__(self, "tz", to_quantity(tz, "deg"))
        object.__setattr__(self, "material", material)

    @property
    def obj_type(self) -> NscObjectType:
        """Retrieve the :class:`.NscObjectType` literal."""
        return self._obj_type or getattr(self, "data_type")

    @property
    def description(self) -> str:
        """A brief description of the object data."""
        xs = self.format_value("x", spec=".3f")
        ys = self.format_value("y", spec=".3f")
        zs = self.format_value("z", spec=".3f")
        ms = self.format_value("material")
        return f"[{self.obj_type.name}]: (x, y, z) = ({xs}, {ys}, {zs}), material = {ms}"


T_NscObjData = TypeVar("T_NscObjData", bound=NscObjectData, covariant=True, default=NscObjectData)


class NscObject(Component[T_NscObjData], abc.ABC):
    """Abstract base type for a non-sequential mode object."""

    data_class_type = NscObjectData

    _type_name = "NSC Object"

    _api_editor_name = "NCE"
    _api_row_getter = "NCE.GetObjectAt"

    _param_metadata = {
        **Component._param_metadata,
        "x": _ParameterInfo(PositionParameter, "XPositionCell", axis="x"),
        "y": _ParameterInfo(PositionParameter, "YPositionCell", axis="y"),
        "z": _ParameterInfo(PositionParameter, "ZPositionCell", axis="z"),
        "tx": _ParameterInfo(TiltParameter, "TiltAboutXCell", axis="x"),
        "ty": _ParameterInfo(TiltParameter, "TiltAboutYCell", axis="y"),
        "tz": _ParameterInfo(TiltParameter, "TiltAboutZCell", axis="z"),
        "material": _ParameterInfo(MaterialParameter, "MaterialCell"),
    }

    # TODO (sjr) This is set as True for now to allow reloading of NSC objects which haven't
    #            been wrapped in PyZemax yet. Change to False once all NSC object type subclasses
    #            have been implemented, and override in any subclasses as needed.
    _supports_reloading: ClassVar[bool] = True

    @classproperty
    def _attr_name(cls):
        return "Object"

    def __str__(self) -> str:
        """Make a string representation of the NSC object."""
        nominal = super().__str__()
        if ref_obj := self.ref_object:
            nominal += "\n\n" + indent(f"Reference Object : {ref_obj.description}")
            nominal += "\n" + indent(f"Local Rotation   : {self.local_rotation.tolist()}")
        if inside_obj := self.inside_object:
            nominal += "\n\n" + indent(f"Inside Object    : {inside_obj.description}")
        if faces := self.faces:
            nominal += "\n\n" + indent(f"Faces            : {'; '.join(f.name for f in faces)}")
        return nominal

    @property
    def data_type(self) -> NscObjectType:
        """The :class:`.NscObjectType` literal corresponding to this NSC object."""
        return NscObjectType(int(self.TheNCERow.Type))

    @property
    def faces(self) -> "NscObjectFaces":
        """The faces of the object."""
        from .faces import NscObjectFaces

        if not hasattr(self, "_faces"):
            self._faces = NscObjectFaces(self)
        return self._faces

    @property
    def has_material(self) -> bool:
        """Whether a material has been applied to the object."""
        return bool(self.material)

    @property
    def is_detector(self) -> bool:
        """Whether the object is a detector."""
        return "Detector" in self.obj_type.name

    @property
    def is_source(self) -> bool:
        """Whether the object is a source."""
        return "Source" in self.obj_type.name

    @property
    def is_stop_object(self) -> bool:
        """Whether the object is a stop object."""
        return self.obj_type == NscObjectType.StopElliptical or self.obj_type == NscObjectType.StopRectangular

    @property
    def local_position(self) -> DoubleArrayQuantityTy:
        """The local position of the object."""
        units = self.x.value.units
        return Quantity(np.array([self.x.value.m, self.y.value.m, self.z.value.m]), units)

    @property
    def local_rotation(self) -> DoubleArrayTy:
        """The local rotation matrix of the object."""
        R = self.global_rotation
        if ref_obj := self.ref_object:
            R = ref_obj.global_rotation.T @ R
        return R

    @property
    def local_transform(self) -> tuple[DoubleArrayTy, DoubleArrayQuantityTy]:
        """The local rotation matrix and coordinates of the object."""
        return self.local_rotation, self.local_position

    @property
    def material(self) -> MaterialParameter:
        """Material applied to the object."""
        return self._material

    @material.setter
    def material(self, value: str):
        self._material.value = value

    @property
    def obj_type(self) -> NscObjectType:
        """The :class:`.NscObjectType` literal corresponding to this NSC object."""
        return self.data_type

    @property
    def opsys(self) -> "NscSystem":
        """The :class:`.NscSystem` which owns this NSC object."""
        return super().opsys  # pyright: ignore[reportReturnType]

    @property
    def ref_object(self) -> Union["NscObject", None]:
        """The :class:`.NscObject` that this NSC object references, if any.

        When setting this property, the value can be given as:
            - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
            - a string representing the object name (for example, "Front Lens")
            - an integer object number (1-based indexing)
        """
        ref_objnum = int(self.TheNCERow.RefObject)
        if ref_objnum < 0:
            ref_objnum = self.number + ref_objnum
        return self.opsys[ref_objnum] if ref_objnum else None

    @ref_object.setter
    def ref_object(self, value: Union["NscObject", int, str, None]):
        if isinstance(value, NscObject):
            ref_objnum = value.number
        elif isinstance(value, str):
            ref_objnum = self.opsys[value].number
        else:
            ref_objnum = value or 0

        ref_objnum = int(ref_objnum)
        if ref_objnum > self.number:
            raise ValueError("Reference object must have a lower object number than this object.")

        self.TheNCERow.RefObject = ref_objnum
        if ref_objnum != 0:
            logdetail(logger, "Set reference object of '%s' to: %s", self.name, self.opsys[ref_objnum].description)
        else:
            logdetail(logger, "Cleared reference object of '%s'.", self.name)
        self.opsys._auto_check_status("MajorValueChanges")

    @property
    def inside_object(self) -> Union["NscObject", None]:
        """The :class:`.NscObject` that this NSC object is inside of, if any.

        When setting this property, the value can be given as:
            - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
            - a string representing the object name (for example, "Front Lens")
            - an integer object number (1-based indexing)
        """
        ref_objnum = int(self.TheNCERow.InsideOf)
        if ref_objnum < 0:
            ref_objnum = self.number + ref_objnum
        return self.opsys[ref_objnum] if ref_objnum else None

    @inside_object.setter
    def inside_object(self, value: Union["NscObject", int, str, None]):
        if isinstance(value, NscObject):
            ref_objnum = value.number
        elif isinstance(value, str):
            ref_objnum = self.opsys[value].number
        else:
            ref_objnum = value or 0

        ref_objnum = int(ref_objnum)
        if ref_objnum > self.number:
            raise ValueError("Inside object must have a lower object number than this object.")

        self.TheNCERow.InsideOf = ref_objnum
        if ref_objnum != 0:
            logdetail(logger, "Flagged '%s' as inside object: %s", self.name, self.opsys[ref_objnum].description)
        else:
            logdetail(logger, "Cleared inside object of '%s'.", self.name)
        self.opsys._auto_check_status("MajorValueChanges")

    @property
    def x(self) -> PositionParameter:
        """Position along the x-axis, in the local coordinate system."""
        return self._x

    @x.setter
    def x(self, value: ConvertableToRealScalarQuantityTy):
        self._x.value = value

    @property
    def y(self) -> PositionParameter:
        """Position along the y-axis, in the local coordinate system."""
        return self._y

    @y.setter
    def y(self, value: ConvertableToRealScalarQuantityTy):
        self._y.value = value

    @property
    def z(self) -> PositionParameter:
        """Position along the z-axis, in the local coordinate system."""
        return self._z

    @z.setter
    def z(self, value: ConvertableToRealScalarQuantityTy):
        self._z.value = value

    @property
    def tx(self) -> TiltParameter:
        """Tilt angle about the x-axis, in the local coordinate system."""
        return self._tx

    @tx.setter
    def tx(self, value: ConvertableToRealScalarQuantityTy):
        self._tx.value = value

    @property
    def ty(self) -> TiltParameter:
        """Tilt angle about the y-axis, in the local coordinate system."""
        return self._ty

    @ty.setter
    def ty(self, value: ConvertableToRealScalarQuantityTy):
        self._ty.value = value

    @property
    def tz(self) -> TiltParameter:
        """Tilt angle about the z-axis, in the local coordinate system."""
        return self._tz

    @tz.setter
    def tz(self, value: ConvertableToRealScalarQuantityTy):
        self._tz.value = value

    @property
    def TheNCERow(self):
        """The underlying NCE row object.

        Type: ``ZOSAPI.Editors.NCE.INCERow``
        """
        return self.TheRow

    # fmt: off
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.NullObject, "NullObject"]) -> "NullObject": ...
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.StandardLens, "StandardLens"]) -> "StandardLensObject": ...
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.StandardSurface, "StandardSurface"]) -> "StandardSurfaceObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.StopElliptical, "StopElliptical"]) -> "StopEllipticalObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.StopRectangular, "StopRectangular"]) -> "StopRectangularObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceDiffractive, "SourceDiffractive"]) -> "SourceDiffractiveObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceDiode, "SourceDiode"]) -> "SourceDiodeObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceDLL, "SourceDLL"]) -> "SourceDLLObject": ...
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceEllipse, "SourceEllipse"]) -> "SourceEllipseObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceEULUMDATFile, "SourceEULUMDATFile"]) -> "SourceEULUMDATFileObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceFilament, "SourceFilament"]) -> "SourceFilamentObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceFile, "SourceFile"]) -> "SourceFileObject": ...
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceGaussian, "SourceGaussian"]) -> "SourceGaussianObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceIESNAFile, "SourceIESNAFile"]) -> "SourceIESNAFileObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceImported, "SourceImported"]) -> "SourceImportedObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourcePoint, "SourcePoint"]) -> "SourcePointObject": ...
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceRadial, "SourceRadial"]) -> "SourceRadialObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceRay, "SourceRay"]) -> "SourceRayObject": ...
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceObject, "SourceObject"]) -> "SourceReferenceObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceRectangle, "SourceRectangle"]) -> "SourceRectangleObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceTube, "SourceTube"]) -> "SourceTubeObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceTwoAngle, "SourceTwoAngle"]) -> "SourceTwoAngleObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceVolumeCylindrical, "SourceVolumeCylindrical"]) -> "SourceVolumeCylindricalObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceVolumeElliptical, "SourceVolumeElliptical"]) -> "SourceVolumeEllipseObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.SourceVolumeRectangular, "SourceVolumeRectangular"]) -> "SourceVolumeRectangularObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.DetectorRectangle, "DetectorRectangle"]) -> "DetectorRectangleObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.DetectorColor, "DetectorColor"]) -> "DetectorColorObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.DetectorPolar, "DetectorPolar"]) -> "DetectorPolarObject": ... # noqa: E501
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.Annulus, "Annulus"]) -> "AnnulusObject": ...
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.Ellipse, "Ellipse"]) -> "EllipseObject": ...
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.Rectangle, "Rectangle"]) -> "RectangleObject": ...
    @overload
    def infer_as(self, obj_type: Literal[NscObjectType.Triangle, "Triangle"]) -> "TriangleObject": ...
    @overload
    def infer_as(self, obj_type: "_Ty_ProxyNscObjectTypes") -> "ProxyNscObject": ...
    # fmt: on

    def infer_as(self, obj_type: NscObjectType | str):  # pyright: ignore[reportInconsistentOverload]
        """Infer this NSC object as a more specific object type, if possible.

        This does not change the underlying object type or class of this NSC object, it only returns the
        object itself with no modifications or any other operations. It primarily exists as a convenience method
        for type hinting purposes. For example, if you have a NSC object that you know is actually a
        :class:`.StopEllipticalObject` but is currently typed as a :class:`.NscObject`, you can call
        ``obj.infer_as(zmx.NscObjectType.StopElliptical)`` to get an object of type :class:`.StopEllipticalObject`
        which will have the appropriate type hints for stop-elliptical-specific parameters and methods.

        Parameters
        ----------
        obj_type : :class:`.NscObjectType` | str
            The object type to infer as.

        Returns
        -------
        object : :class:`.NscObject`
            This NSC object (`self`), but with type hints corresponding to the inferred object type.
        """
        return self

    # fmt: off
    @overload
    def change_type(self, new_type: Literal[NscObjectType.NullObject, "NullObject"]) -> "NullObject": ...
    @overload
    def change_type(self, new_type: Literal[NscObjectType.StandardLens, "StandardLens"]) -> "StandardLensObject": ...
    @overload
    def change_type(self, new_type: Literal[NscObjectType.StandardSurface, "StandardSurface"]) -> "StandardSurfaceObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.StopElliptical, "StopElliptical"]) -> "StopEllipticalObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.StopRectangular, "StopRectangular"]) -> "StopRectangularObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceDiffractive, "SourceDiffractive"]) -> "SourceDiffractiveObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceDiode, "SourceDiode"]) -> "SourceDiodeObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceDLL, "SourceDLL"]) -> "SourceDLLObject": ...
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceEllipse, "SourceEllipse"]) -> "SourceEllipseObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceEULUMDATFile, "SourceEULUMDATFile"]) -> "SourceEULUMDATFileObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceFilament, "SourceFilament"]) -> "SourceFilamentObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceFile, "SourceFile"]) -> "SourceFileObject": ...
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceGaussian, "SourceGaussian"]) -> "SourceGaussianObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceIESNAFile, "SourceIESNAFile"]) -> "SourceIESNAFileObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceImported, "SourceImported"]) -> "SourceImportedObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourcePoint, "SourcePoint"]) -> "SourcePointObject": ...
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceRadial, "SourceRadial"]) -> "SourceRadialObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceRay, "SourceRay"]) -> "SourceRayObject": ...
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceObject, "SourceObject"]) -> "SourceReferenceObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceRectangle, "SourceRectangle"]) -> "SourceRectangleObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceTube, "SourceTube"]) -> "SourceTubeObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceTwoAngle, "SourceTwoAngle"]) -> "SourceTwoAngleObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceVolumeCylindrical, "SourceVolumeCylindrical"]) -> "SourceVolumeCylindricalObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceVolumeElliptical, "SourceVolumeElliptical"]) -> "SourceVolumeEllipseObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.SourceVolumeRectangular, "SourceVolumeRectangular"]) -> "SourceVolumeRectangularObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.DetectorRectangle, "DetectorRectangle"]) -> "DetectorRectangleObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.DetectorColor, "DetectorColor"]) -> "DetectorColorObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.DetectorPolar, "DetectorPolar"]) -> "DetectorPolarObject": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[NscObjectType.Annulus, "Annulus"]) -> "AnnulusObject": ...
    @overload
    def change_type(self, new_type: Literal[NscObjectType.Ellipse, "Ellipse"]) -> "EllipseObject": ...
    @overload
    def change_type(self, new_type: Literal[NscObjectType.Rectangle, "Rectangle"]) -> "RectangleObject": ...
    @overload
    def change_type(self, new_type: Literal[NscObjectType.Triangle, "Triangle"]) -> "TriangleObject": ...
    @overload
    def change_type(self, new_type: "_Ty_ProxyNscObjectTypes") -> "ProxyNscObject": ...
    @overload
    def change_type(self, new_type: NscObjectType | str) -> "NscObject": ...
    # fmt: on

    def change_type(self, new_type: NscObjectType | str):  # pyright: ignore[reportInconsistentOverload]
        """Change the NSC object type of this object.

        .. note::

            This will dynamically change the class of the instance to the type corresponding
            to the new object type. For example, if ``obj`` is a :class:`.NullObject` instance,
            and you call ``obj.change_type(zmx.NscObjectType.StandardLens)`` then ``obj`` will
            become a :class:`.StandardLensObject` instance on completion of the call.

        Parameters
        ----------
        new_type : :class:`.NscObjectType` | str
            The object type to change to.

        Returns
        -------
        object : :class:`.NscObject`
            This NSC object, with the type changed to the new object type.

        See Also
        --------
        :meth:`.temp_change_type`
            For changing the object type temporarily within a context managed block.
        """
        from ._mapper import get_nsc_object_class

        if isinstance(new_type, str):
            new_type = NscObjectType[new_type]

        old_type = self.obj_type
        if old_type == new_type:
            warnings.warn(f"Object {self.name} is already of type {new_type.name}")
        else:
            Row = self.TheNCERow
            if Row.ChangeType(Row.GetObjectTypeSettings(type(Row.Type)(new_type.value))):
                old_param_names = set(self._param_metadata.keys())
                self.__class__ = get_nsc_object_class(new_type)  # pyright: ignore[reportAttributeAccessIssue]
                self._init_params(old_param_names=old_param_names)
                logdetail(logger, "Changed type of object '%s' from %s -> %s", self.name, old_type.name, new_type.name)
                self._on_type_change()
                if hasattr(self, "_faces"):
                    self._faces.refresh()
            else:
                raise RuntimeError(f"Failed to change object '{self.name}' to type {new_type.name}!")

        return self

    # fmt: off
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.NullObject, "NullObject"]) -> Generator["NullObject", None, None]: ...  # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.StandardLens, "StandardLens"]) -> Generator["StandardLensObject", None, None]: ...  # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.StandardSurface, "StandardSurface"]) -> Generator["StandardSurfaceObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.StopElliptical, "StopElliptical"]) -> Generator["StopEllipticalObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.StopRectangular, "StopRectangular"]) -> Generator["StopRectangularObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceDiffractive, "SourceDiffractive"]) -> Generator["SourceDiffractiveObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceDiode, "SourceDiode"]) -> Generator["SourceDiodeObject", None, None]: ...  # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceDLL, "SourceDLL"]) -> Generator["SourceDLLObject", None, None]: ...  # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceEllipse, "SourceEllipse"]) -> Generator["SourceEllipseObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceEULUMDATFile, "SourceEULUMDATFile"]) -> Generator["SourceEULUMDATFileObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceFilament, "SourceFilament"]) -> Generator["SourceFilamentObject", None, None]: ...  # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceFile, "SourceFile"]) -> Generator["SourceFileObject", None, None]: ...  # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceGaussian, "SourceGaussian"]) -> Generator["SourceGaussianObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceIESNAFile, "SourceIESNAFile"]) -> Generator["SourceIESNAFileObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceImported, "SourceImported"]) -> Generator["SourceImportedObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourcePoint, "SourcePoint"]) -> Generator["SourcePointObject", None, None]: ...  # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceRadial, "SourceRadial"]) -> Generator["SourceRadialObject", None, None]: ...  # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceRay, "SourceRay"]) -> Generator["SourceRayObject", None, None]: ...  # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceObject, "SourceObject"]) -> Generator["SourceReferenceObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceRectangle, "SourceRectangle"]) -> Generator["SourceRectangleObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceTube, "SourceTube"]) -> Generator["SourceTubeObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceTwoAngle, "SourceTwoAngle"]) -> Generator["SourceTwoAngleObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceVolumeCylindrical, "SourceVolumeCylindrical"]) -> Generator["SourceVolumeCylindricalObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceVolumeElliptical, "SourceVolumeElliptical"]) -> Generator["SourceVolumeEllipseObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.SourceVolumeRectangular, "SourceVolumeRectangular"]) -> Generator["SourceVolumeRectangularObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.DetectorRectangle, "DetectorRectangle"]) -> Generator["DetectorRectangleObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.DetectorColor, "DetectorColor"]) -> Generator["DetectorColorObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.DetectorPolar, "DetectorPolar"]) -> Generator["DetectorPolarObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.Annulus, "Annulus"]) -> Generator["AnnulusObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.Ellipse, "Ellipse"]) -> Generator["EllipseObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.Rectangle, "Rectangle"]) -> Generator["RectangleObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[NscObjectType.Triangle, "Triangle"]) -> Generator["TriangleObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: "_Ty_ProxyNscObjectTypes") -> Generator["ProxyNscObject", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: NscObjectType | str) -> Generator["NscObject", None, None]: ... # noqa: E501
    # fmt: on

    @contextmanager
    def temp_change_type(self, new_type: NscObjectType | str):
        """Temporarily change the NSC object type of this object within a context manager.

        Parameters
        ----------
        new_type : :class:`.NscObjectType` | str
            The new type to temporarily change to.

        Yields
        ------
        object : :class:`.NscObject`
            This NSC object, with the type temporarily changed to the new object type.

        See Also
        --------
        :meth:`.change_type`
            For changing the object type.
        """
        orig_type = self.obj_type
        orig_data = self.getdata()
        try:
            yield self.change_type(new_type)
        finally:
            self.change_type(orig_type)
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", category=UserWarning)
                self.setdata(orig_data)

    def colocate_to(self, other: Union["NscObject", str, int]):
        """Colocate this object to another NSC object.

        This sets the position and orientation of this object to match that of the other
        specified object.

        .. note::

            This is intended as a "one-off" operation to quickly set the position and orientation
            of an object to match another. If the other object is moved later, this object will not
            follow. To have this object follow another, set the :attr:`.ref_object` property
            instead.

        Parameters
        ----------
        other : :class:`.NscObject` | str | int
            The other NSC object, or its name or number, to which to colocate this object.

            This can be given as:
                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Front Lens")
                - an integer object number (1-based indexing)
        """
        if isinstance(other, NscObject):
            other_obj = other
        elif isinstance(other, str):
            other_obj = self.opsys[other]
        else:
            other_obj = self.opsys[int(other)]

        if self.ref_object is not None:
            self.ref_object = None
            logger.warning(f"Removed reference object from '{self.name}' to allow colocating.")

        R, p = other_obj.global_transform
        self.x, self.y, self.z = p.m
        with tighten_log_level(logging.WARNING):  # suppress info logs from set_tilt_from_rotation
            self.set_tilt_from_rotation(R)

        logger.info(
            f"Colocated '{self.name}' to '{other_obj.name}' at:\n"
            f"    (x, y, z) = ({self.x.value:~P}, {self.y.value:~P}, {self.z.value:~P})\n"
            f"    (tx, ty, tz) = ({self.tx.value:~P}, {self.ty.value:~P}, {self.tz.value:~P})"
        )

    def reload(self) -> bool:
        """Reload the data file(s) that this NSC object depends on.

        Returns
        -------
        was_reloaded : bool
            Whether the reload operation was performed. If ``False``, then this NSC object type does not
            support reloading, and no operation was performed.
        """
        if not self._supports_reloading:
            logger.warning(f"Reloading is not supported for objects of type '{self.obj_type.name}', so doing nothing.")
        else:
            self.opsys.NCE.ReloadObject(self.number)
        return self._supports_reloading

    def remove_material(self):
        """Remove the material applied to the surface."""
        self.material.clear()

    def set_tilt_from_rotation(self, R: DoubleArrayTy) -> DoubleArrayQuantityTy:
        """Set the tilt parameters from a rotation matrix.

        Parameters
        ----------
        R : :class:`~numpy.ndarray`
            A 3x3 rotation matrix, e.g., as returned by :attr:`.Component.global_rotation`.

        Returns
        -------
        tilts : :class:`pint.Quantity`[:class:`~numpy.ndarray`]
            The set of tilt angles (tx, ty, tz) in degrees.
        """
        if not isinstance(R, np.ndarray):
            R = np.asarray(R, dtype=np.float64)
        if not R.shape == (3, 3):
            raise ValueError("Rotation matrix must be 3x3.")

        self.tx = math.degrees(math.atan2(-1 * R[1, 2], R[2, 2]))
        self.ty = math.degrees(math.asin(R[0, 2]))
        self.tz = math.degrees(math.atan2(-1 * R[0, 1], R[0, 0]))

        logger.info(
            f"Set tilts of '{self.name}' to (tx, ty, tz) = "
            f"({self.tx.value:~P}, {self.ty.value:~P}, {self.tz.value:~P})"
        )
        return Quantity([self.tx.value.m, self.ty.value.m, self.tz.value.m], "deg")


@dataclass(init=False, frozen=True)
class ProxyNscObjectData(NscObjectData):
    """Data associated with a not-yet-implemented NSC object class."""

    data_type: NscObjectType
    """The type of the NSC object."""
    proxy_data: dict[str, Any] = field(default_factory=dict)
    """Dictionary of data specific to this NSC object type."""

    def __init__(self, data_type: NscObjectType, proxy_data: dict[str, Any], **kwargs):
        """Initialize the proxy NSC object data.

        Parameters
        ----------
        data_type : :class:`.NscObjectType`
            The type of the NSC object.

        proxy_data : dict[str, Any]
            Dictionary of data specific to this NSC object type.

        **kwargs
            Additional keyword arguments passed to the base class initializer.
        """
        super().__init__(**kwargs)
        object.__setattr__(self, "data_type", data_type)
        object.__setattr__(self, "proxy_data", proxy_data)


class ProxyNscObject(NscObject[ProxyNscObjectData]):
    """A proxy NSC object class for objects that are not yet implemented.

    This allows for the creation of NSC objects for all object types, even if a specific object class has not
    yet been implemented for a given NSC object type. The proxy NSC object will have limited functionality, but
    can be used for basic operations such as changing object types and accessing common properties.
    """

    data_class_type = ProxyNscObjectData

    def __getattr__(self, name: str):
        """Redirect attribute access to the underlying data."""
        if name == "TheData":
            return super().__getattribute__(name)
        TheData = self.TheData
        if hasattr(TheData, name):
            return getattr(TheData, name)
        raise AttributeError(f"'{self.__class__.__name__}' object data has no attribute '{name}'")

    def __setattr__(self, key, value):
        """Redirect attribute setting to the underlying data."""
        if not key.startswith("_") and hasattr(self.TheData, key):
            setattr(self.TheData, key, value_magnitude(value))
            logdetail(logger, "Set attribute '%s' on data of proxy NSC object '%s' to: %s", key, self.name, value)
        else:
            return super().__setattr__(key, value)

    def _skip_setdata_member(self, name: str) -> bool:
        return super()._skip_setdata_member(name) or name == "data_type"

    @property
    def proxy_data(self) -> dict[str, Any]:
        """Dictionary of proxy data specific to this NSC object type."""
        exclude = ("Type", "Row", "IsValid", "Id")
        TheData = self.TheData
        return {
            key: getattr(TheData, key)
            for key in dir(TheData)
            if key[0].isupper() and "Cell" not in key and not callable(getattr(TheData, key)) and key not in exclude
        }

    @proxy_data.setter
    def proxy_data(self, new_proxy_data: dict[str, Any]):
        TheData = self.TheData
        for key, value in new_proxy_data.items():
            if hasattr(TheData, key):
                setattr(TheData, key, value_magnitude(value))
                logdetail(logger, "Set proxy data attribute '%s' on NSC object '%s' to: %s", key, self.name, value)
            else:
                warnings.warn(
                    f"Proxy data for NSC object type {self.data_type} has no attribute '{key}', ignoring this item."
                )
