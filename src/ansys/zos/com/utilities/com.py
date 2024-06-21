"""Helper functions for dealing with conversions to / from COM API types and objects."""

from functools import reduce
from typing import Any

from .. import _SESSION
from ..enums.analyses import AnalysisType


def getsettingsinterface(analysis_type: AnalysisType) -> Any:
    """Retrieve the COM Interface class type corresponding to the specified analysis.

    Parameters
    ----------
    analysis_type : :class:`.AnalysisType`
        The type of analysis to retrieve the settings interface for.

    Returns
    -------
    IAS_Object : Any
        The COM settings interface type for the analysis.
    """
    name = analysis_type.name

    try:
        COM_typeinfo = next(filter(lambda t: t.Name == f"IAS_{name}", _SESSION.COM_defined_types))
    except StopIteration:
        raise RuntimeError(
            f"Could not find the settings interface symbol: IAS_{name} "
            "- are you using the correct ZOS-API version?"
        )

    try:
        return reduce(getattr, COM_typeinfo.FullName.split("."), _SESSION.zos)
    except AttributeError:  # this should never happen, but check anyway
        raise RuntimeError(
            f"Found settings interface symbol 'IAS_{name}', but could "
            "not access the type from the determined namespace."
        )


_DEFAULT_SETTING_ALIASES = {  # some common setting names
    "obj": "ObjectNumber",
    "face": "FaceNumber",
    "wave": "Wavelength",
    "sampling": "SampleSize",
    "pupil_sampling": "PupilSampleSize",
    "image_sampling": "ImageSampleSize",
    "show_diff_lim": "ShowDiffractionLimit",
    "max_freq": "MaximumFrequency",
    "use_pol": "UsePolarization",
    "ray_density": "RayDensity",
    "field_density": "FieldDensity",
    "scan_type": "ScanType",
    "remove_tilt": "RemoveTilt",
    "num_rays": "NumberOfRays",
    "num_pixels": "NumberOfPixels",
    "check_aper": "CheckApertures",
}

_SETTING_ALIASES = {  # specific setting aliases for individual analyses
    # TODO (sjr) There are a lot of analyses, so there could be loads of entries in
    #            this dict. Given this, it may  be better to switch to loading some
    #            .json or .yml file (or similar) which contains these aliases. The file
    #            would be loaded from the standard .config directory location (i.e.
    #            %APPDATA%\Roaming\PyZOS on Windows, and ~/.config/PyZOS on Linux).
    AnalysisType.NSCSurfaceSag: {
        "obj": "ObjectNumber",
        "face": "FaceNumber",
        "mode": "ShowAs",
        "sampling": "Sampling",
        "xdec": "Decenter_X",
        "ydec": "Decenter_Y",
        "remove": "RemoveOption",
        "bfs_option": "BestFitSphereOption",
        "bfs_reverse": "BFSReverseDirection",
    }
}


def getsettingsaliases(analysis_type: AnalysisType = None):
    """Get a dict of pre-defined alias : COM setting name mappings for the specified analysis type.

    These include the default aliases, you can get these default aliases
    by calling this function with no argument.

    Parameters
    ----------
    analysis_type : :class:`.AnalysisType`
        The type of analysis to retrieve the settings interface for.

    Returns
    -------
    aliases : dict[str, str]
        Pre-defined aliases of setting names for the specified analysis.
    """
    return _DEFAULT_SETTING_ALIASES | _SETTING_ALIASES.get(analysis_type, dict())


def getsettingnames(COM_settings):
    """Get the COM names of the settings associated with the given COM settings object.

    Parameters
    ----------
    COM_settings : Any
        The COM API settings object (deriving from ``ZOSAPI.Analysis.Settings.IAS_``).

    Returns
    -------
    names : tuple[str]
        The names of all the settings associated with the COM settings object.
    """
    return tuple(
        m for m in dir(COM_settings) if m[0].isupper() and not callable(getattr(COM_settings, m))
    )
