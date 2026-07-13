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

"""Enums for File Manager."""

from enum import Enum, auto
from typing import Literal

_TY_KNOWN_FOLDERS = Literal[
    "Unknown",
    "Project",
    "ABgData",
    "BlackBoxes",
    "Coatings",
    "Configs",
    "DllBulkScatter",
    "DllDiffractive",
    "DllGradientIndex",
    "DllObjects",
    "DllPhysicalOptics",
    "DllSources",
    "DllSurfaceScatter",
    "DllSurfaces",
    "Extend",
    "GlassCat",
    "ImaFiles",
    "Macros",
    "MeritFunction",
    "Miscellaneous",
    "ObjectsApertures2",
    "ObjectsCadFiles",
    "ObjectsCreoParametricFiles",
    "ObjectsGridFiles",
    "ObjectsInventorFiles",
    "ObjectsPartDesignerObjects",
    "ObjectsPhosphorsAndFluorescenceFiles",
    "ObjectsPolygonObjects",
    "ObjectsStopFiles",
    "ObjectsSolidWorksFiles",
    "ObjectsSourcesEulumdat",
    "ObjectsSourcesIesna",
    "ObjectsSourcesRadiantSourceModelFiles",
    "ObjectsSourcesSourceFiles",
    "ObjectsSourcesSpectrumFiles",
    "ObjectsTabulatedObjects",
    "PopBeamFiles",
    "Profiles",
    "ScatterData",
    "Tolerance",
    "Udo",
    "ZosApiExtensions",
    "ZosApiOperands",
    "ZosApiUserAnalysis",
    "DllBirefringence",
]


class FileSource(Enum):
    """The source location of a file managed by the File Manager."""

    Unknown = -1
    Project = auto()
    Root = auto()


class KnownFolder(Enum):
    """Known folder locations within an OpticStudio installation."""

    Unknown = -1
    Project = auto()
    ABgData = auto()
    BlackBoxes = auto()
    Coatings = auto()
    Configs = auto()
    DllBulkScatter = auto()
    DllDiffractive = auto()
    DllGradientIndex = auto()
    DllObjects = auto()
    DllPhysicalOptics = auto()
    DllSources = auto()
    DllSurfaceScatter = auto()
    DllSurfaces = auto()
    Extend = auto()
    GlassCat = auto()
    ImaFiles = auto()
    Macros = auto()
    MeritFunction = auto()
    Miscellaneous = auto()
    ObjectsApertures2 = auto()
    ObjectsCadFiles = auto()
    ObjectsCreoParametricFiles = auto()
    ObjectsGridFiles = auto()
    ObjectsInventorFiles = auto()
    ObjectsPartDesignerObjects = auto()
    ObjectsPhosphorsAndFluorescenceFiles = auto()
    ObjectsPolygonObjects = auto()
    ObjectsStopFiles = auto()
    ObjectsSolidWorksFiles = auto()
    ObjectsSourcesEulumdat = auto()
    ObjectsSourcesIesna = auto()
    ObjectsSourcesRadiantSourceModelFiles = auto()
    ObjectsSourcesSourceFiles = auto()
    ObjectsSourcesSpectrumFiles = auto()
    ObjectsTabulatedObjects = auto()
    PopBeamFiles = auto()
    Profiles = auto()
    ScatterData = auto()
    Tolerance = auto()
    Udo = auto()
    ZosApiExtensions = auto()
    ZosApiOperands = auto()
    ZosApiUserAnalysis = auto()
    DllBirefringence = auto()

    @staticmethod
    def to_path(val) -> str:
        """Convert a :class:`.KnownFolder` value to its corresponding filesystem path.

        Parameters
        ----------
        val : :class:`.KnownFolder`
            The known folder member to convert.

        Returns
        -------
        path : str
            The relative path string corresponding to the known folder.

        Raises
        ------
        ValueError
            If ``val`` is not a recognised :class:`.KnownFolder` member.
        """
        match val:
            case KnownFolder.Unknown:
                return "/"
            case KnownFolder.Project:
                return "/"
            case KnownFolder.ABgData:
                return "/ABg_Data"
            case KnownFolder.BlackBoxes:
                return "/BlackBoxes"
            case KnownFolder.Coatings:
                return "/Coatings"
            case KnownFolder.Configs:
                return "/Configs"
            case KnownFolder.DllBulkScatter:
                return "/DLL/BulkScatter"
            case KnownFolder.DllDiffractive:
                return "/DLL/Diffractive"
            case KnownFolder.DllGradientIndex:
                return "/DLL/GradientIndex"
            case KnownFolder.DllObjects:
                return "/DLL/Objects"
            case KnownFolder.DllPhysicalOptics:
                return "/DLL/PhysicalOptics"
            case KnownFolder.DllSources:
                return "/DLL/Sources"
            case KnownFolder.DllSurfaceScatter:
                return "/DLL/SurfaceScatter"
            case KnownFolder.DllSurfaces:
                return "/DLL/Surfaces"
            case KnownFolder.Extend:
                return "/Extend"
            case KnownFolder.GlassCat:
                return "/Glasscat"
            case KnownFolder.ImaFiles:
                return "/IMAFiles"
            case KnownFolder.Macros:
                return "/Macros"
            case KnownFolder.MeritFunction:
                return "/MeritFunction"
            case KnownFolder.Miscellaneous:
                return "/Miscellaneous"
            case KnownFolder.ObjectsApertures2:
                return "/Objects/Apertures"
            case KnownFolder.ObjectsCadFiles:
                return "/Objects/CAD Files"
            case KnownFolder.ObjectsCreoParametricFiles:
                return "/Objects/Creo Parametric Files"
            case KnownFolder.ObjectsGridFiles:
                return "/Objects/Grid Files"
            case KnownFolder.ObjectsInventorFiles:
                return "/Objects/Inventor Files"
            case KnownFolder.ObjectsPartDesignerObjects:
                return "/Objects/Part Designer Objects"
            case KnownFolder.ObjectsPhosphorsAndFluorescenceFiles:
                return "/Objects/Phosphors and Fluorescence Files"
            case KnownFolder.ObjectsPolygonObjects:
                return "/Objects/Polygon Objects"
            case KnownFolder.ObjectsStopFiles:
                return "/Objects/STOP Files"
            case KnownFolder.ObjectsSolidWorksFiles:
                return "/Objects/SolidWorks Files"
            case KnownFolder.ObjectsSourcesEulumdat:
                return "/Objects/Sources/EULUMDAT"
            case KnownFolder.ObjectsSourcesIesna:
                return "/Objects/Sources/IESNA"
            case KnownFolder.ObjectsSourcesRadiantSourceModelFiles:
                return "/Objects/Sources/Radiant Source Model Files"
            case KnownFolder.ObjectsSourcesSourceFiles:
                return "/Objects/Sources/Source Files"
            case KnownFolder.ObjectsSourcesSpectrumFiles:
                return "/Objects/Sources/Spectrum Files"
            case KnownFolder.ObjectsTabulatedObjects:
                return "/Objects/Tabulated Objects"
            case KnownFolder.PopBeamFiles:
                return "/POP/BEAMFILES"
            case KnownFolder.Profiles:
                return "/Profiles"
            case KnownFolder.ScatterData:
                return "/ScatterData"
            case KnownFolder.Tolerance:
                return "/Tolerance"
            case KnownFolder.Udo:
                return "/UDO"
            case KnownFolder.ZosApiExtensions:
                return "/ZOS-API/Extensions"
            case KnownFolder.ZosApiOperands:
                return "/ZOS-API/Operands"
            case KnownFolder.ZosApiUserAnalysis:
                return "/ZOS-API/User Analysis"
            case KnownFolder.DllBirefringence:
                return "/"
        raise ValueError(f"Unknown KnownFolder value: {val}")


class Operation(Enum):
    """Operations available for the File Manager tool."""

    _None = 0
    GetFilesInUse = auto()
    GetAdditionalFiles = auto()

    @staticmethod
    def from_str(name: str) -> "Operation":
        """Convert a string name to the corresponding :class:`.Operation` member.

        Parameters
        ----------
        name : str
            The name of the operation. Use ``"None"`` to retrieve the null operation.

        Returns
        -------
        operation : :class:`.Operation`
            The corresponding operation enum member.
        """
        if name.casefold() == "none":
            return Operation["_None"]
        else:
            return Operation[name]


_CH_TY_KNOWN_FOLDERS = [i.name.casefold() for i in KnownFolder]
