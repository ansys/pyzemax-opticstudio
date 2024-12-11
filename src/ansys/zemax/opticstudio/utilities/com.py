"""Helper functions for dealing with conversions to / from COM API types and objects."""

from functools import reduce, wraps
from typing import Any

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
    from .. import _SESSION

    AT = AnalysisType

    match analysis_type:
        case AT.StandardSpot | AT.FullFieldSpot | AT.ThroughFocusSpot | AT.MatrixSpot:
            # All these analyses use the same IAS_Spot interface in the ZOS-API
            name = "Spot"
        case AT.OpticalPathFan | AT.RayFan | AT.PupilAberrationFan:
            # All these analyses use the same IAS_Fan interface in the ZOS-API
            name = "Fan"
        case _:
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


def getsettingstypecodeprefix(analysis_type: AnalysisType) -> str:
    """Get the type code prefix for setting names for the specified analysis type."""
    match analysis_type:
        # TODO (sjr) Define other prefixes needed for no-settings-interface analyses
        case AnalysisType.DetectorViewer:
            return "DVW"
        case AnalysisType.ExtendedDiffractionImageAnalysis:
            return "EXD"
        case AnalysisType.ShadedModel:
            return "SHA"

    return ""


def getsettingnames(COM_settings, unreadable=None):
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
    if not unreadable:
        unreadable = ()

    return tuple(
        m
        for m in dir(COM_settings)
        if m not in unreadable and m[0].isupper() and not callable(getattr(COM_settings, m))
    )


def raise_if_disconnected(prop):
    """Raise error when accessing ZOS-API type or object if connection is not open."""

    @wraps(prop)
    def wrapper(param):
        from .. import _SESSION

        if not _SESSION.active and not _SESSION.attempting_connection:
            raise RuntimeError(
                "Not connected to ZOS-API! Cannot access any ZOS-API types or objects."
            )
        return prop(param)

    return wrapper


def raise_if_owner_destroyed(owner_type_name: str, self_type_name: str):
    """Raise error when accessing an "owner" type property when owner deleted."""

    def decorator(prop):
        def wrapper(*args, **kwargs):
            owner = prop(*args, **kwargs)
            if owner is None:
                raise RuntimeError(
                    f"The {owner_type_name} which owns this {self_type_name} has been deleted! "
                    f"This may be a bug, open a report at: https://github.com/ansys-internal/pyzemax-opticstudio/issues"
                )
            return owner

        return wrapper

    return decorator
