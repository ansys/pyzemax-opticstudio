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

"""Helper functions for dealing with conversions to / from Dot Net API types and objects."""

from functools import reduce, wraps
import importlib
from types import ModuleType
from typing import Any

import numpy as np

from ..enums.analyses import AnalysisType


def get_zosapi_module(sub_pkg: str | None = None) -> ModuleType:
    """Retrieve the ZOS-API module, or a qualified sub-module of this.

    Parameters
    ----------
    sub_pkg : str | None
        Sub-module of ZOS-API namespace, qualified with dots between
        each child name.

        Default: None, such that the root ZOS-API module is returned.

    Returns
    -------
    module : ModuleType
        The ZOS-API module, or the requested sub-module if `sub_pkg` given.
    """
    from .. import _SESSION

    if not sub_pkg:
        return _SESSION.ZOSAPI

    return reduce(getattr, sub_pkg.split("."), _SESSION.ZOSAPI)


def get_zosapi_symbol(name: str) -> Any:
    """Retrieve a nested symbol within the root ZOS-API module.

    Parameters
    ----------
    name : str
        Name of the symbol to retrieve, excluding the leading ``"ZOSAPI."``

    Returns
    -------
    symbol : Any
        The ZOS-API symbol corresponding to the given name.
    """
    from .. import _SESSION

    return reduce(getattr, name.split("."), _SESSION.ZOSAPI)


def getsettingsinterface(analysis_type: AnalysisType) -> Any:
    """Retrieve the ZOS-API interface class type corresponding to the specified analysis.

    Parameters
    ----------
    analysis_type : :class:`.AnalysisType`
        The type of analysis to retrieve the settings interface for.

    Returns
    -------
    IAS_Object : Any
        The ZOS-API settings interface type for the analysis.
    """
    AT = AnalysisType

    namespace_name = "Analysis.Settings"
    interface_name = analysis_type.name
    match analysis_type:
        case AT.OpticalPathFan | AT.RayFan | AT.PupilAberrationFan:
            namespace_name += ".Fans"
            # All these analyses use the same IAS_Fan interface in the ZOS-API
            interface_name = "Fan"
        case AT.StandardSpot | AT.FullFieldSpot | AT.ThroughFocusSpot | AT.MatrixSpot:
            namespace_name += ".Spot"
            # All these analyses use the same IAS_Spot interface in the ZOS-API
            interface_name = "Spot"
        case (
            AT.FieldCurvatureAndDistortion
            | AT.FocalShiftDiagram
            | AT.FullFieldAberration
            | AT.GridDistortion
            | AT.LateralColor
            | AT.LongitudinalAberration
            | AT.RayTrace
            | AT.SeidelCoefficients
            | AT.SeidelDiagram
            | AT.ZernikeAnnularCoefficients
            | AT.ZernikeCoefficientsVsField
            | AT.ZernikeFringeCoefficients
            | AT.ZernikeStandardCoefficients
        ):
            namespace_name += ".Aberrations"
        case (
            AT.FftMtf
            | AT.FftMtfMap
            | AT.FftMtfvsField
            | AT.FftSurfaceMtf
            | AT.FftThroughFocusMtf
            | AT.GeometricMtf
            | AT.GeometricMtfMap
            | AT.GeometricMtfvsField
            | AT.GeometricThroughFocusMtf
            | AT.HuygensMtf
            | AT.HuygensMtfvsField
            | AT.HuygensSurfaceMtf
            | AT.HuygensThroughFocusMtf
            | AT.NSCGeometricMtf
            | AT.ContrastLoss
        ):
            namespace_name += ".Mtf"
            if analysis_type == AT.ContrastLoss:
                interface_name = "ContrastLossMap"
        case AT.FftPsf | AT.FftPsfCrossSection | AT.FftPsfLineEdgeSpread | AT.HuygensPsf | AT.HuygensPsfCrossSection:
            namespace_name += ".Psf"
        case AT.RMSField | AT.RMSFieldMap | AT.RMSFocus | AT.RMSLambdaDiagram:
            namespace_name += ".RMS"
        case AT.Foucault:
            namespace_name += ".Wavefront"
        case (
            AT.SurfaceCurvature
            | AT.SurfaceCurvatureCross
            | AT.SurfacePhase
            | AT.SurfacePhaseCross
            | AT.SurfacePhaseSlope
            | AT.SurfacePhaseSlopeCross
            | AT.SurfaceSag
            | AT.SurfaceSagCross
            | AT.SurfaceSlope
            | AT.SurfaceSlopeCross
        ):
            namespace_name += ".Surface"
        case AT.DiffEfficiency2D | AT.DiffEfficiencyAngular | AT.DiffEfficiencyChromatic:
            namespace_name += ".DiffractionEfficiency"
        case (
            AT.DiffractionEncircledEnergy
            | AT.ExtendedSourceEncircledEnergy
            | AT.GeometricEncircledEnergy
            | AT.GeometricLineEdgeSpread
        ):
            namespace_name += ".EncircledEnergy"
        case AT.GeometricImageAnalysis | AT.ImageSimulation | AT.RelativeIllumination:
            namespace_name += ".ExtendedScene"
        case AT.GrinProfile | AT.InternalTransmissionvsWavelength:
            namespace_name += ".Material"
        case (
            AT.ReflectionvsAngle
            | AT.TransmissionvsAngle
            | AT.AbsorptionvsAngle
            | AT.ReflectionvsWavelength
            | AT.TransmissionvsWavelength
            | AT.AbsorptionvsWavelength
        ):
            namespace_name += ".Coatings"
            if "Angle" in analysis_type.name:
                interface_name = "RTA_Angle"
            else:
                interface_name = "RTA_Wavelength"
        case AT.NSCSurfaceSag:
            namespace_name += ".NSCSurface"
        case AT.NSCSpotStandardNative:
            namespace_name += ".NSCSpot"
            interface_name = "NSCSpot"
        case AT.DetectorViewer | AT.NSCSingleRayTrace:
            namespace_name += ".RayTracing"
        case AT.PhysicalOpticsPropagation:
            namespace_name = "Analysis.PhysicalOptics"

    return get_zosapi_symbol(f"{namespace_name}.IAS_{interface_name}")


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


def getsettingnames(TheSettings, unreadable=None) -> tuple[str, ...]:
    """Get the ZOS-API names of the settings associated with the given ZOS-API settings object.

    Parameters
    ----------
    TheSettings : Any
        The .NET API settings, or settings-like, object.

    Returns
    -------
    names : tuple[str]
        The names of all the settings associated with the settings object.
    """
    notsettings = (  # these are generic Tool properties not to be interpreted as settings
        "CanCancel",
        "ErrorMessage",
        "IsAsynchronous",
        "IsFiniteDuration",
        "IsRunning",
        "IsValid",
        "Progress",
        "Status",
        "Succeeded",
        "ImageExportData",
    )

    if not unreadable:
        unreadable = ()

    return tuple(
        m
        for m in dir(TheSettings)
        if (
            m not in unreadable
            and m not in notsettings
            and m[0].isupper()
            and not callable(getattr(TheSettings, m))
            # filter out System.Collections properties that are not actually settings
            and not hasattr(getattr(TheSettings, m), "Count")
        )
    )


def raise_if_disconnected(prop):
    """Raise error when accessing ZOS-API type or object if connection is not open."""

    @wraps(prop)
    def wrapper(param):
        from .. import _SESSION

        if not _SESSION.active and not _SESSION.attempting_connection:
            raise RuntimeError("Not connected to ZOS-API! Cannot access any ZOS-API types or objects.")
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


def suppress_remoting_exception(func):
    """Suppress `System.Runtime.Remoting.RemotingException` exceptions via decorator."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as ex:
            if "RemotingException" in type(ex).__name__:
                pass
            else:
                raise

    return wrapper


def make_dotnet_list(*args, dtype: type | None = None):
    """Construct a ``System.Collections.Generic.List`` from the given arguments.

    Parameters
    ----------
    args : tuple
        A sequence of arguments to construct the List from. All arguments must
        be convertible to `dtype` (see below) for this function to work.

    dtype : type
        The inner type of the elements in the created container. All items in
        `args` will be converted to this type before being added to the container.

        Default: None, such that the type of the first item in `args` is used.

    Returns
    -------
    net_list : System.Collections.Generic.List
        A .NET List object containing the data from `args`.
    """
    System = importlib.import_module("System")

    if dtype is None:
        if not args:
            raise ValueError("No arguments given, and no dtype specified - cannot create List!")
        dtype = type(args[0])

    dtype = {
        float: System.Double,
        np.float64: System.Double,
        np.float32: System.Single,
        int: System.Int32,
        np.int64: System.Int64,
        np.int32: System.Int32,
        np.uint64: System.UInt64,
        np.uint32: System.UInt32,
        str: System.String,
    }.get(dtype) or dtype

    net_list = System.Collections.Generic.List[dtype]()
    for item in args:
        if type(item) != dtype:  # explicit conversion for non-identical types
            item = dtype(item)  # pyright: ignore[reportOptionalCall]
        net_list.Add(item)
    return net_list
