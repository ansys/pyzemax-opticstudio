"""Enums for tool types."""

from enum import Enum, auto


class ToolType(Enum):
    """The type of an tool."""

    # TODO (sjr) Add literals for other tools here. Note that these must be named such
    #            that doing TheSystem.Tools.Open<tool_type.name>() will work.
    NSCRayTrace = 0
    BatchRayTrace = auto()
    LightningTrace = auto()
    QuickAdjust = auto()
    QuickFocus = auto()
    QuickSensitivity = auto()
    FindBestAsphere = auto()
    ConvertAsphereTypes = auto()
    LocalOptimization = auto()
    GlobalOptimization = auto()
    HammerOptimization = auto()
    Tolerancing = auto()
    ToleranceDataViewer = auto()
    RestoreZAR = auto()
    CreateZAR = auto()
    RestoreProject = auto()
    CreateProject = auto()
    ExportCAD = auto()
    Scale = auto()
    MeritFunctionCalculator = auto()
    LensCatalogs = auto()
    MaterialsCatalog = auto()
    ConvertToNSCGroup = auto()
    DesignLockdown = auto()
    CriticalRaysetGenerator = auto()
    RMSSpotRadiusCalculator = auto()
    RayAimingWizard = auto()
    ShadedModelVisualizationExport = auto()
    ExportToSpeosLensSystem = auto()
    ExportToSpeosWhitebox = auto()
    RayDatabaseReader = auto()
    SequenceSelector = auto()
