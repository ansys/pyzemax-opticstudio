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

"""Enums for sequential surfaces."""

from enum import Enum, auto
from typing import Literal

from .base import VersionedEnum


class SurfaceType(VersionedEnum):
    """Available sequential surface types."""

    ABCD = 0
    AlternateEven = auto()
    AlternateOdd = auto()
    AnnularZernikeSag = auto()
    Atmospheric = auto()
    Biconic = auto()
    BiconicZernike = auto()
    Binary1 = auto()
    Binary2 = auto()
    Binary3 = auto()
    Binary4 = auto()
    BirefringentIn = auto()
    BirefringentOut = auto()
    BlackBoxLens = auto()
    ChebyShv = auto()
    Conjugate = auto()
    CoordinateBreak = auto()
    CubicSpline = auto()
    CylinderFrensel = auto()
    CylinderFresnel = CylinderFrensel
    Data = auto()
    DiffractionGrating = auto()
    EllipticalGrating1 = auto()
    EllipticalGrating2 = auto()
    EvenAspheric = auto()
    ExtendedToroidalGrating = auto()
    ExtendedAsphere = auto()
    ExtendedCubicSpline = auto()
    ExtendedFresnel = auto()
    ExtendedOddAsphere = auto()
    ExtendedPolynomial = auto()
    Fresnel = auto()
    GeneralizedFresnel = auto()
    Gradient1 = auto()
    Gradient2 = auto()
    Gradient3 = auto()
    Gradient4 = auto()
    Gradient5 = auto()
    Gradient6 = auto()
    Gradient7 = auto()
    Gradient9 = auto()
    Gradient10 = auto()
    Gradient12 = auto()
    Gradium = auto()
    GridGradient = auto()
    GridPhase = auto()
    GridSag = auto()
    Hologram1 = auto()
    Hologram2 = auto()
    Irregular = auto()
    JonesMatrix = auto()
    NonSequential = auto()
    OddAsphere = auto()
    OddCosine = auto()
    OffAxisConicFreeform = auto()
    OpticallyFabricatedHologram = auto()
    Paraxial = auto()
    ParaxialXY = auto()
    Periodic = auto()
    Polynomial = auto()
    QTypeAsphere = auto()
    QTypeFreeform = auto()
    RadialGrating = auto()
    RadialNurbs = auto()
    RetroReflect = auto()
    SlideSurface = auto()
    Standard = auto()
    Superconic = auto()
    Tilted = auto()
    Toroidal = auto()
    ToroidalGrat = auto()
    ToroidalHologram = auto()
    ToroidalNurbs = auto()
    UserDefined = auto()
    VariableLineSpaceGrating = auto()
    ZernikeAnnularPhase = auto()
    ZernikeFringePhase = auto()
    ZernikeFringeSag = auto()
    ZernikeStandardPhase = auto()
    ZernikeStandardSag = auto()
    ZonePlate = auto()
    Freeform = auto()
    MuellerMatrix = auto()

    @staticmethod
    def get_version_constraints():
        """Retrieve a map of enum member names to their minimum required AZOS versions."""
        return {"MuellerMatrix": ("26R1", None)}


# fmt: off

# TODO (sjr) Remove corresponding literals here when the surface class has been wrapped
_Ty_ProxySurfaceTypes = Literal[
    SurfaceType.AnnularZernikeSag, "AnnularZernikeSag",
    SurfaceType.BiconicZernike, "BiconicZernike",
    SurfaceType.Binary1, "Binary1",
    SurfaceType.Binary2, "Binary2",
    SurfaceType.Binary3, "Binary3",
    SurfaceType.Binary4, "Binary4",
    SurfaceType.BirefringentIn, "BirefringentIn",
    SurfaceType.BirefringentOut, "BirefringentOut",
    SurfaceType.ChebyShv, "ChebyShv",
    SurfaceType.Conjugate, "Conjugate",
    SurfaceType.CylinderFrensel, "CylinderFrensel",
    SurfaceType.Data, "Data",
    SurfaceType.EllipticalGrating1, "EllipticalGrating1",
    SurfaceType.EllipticalGrating2, "EllipticalGrating2",
    SurfaceType.ExtendedToroidalGrating, "ExtendedToroidalGrating",
    SurfaceType.ExtendedFresnel, "ExtendedFresnel",
    SurfaceType.GeneralizedFresnel, "GeneralizedFresnel",
    SurfaceType.Gradient1, "Gradient1",
    SurfaceType.Gradient2, "Gradient2",
    SurfaceType.Gradient3, "Gradient3",
    SurfaceType.Gradient4, "Gradient4",
    SurfaceType.Gradient5, "Gradient5",
    SurfaceType.Gradient6, "Gradient6",
    SurfaceType.Gradient7, "Gradient7",
    SurfaceType.Gradient9, "Gradient9",
    SurfaceType.Gradient10, "Gradient10",
    SurfaceType.Gradient12, "Gradient12",
    SurfaceType.Gradium, "Gradium",
    SurfaceType.GridGradient, "GridGradient",
    SurfaceType.GridPhase, "GridPhase",
    SurfaceType.Hologram1, "Hologram1",
    SurfaceType.Hologram2, "Hologram2",
    SurfaceType.NonSequential, "NonSequential",
    SurfaceType.OffAxisConicFreeform, "OffAxisConicFreeform",
    SurfaceType.OpticallyFabricatedHologram, "OpticallyFabricatedHologram",
    SurfaceType.Periodic, "Periodic",
    SurfaceType.QTypeFreeform, "QTypeFreeform",
    SurfaceType.RadialGrating, "RadialGrating",
    SurfaceType.RadialNurbs, "RadialNurbs",
    SurfaceType.RetroReflect, "RetroReflect",
    SurfaceType.SlideSurface, "SlideSurface",
    SurfaceType.Superconic, "Superconic",
    SurfaceType.Toroidal, "Toroidal",
    SurfaceType.ToroidalGrat, "ToroidalGrat",
    SurfaceType.ToroidalHologram, "ToroidalHologram",
    SurfaceType.ToroidalNurbs, "ToroidalNurbs",
    SurfaceType.UserDefined, "UserDefined",
    SurfaceType.VariableLineSpaceGrating, "VariableLineSpaceGrating",
    SurfaceType.ZernikeAnnularPhase, "ZernikeAnnularPhase",
    SurfaceType.ZernikeFringePhase, "ZernikeFringePhase",
    SurfaceType.ZernikeFringeSag, "ZernikeFringeSag",
    SurfaceType.ZernikeStandardPhase, "ZernikeStandardPhase",
    SurfaceType.ZonePlate, "ZonePlate",
    SurfaceType.Freeform, "Freeform",
]
# fmt: on


class ParaxialSurfaceOPDMode(Enum):
    """Paraxial surface OPD calculation modes."""

    RealParabasalRayConjugates = 0
    PhaseIntegration = 1
    AssumeInfiniteConjugates = 2
    ParaxialParabasalRayConjugates = 3

    @staticmethod
    def from_string(mode: str) -> "ParaxialSurfaceOPDMode":
        """Convert a string to a :class:`ParaxialSurfaceOPDMode`."""
        match mode.replace(" ", "").lower():
            case "realparabasalrayconjugates":
                return ParaxialSurfaceOPDMode.RealParabasalRayConjugates
            case "phaseintegration":
                return ParaxialSurfaceOPDMode.PhaseIntegration
            case "assumeinfiniteconjugates":
                return ParaxialSurfaceOPDMode.AssumeInfiniteConjugates
            case "paraxialparabasalrayconjugates":
                return ParaxialSurfaceOPDMode.ParaxialParabasalRayConjugates
            case _:
                raise ValueError(
                    f"Expected one of 'real parabasal ray conjugates', 'phase integration', "
                    f"'assume infinite conjugates', or 'paraxial parabasal ray conjugates', but got {mode}"
                )


_TY_PARAXIAL_OPD_MODE = Literal[
    "real parabasal ray conjugates",
    "phase integration",
    "assume infinite conjugates",
    "paraxial parabasal ray conjugates",
]
