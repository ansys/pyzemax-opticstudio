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

"""A package wrapping the Ansys Zemax OpticStudio API (ZOS-API)."""

try:
    from .__version__ import __version__
except ImportError:
    __version__ = "?.?.?"

import logging as _logging

LOGGER = _logging.getLogger(__package__)
LOGGER.addHandler(_logging.NullHandler())

import pint as _pint

ureg = _pint.UnitRegistry(cache_folder=":auto:")
_pint.set_application_registry(ureg)
Quantity = ureg.Quantity
Unit = ureg.Unit

from .session import _ZOSSession

# Make the session to be referenced during
# execution of current Python kernel
_SESSION = _ZOSSession()

# Import the objects & functions which should be conveniently exposed
# to the user, such that they can be accessed via zmx.<name>
from . import (
    analyses,
    enums,
    env,
    nsc_objects,
    parameter,
    results,
    seqspecs,
    surfaces,
    typing,
    utilities,
    versioning,
    visualize,
)
from .enums.analyses import AnalysisType
from .enums.apertures import ApodizationType, SystemApertureType
from .enums.conn import ZOSConnectionType
from .enums.detectors import DetectorMirroringMode, DetectorPolarizationMode
from .enums.fields import FieldNormType, FieldType
from .enums.files import ZRDFormatType
from .enums.nscobjects import NscObjectType
from .enums.parameters import ParameterCategory, ParameterSolveType
from .enums.surfaces import SurfaceType
from .enums.tools import ToolType
from .enums.tracing import RayStatus
from .env import auto_configure, configure, suppress_logs, temp_log_level
from .launcher import close_zos, get_zos, launch_zos, link_zos, where_zos_versions
from .opsys.nsc import NscDrawExplicitRayTraceOptions, NscDrawRayTraceOptions
from .opsys.seq import (
    SeqDrawGridRayTraceOptions,
    SeqDrawHexapolarRayTraceOptions,
    SeqDrawListRayTraceOptions,
    SeqDrawRandomRayTraceOptions,
    SeqDrawRingRayTraceOptions,
    SeqDrawXFanRayTraceOptions,
    SeqDrawXYFanRayTraceOptions,
    SeqDrawYFanRayTraceOptions,
)
from .tools.arghelpers import ExplicitNscRays, SourceFileOption, ZRDFileOption
from .utilities.net import get_zosapi_module, get_zosapi_symbol
from .utilities.units import value_magnitude
from .versioning import (
    SUPPORTED_OPTICSTUDIO_MAX,
    SUPPORTED_OPTICSTUDIO_MIN,
    get_supported_opticstudio_version_range,
    is_supported_opticstudio_version,
)
