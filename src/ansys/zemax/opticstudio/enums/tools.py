"""Enums for tool types."""

from enum import auto

from .base import VersionedEnum


class ToolType(VersionedEnum):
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
    NSCQuickFocus = auto()
    CrossSectionExport = auto()
    Seq3DViewerExport = auto()
    SeqShadedModelExport = auto()
    Nsc3DViewerExport = auto()
    NscShadedModelExport = auto()
    FileManager = auto()
    ProjectToFileConverter = auto()

    @property
    def nested_tools_interface(self) -> str | None:
        """The interface of the tool which contains nested tools, if applicable."""
        if self in (
            ToolType.CrossSectionExport,
            ToolType.Seq3DViewerExport,
            ToolType.SeqShadedModelExport,
            ToolType.Nsc3DViewerExport,
            ToolType.NscShadedModelExport,
        ):
            return "Layouts"
        return None

    @property
    def opener_method(self) -> str:
        """The method used to open the tool."""
        match self:
            case ToolType.Seq3DViewerExport:
                name = "3DViewerExport"
            case ToolType.SeqShadedModelExport:
                name = "ShadedModelExport"
            case ToolType.Nsc3DViewerExport:
                name = "NSC3DLayoutExport"
            case ToolType.NscShadedModelExport:
                name = "NSCShadedModelExport"
            case _:
                name = self.name
        return f"Open{name}"

    @staticmethod
    def get_version_constraints():
        """Retrieve a map of enum member names to their minimum required AZOS versions."""
        return {
            "ConvertToNSCGroup": (None, "ProfessionalEdition"),
            "SequenceSelector": ("25R2", "PremiumEdition"),
            "NSCQuickFocus": ("25R2.04", "PremiumEdition"),
        }
