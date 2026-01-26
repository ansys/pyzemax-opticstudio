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
