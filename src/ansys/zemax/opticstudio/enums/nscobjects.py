# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Enums for non-sequential objects."""

from enum import auto
from typing import Literal

from .base import VersionedEnum


class NscObjectType(VersionedEnum):
    """Available non-sequential object types."""

    AnnularAsphericLens = 0
    AnnularAxialLens = auto()
    AnnularVolume = auto()
    Annulus = auto()
    Array = auto()
    ArrayRing = auto()
    AsphericSurface = auto()
    AsphericSurface2 = auto()
    AxiconSurface = auto()
    BiconicLens = auto()
    BiconicSurface = auto()
    BiconicZernike = auto()
    BiconicZernikeSurface = auto()
    Binary1 = auto()
    Binary2 = auto()
    Binary2A = auto()
    Boolean = auto()
    BooleanCAD = Boolean
    CADAssemblyAutodeskInventor = auto()
    CADAssemblyCreoParametric = auto()
    CADAssemblySolidWorks = auto()
    CADPartAutodeskInventor = auto()
    CADPartCreoParametric = auto()
    CADPartSolidWorks = auto()
    CADPartSTEPIGESSAT = auto()
    CADPartSTL = auto()
    CADPartZPD = auto()
    Cone = auto()
    CPC = auto()
    CPCRectangular = auto()
    CylinderPipe = auto()
    CylinderVolume = auto()
    Cylinder2Pipe = auto()
    Cylinder2Volume = auto()
    DetectorColor = auto()
    DetectorPolar = auto()
    DetectorRectangle = auto()
    DetectorSurface = auto()
    DetectorVolume = auto()
    DiffractionGrating = auto()
    DualBEFSurface = auto()
    Ellipse = auto()
    EllipticalVolume = auto()
    EvenAsphereLens = auto()
    ExtendedOddAsphereLens = auto()
    ExtendedPolynomialLens = auto()
    ExtendedPolynomialSurface = auto()
    Extruded = auto()
    FacetedSurface = auto()
    FreeformZ = auto()
    Fresnel1 = auto()
    Fresnel2 = auto()
    GridSagLens = auto()
    GridSagSurface = auto()
    GridSagFrontBack = auto()
    HexagonalLensletArray = auto()
    HologramLens = auto()
    HologramSurface = auto()
    JonesMatrix = auto()
    LensletArray1 = auto()
    LensletArray2 = auto()
    MEMS = auto()
    NullObject = auto()
    OddAsphereLens = auto()
    ParaxialLens = auto()
    PolygonObject = auto()
    RayRotator = auto()
    RectangularCorner = auto()
    Rectangle = auto()
    RectangularPipe = auto()
    RectangularPipeGrating = auto()
    RectangularRoof = auto()
    RectangularTorusSurface = auto()
    RectangularTorusVolume = auto()
    RectangularVolume = auto()
    RectangularVolumeGrating = auto()
    ReverseRadianceDetector = auto()
    ReverseRadianceTarget = auto()
    Slide = auto()
    SourceDiffractive = auto()
    SourceDiode = auto()
    SourceDLL = auto()
    SourceEllipse = auto()
    SourceEULUMDATFile = auto()
    SourceFilament = auto()
    SourceFile = auto()
    SourceGaussian = auto()
    SourceIESNAFile = auto()
    SourceImported = auto()
    SourceObject = auto()
    SourcePoint = auto()
    SourceRadial = auto()
    SourceRay = auto()
    SourceRectangle = auto()
    SourceTube = auto()
    SourceTwoAngle = auto()
    SourceVolumeCylindrical = auto()
    SourceVolumeElliptical = auto()
    SourceVolumeRectangular = auto()
    Sphere = auto()
    StandardLens = auto()
    StandardSurface = auto()
    Swept = auto()
    TabulatedFactedRadial = auto()
    TabulatedFactedToroid = auto()
    TabulatedFrenselRadial = auto()
    ToroidalHologram = auto()
    ToroidalLens = auto()
    ToroidalSurface = auto()
    ToroidalSurfaceOddASphere = auto()
    TorusSurface = auto()
    TorusVolume = auto()
    TriangularCorner = auto()
    Triangle = auto()
    UserDefinedObject = auto()
    WolterSurface = auto()
    ZernikeSurface = auto()
    BooleanNative = auto()
    CompoundLens = auto()
    QTypeAsphereSurface = auto()
    OffAxisMirror = auto()
    StopElliptical = auto()
    StopRectangular = auto()

    @staticmethod
    def get_version_constraints():
        """Retrieve a map of enum member names to their minimum required AZOS versions."""
        return {
            "OffAxisMirror": ("24R2", None),
            "StopElliptical": ("25R2.02", "PremiumEdition"),
            "StopRectangular": ("25R2.02", "PremiumEdition"),
        }


class FaceIsType(VersionedEnum):
    """Behavior for a non-sequential object face."""

    ObjectDefault = 0
    Reflective = 1
    Absorbing = 2


class ObjectScatteringTypes(VersionedEnum):
    """Scatter models available for a non-sequential object face."""

    Lambertian = 1
    Gaussian = 2
    ABg = 3
    ABgFile = 4
    BSDF = 5
    ISScatterCatalog = 6
    User = 7


# fmt: off

# TODO (sjr) Remove corresponding literals here when the NSC object class has been wrapped
_Ty_ProxyNscObjectTypes = Literal[
    NscObjectType.AnnularAsphericLens, "AnnularAsphericLens",
    NscObjectType.AnnularAxialLens, "AnnularAxialLens",
    NscObjectType.AnnularVolume, "AnnularVolume",
    NscObjectType.Array, "Array",
    NscObjectType.ArrayRing, "ArrayRing",
    NscObjectType.AsphericSurface, "AsphericSurface",
    NscObjectType.AsphericSurface2, "AsphericSurface2",
    NscObjectType.AxiconSurface, "AxiconSurface",
    NscObjectType.BiconicLens, "BiconicLens",
    NscObjectType.BiconicSurface, "BiconicSurface",
    NscObjectType.BiconicZernike, "BiconicZernike",
    NscObjectType.BiconicZernikeSurface, "BiconicZernikeSurface",
    NscObjectType.Binary1, "Binary1",
    NscObjectType.Binary2, "Binary2",
    NscObjectType.Binary2A, "Binary2A",
    NscObjectType.Boolean, "Boolean",
    NscObjectType.BooleanCAD, "BooleanCAD",
    NscObjectType.CADAssemblyAutodeskInventor, "CADAssemblyAutodeskInventor",
    NscObjectType.CADAssemblyCreoParametric, "CADAssemblyCreoParametric",
    NscObjectType.CADAssemblySolidWorks, "CADAssemblySolidWorks",
    NscObjectType.CADPartAutodeskInventor, "CADPartAutodeskInventor",
    NscObjectType.CADPartCreoParametric, "CADPartCreoParametric",
    NscObjectType.CADPartSolidWorks, "CADPartSolidWorks",
    NscObjectType.CADPartSTEPIGESSAT, "CADPartSTEPIGESSAT",
    NscObjectType.CADPartSTL, "CADPartSTL",
    NscObjectType.CADPartZPD, "CADPartZPD",
    NscObjectType.Cone, "Cone",
    NscObjectType.CPC, "CPC",
    NscObjectType.CPCRectangular, "CPCRectangular",
    NscObjectType.CylinderPipe, "CylinderPipe",
    NscObjectType.CylinderVolume, "CylinderVolume",
    NscObjectType.Cylinder2Pipe, "Cylinder2Pipe",
    NscObjectType.Cylinder2Volume, "Cylinder2Volume",
    NscObjectType.DetectorSurface, "DetectorSurface",
    NscObjectType.DetectorVolume, "DetectorVolume",
    NscObjectType.DiffractionGrating, "DiffractionGrating",
    NscObjectType.DualBEFSurface, "DualBEFSurface",
    NscObjectType.EllipticalVolume, "EllipticalVolume",
    NscObjectType.EvenAsphereLens, "EvenAsphereLens",
    NscObjectType.ExtendedOddAsphereLens, "ExtendedOddAsphereLens",
    NscObjectType.ExtendedPolynomialLens, "ExtendedPolynomialLens",
    NscObjectType.ExtendedPolynomialSurface, "ExtendedPolynomialSurface",
    NscObjectType.Extruded, "Extruded",
    NscObjectType.FacetedSurface, "FacetedSurface",
    NscObjectType.FreeformZ, "FreeformZ",
    NscObjectType.Fresnel1, "Fresnel1",
    NscObjectType.Fresnel2, "Fresnel2",
    NscObjectType.GridSagLens, "GridSagLens",
    NscObjectType.GridSagSurface, "GridSagSurface",
    NscObjectType.GridSagFrontBack, "GridSagFrontBack",
    NscObjectType.HexagonalLensletArray, "HexagonalLensletArray",
    NscObjectType.HologramLens, "HologramLens",
    NscObjectType.HologramSurface, "HologramSurface",
    NscObjectType.JonesMatrix, "JonesMatrix",
    NscObjectType.LensletArray1, "LensletArray1",
    NscObjectType.LensletArray2, "LensletArray2",
    NscObjectType.MEMS, "MEMS",
    NscObjectType.OddAsphereLens, "OddAsphereLens",
    NscObjectType.ParaxialLens, "ParaxialLens",
    NscObjectType.PolygonObject, "PolygonObject",
    NscObjectType.RayRotator, "RayRotator",
    NscObjectType.RectangularCorner, "RectangularCorner",
    NscObjectType.RectangularPipe, "RectangularPipe",
    NscObjectType.RectangularPipeGrating, "RectangularPipeGrating",
    NscObjectType.RectangularRoof, "RectangularRoof",
    NscObjectType.RectangularTorusSurface, "RectangularTorusSurface",
    NscObjectType.RectangularTorusVolume, "RectangularTorusVolume",
    NscObjectType.RectangularVolume, "RectangularVolume",
    NscObjectType.RectangularVolumeGrating, "RectangularVolumeGrating",
    NscObjectType.ReverseRadianceDetector, "ReverseRadianceDetector",
    NscObjectType.ReverseRadianceTarget, "ReverseRadianceTarget",
    NscObjectType.Slide, "Slide",
    NscObjectType.SourceDiffractive, "SourceDiffractive",
    NscObjectType.SourceDiode, "SourceDiode",
    NscObjectType.SourceDLL, "SourceDLL",
    NscObjectType.SourceEULUMDATFile, "SourceEULUMDATFile",
    NscObjectType.SourceFilament, "SourceFilament",
    NscObjectType.SourceFile, "SourceFile",
    NscObjectType.SourceGaussian, "SourceGaussian",
    NscObjectType.SourceIESNAFile, "SourceIESNAFile",
    NscObjectType.SourceImported, "SourceImported",
    NscObjectType.SourceObject, "SourceObject",
    NscObjectType.SourceRadial, "SourceRadial",
    NscObjectType.SourceRay, "SourceRay",
    NscObjectType.SourceRectangle, "SourceRectangle",
    NscObjectType.SourceTube, "SourceTube",
    NscObjectType.SourceTwoAngle, "SourceTwoAngle",
    NscObjectType.SourceVolumeCylindrical, "SourceVolumeCylindrical",
    NscObjectType.SourceVolumeRectangular, "SourceVolumeRectangular",
    NscObjectType.Sphere, "Sphere",
    NscObjectType.Swept, "Swept",
    NscObjectType.TabulatedFactedRadial, "TabulatedFactedRadial",
    NscObjectType.TabulatedFactedToroid, "TabulatedFactedToroid",
    NscObjectType.TabulatedFrenselRadial, "TabulatedFrenselRadial",
    NscObjectType.ToroidalHologram, "ToroidalHologram",
    NscObjectType.ToroidalLens, "ToroidalLens",
    NscObjectType.ToroidalSurface, "ToroidalSurface",
    NscObjectType.ToroidalSurfaceOddASphere, "ToroidalSurfaceOddASphere",
    NscObjectType.TorusSurface, "TorusSurface",
    NscObjectType.TorusVolume, "TorusVolume",
    NscObjectType.TriangularCorner, "TriangularCorner",
    NscObjectType.UserDefinedObject, "UserDefinedObject",
    NscObjectType.WolterSurface, "WolterSurface",
    NscObjectType.ZernikeSurface, "ZernikeSurface",
    NscObjectType.BooleanNative, "BooleanNative",
    NscObjectType.CompoundLens, "CompoundLens",
    NscObjectType.QTypeAsphereSurface, "QTypeAsphereSurface",
    NscObjectType.OffAxisMirror, "OffAxisMirror",
]
# fmt: on
