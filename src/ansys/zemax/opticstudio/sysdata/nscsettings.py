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

"""System explorer non-sequential mode settings wrapper."""

import logging
from typing import TYPE_CHECKING
import weakref

from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import PrintableBase
from ..utilities.net import raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.units import lens_quantity, to_quantity

if TYPE_CHECKING:
    from .nscsd import NscSystemData

logger = logging.getLogger(__name__)


class SystemNSCSettings(PrintableBase):
    """Wrapper for system explorer non-sequential mode settings data."""

    def __init__(self, TheNSCSettings, owner: "NscSystemData"):
        """Construct from the underlying `ISDNonSeqData`."""
        self.__TheNSCSettings = TheNSCSettings
        self.__owner = weakref.ref(owner)

    def __str__(self) -> str:
        """Make a string representation of the non-sequential settings."""
        return f"""Non-Sequential Mode Settings
    Maximum Intersections Per Ray      : {self.max_intersections_per_ray}
    Maximum Segments Per Ray           : {self.max_segments_per_ray}
    Maximum Nested Touching Objects    : {self.max_nested_touching_objects}
    Maximum Source File Rays In Memory : {self.max_source_file_rays_in_memory}
    Minimum Relative Ray Intensity     : {self.min_relative_ray_intensity}
    Minimum Absolute Ray Intensity     : {self.min_absolute_ray_intensity:~P}
    Glue Distance                      : {self.glue_distance:~P}
    Missed Ray Draw Distance           : {self.missed_ray_draw_distance:~P}
    Use Simple Ray Splitting           : {self.use_simple_ray_splitting}
    Retrace Source File Rays On Open   : {self.retrace_source_file_rays_on_open}"""

    @property
    def max_intersections_per_ray(self) -> int:
        """The maximum number of intersections per ray."""
        return int(self.TheNSCSettings.MaximumIntersectionsPerRay)

    @max_intersections_per_ray.setter
    def max_intersections_per_ray(self, value: int):
        value = int(value)
        if value < 1 or value > 4000:
            raise ValueError("Maximum intersections per ray must be between 1 and 4000.")
        self.TheNSCSettings.MaximumIntersectionsPerRay = int(value)
        logger.info("Set maximum intersections per ray to: %d", value)

    @property
    def max_segments_per_ray(self) -> int:
        """The maximum number of segments per ray."""
        return int(self.TheNSCSettings.MaximumSegmentsPerRay)

    @max_segments_per_ray.setter
    def max_segments_per_ray(self, value: int):
        value = int(value)
        if value < 1 or value > 2000000:
            raise ValueError("Maximum segments per ray must be between 1 and 2,000,000.")
        self.TheNSCSettings.MaximumSegmentsPerRay = int(value)
        logger.info("Set maximum segments per ray to: %d", value)

    @property
    def max_nested_touching_objects(self) -> int:
        """The maximum number of nested touching objects."""
        return int(self.TheNSCSettings.MaximumNestedTouchingObjects)

    @max_nested_touching_objects.setter
    def max_nested_touching_objects(self, value: int):
        value = int(value)
        if value < 1:
            raise ValueError("Maximum nested touching objects must be at least 1.")
        self.TheNSCSettings.MaximumNestedTouchingObjects = int(value)
        logger.info("Set maximum nested touching objects to: %d", value)

    @property
    def max_source_file_rays_in_memory(self) -> int:
        """The maximum number of source file rays in memory."""
        return int(self.TheNSCSettings.MaximumSourceFileRaysInMemory)

    @max_source_file_rays_in_memory.setter
    def max_source_file_rays_in_memory(self, value: int):
        value = int(value)
        if value < 5000:
            raise ValueError("Maximum source file rays in memory must be at least 5000.")
        self.TheNSCSettings.MaximumSourceFileRaysInMemory = int(value)
        logger.info("Set maximum source file rays in memory to: %d", value)

    @property
    def min_relative_ray_intensity(self) -> float:
        """The minimum relative ray intensity."""
        return float(self.TheNSCSettings.MinimumRelativeRayIntensity)

    @min_relative_ray_intensity.setter
    def min_relative_ray_intensity(self, value: float):
        value = float(value)
        if value < 0 or value > 1:
            raise ValueError("Minimum relative ray intensity must be a positive fraction in [0, 1].")
        self.TheNSCSettings.MinimumRelativeRayIntensity = float(value)
        logger.info("Set minimum relative ray intensity to: %f", value)

    @property
    def min_absolute_ray_intensity(self) -> RealQuantityTy:
        """The minimum absolute ray intensity."""
        source_units = self.owner.opsys.system_data.units.source_units
        return to_quantity(float(self.TheNSCSettings.MinimumAbsoluteRayIntensity), source_units)

    @min_absolute_ray_intensity.setter
    def min_absolute_ray_intensity(self, value: ConvertableToRealScalarQuantityTy):
        source_units = self.owner.opsys.system_data.units.source_units
        qv = to_quantity(value, source_units)
        if qv.m < 0:
            raise ValueError("Minimum absolute ray intensity must be a positive value.")
        self.TheNSCSettings.MinimumAbsoluteRayIntensity = float(qv.m)
        logger.info(f"Set minimum absolute ray intensity to: {qv:~P}")

    @property
    def glue_distance(self) -> RealQuantityTy:
        """The glue distance."""
        return lens_quantity(float(self.TheNSCSettings.GlueDistanceInLensUnits), opsys=self.owner.opsys)

    @glue_distance.setter
    def glue_distance(self, value: ConvertableToRealScalarQuantityTy):
        qv = lens_quantity(value, opsys=self.owner.opsys)
        if qv.m < 1e-10 or qv.m > 1e-3:
            raise ValueError(f"Glue distance must be between 1e-10 and 1e-3 [{qv.u:~P}].")
        self.TheNSCSettings.GlueDistanceInLensUnits = float(qv.m)
        logger.info(f"Set glue distance to: {qv:~P}")

    @property
    def missed_ray_draw_distance(self) -> RealQuantityTy:
        """The missed ray draw distance."""
        return lens_quantity(float(self.TheNSCSettings.MissedRayDrawDistanceInLensUnits), opsys=self.owner.opsys)

    @missed_ray_draw_distance.setter
    def missed_ray_draw_distance(self, value: ConvertableToRealScalarQuantityTy):
        qv = lens_quantity(value, opsys=self.owner.opsys)
        if qv.m < 0:
            raise ValueError(f"Missed ray draw distance must be a positive value.")
        self.TheNSCSettings.MissedRayDrawDistanceInLensUnits = float(qv.m)
        if qv.m == 0:
            logger.info(
                "Set missed ray draw distance to 0, meaning OpticStudio will select a "
                "default value automatically when drawing missed rays and some sources."
            )
        else:
            logger.info(f"Set missed ray draw distance to: {qv:~P}")

    @property
    def use_simple_ray_splitting(self) -> bool:
        """Whether to use simple ray splitting."""
        return bool(self.TheNSCSettings.SimpleRaySplitting)

    @use_simple_ray_splitting.setter
    def use_simple_ray_splitting(self, value: bool):
        flag = bool(value)
        self.TheNSCSettings.SimpleRaySplitting = flag
        if flag:
            logger.warning(
                "Enabled simple ray splitting. This can result in reduced information about ray paths and "
                "interactions, but may improve performance for some scenarios due to fewer rays being traced."
            )
        else:
            logger.info("Disabled simple ray splitting, using full ray splitting behavior.")

    @property
    def retrace_source_file_rays_on_open(self) -> bool:
        """Whether to retrace source file rays on opening the lens file."""
        return bool(self.TheNSCSettings.RetraceSourceRaysUponFileOpen)

    @retrace_source_file_rays_on_open.setter
    def retrace_source_file_rays_on_open(self, value: bool):
        flag = bool(value)
        self.TheNSCSettings.RetraceSourceRaysUponFileOpen = flag
        if flag:
            logger.info("Enabled retracing of source file rays upon opening the lens file.")
        else:
            logger.info("Disabled retracing of source file rays upon opening the lens file.")

    @property
    @raise_if_owner_destroyed("system", "non-sequential settings")
    def owner(self) -> "NscSystemData":
        """The owner of this non-sequential settings object."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    @raise_if_disconnected
    def TheNSCSettings(self):
        """The underlying non-sequential settings data object.

        Type: ``ISDNonSeqData``
        """
        return self.__TheNSCSettings
