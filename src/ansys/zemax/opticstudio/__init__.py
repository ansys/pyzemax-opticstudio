# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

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
