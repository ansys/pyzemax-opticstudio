# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Surface settings for physical optics propagation."""

import logging
import math
from numbers import Integral
from typing import TYPE_CHECKING, Any, Literal
import weakref

from ..env import logdetail
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import PrintableBase
from ..utilities.net import get_zosapi_symbol, raise_if_owner_destroyed
from ..utilities.units import lens_quantity

if TYPE_CHECKING:
    from .surface import Surface

logger = logging.getLogger(__name__)

_TY_PILOT_RADIUS_MODE = Literal["best_fit", "shorter", "longer", "x", "y", "plane", "user"]
_PILOT_RADIUS_MODES: dict[_TY_PILOT_RADIUS_MODE, str] = {
    "best_fit": "BestFit",
    "shorter": "Shorter",
    "longer": "Longer",
    "x": "X",
    "y": "Y",
    "plane": "Plane",
    "user": "User",
}


class PhysicalOpticsSurfaceSettings(PrintableBase):
    """Physical optics settings associated with a sequential surface.

    Access these settings through :attr:`.Surface.physical_optics_settings`.
    Widths and pilot radii accept quantities, unit-bearing strings, or numbers
    in the owning system's lens units. Sampling counts are integers rather than
    ZOS-API enum indices.
    """

    def __init__(self, owner: "Surface"):
        """Initialize the settings for the owning surface."""
        self.__owner = weakref.ref(owner)

    def _set_value(self, name: str, value: Any):
        data = self.ThePhysicalOpticsData
        setattr(data, name, value)
        actual = getattr(data, name)
        if actual != value:
            raise RuntimeError(
                f"OpticStudio did not set physical optics setting '{name}' to {value!r}. "
                f"The current value is {actual!r}."
            )
        logdetail(logger, "Set physical optics %s at surface '%s' to: %s", name, self.owner.name, value)

    def __str__(self) -> str:
        """Make a string representation of the physical optics settings."""
        return f"""Physical Optics Surface Settings
    Use Rays                  : {self.use_rays}
    Rescale Beam Using Rays   : {self.rescale_beam}
    Use Angular Spectrum      : {self.use_angular_spectrum}
    Draw Beam                 : {self.draw_beam}
    Recompute Pilot Beam      : {self.recompute_pilot_beam}
    Use X-axis Reference      : {self.use_x_axis_reference}
    Resample After Refraction : {self.resample}
    Auto Resample             : {self.auto_resample}
    Sampling X / Y            : {self.sampling_x} / {self.sampling_y}
    Width X / Y               : {self.width_x:~P} / {self.width_y:~P}
    Pilot Radius Mode         : {self.pilot_radius_mode}
    Pilot Radius X / Y        : {self.pilot_radius_x:~P} / {self.pilot_radius_y:~P}"""

    @property
    def use_rays(self) -> bool:
        """Use ray tracing instead of diffraction to propagate to the next surface.

        This is required for non-sequential, birefringent, gradient-index, and
        STAR volumetric surfaces. OpticStudio enables it automatically when
        these surface types are added.
        """
        return bool(self.ThePhysicalOpticsData.UseRaysToPropagateToNextSurface)

    @use_rays.setter
    def use_rays(self, value: bool):
        self._set_value("UseRaysToPropagateToNextSurface", bool(value))

    @property
    def rescale_beam(self) -> bool:
        """Use ray data to account for changes in beam shape and size.

        This is the inverse of ZOS-API's ``DoNotRescaleBeamSizeUsingRayData``.
        Disable it when the ray grid is unsuitable for determining the beam
        shape, for example near a caustic.
        """
        return not bool(self.ThePhysicalOpticsData.DoNotRescaleBeamSizeUsingRayData)

    @rescale_beam.setter
    def rescale_beam(self, value: bool):
        self._set_value("DoNotRescaleBeamSizeUsingRayData", not bool(value))

    @property
    def use_angular_spectrum(self) -> bool:
        """Force the angular spectrum propagator instead of automatic selection.

        The array width remains constant. Use this only when the beam size
        does not change substantially over the propagation distance.
        """
        return bool(self.ThePhysicalOpticsData.UseAngularSpectrumPropagator)

    @use_angular_spectrum.setter
    def use_angular_spectrum(self, value: bool):
        self._set_value("UseAngularSpectrumPropagator", bool(value))

    @property
    def draw_beam(self) -> bool:
        """Draw the saved beam file at this surface in shaded model layouts.

        The ZBF filename must match the lens filename with a four-digit surface
        number suffix. If the file exists, it is drawn instead of the surface.
        This option is therefore best suited to dummy surfaces.
        """
        return bool(self.ThePhysicalOpticsData.DrawThisLensOnShadedModel)

    @draw_beam.setter
    def draw_beam(self, value: bool):
        self._set_value("DrawThisLensOnShadedModel", bool(value))

    @property
    def recompute_pilot_beam(self) -> bool:
        """Refit the pilot beam to the actual beam after this surface.

        This is useful after a surface such as a pinhole that changes the beam
        characteristics without introducing optical power.
        """
        return bool(self.ThePhysicalOpticsData.ReComputePilotBeamParameters)

    @recompute_pilot_beam.setter
    def recompute_pilot_beam(self, value: bool):
        self._set_value("ReComputePilotBeamParameters", bool(value))

    @property
    def use_x_axis_reference(self) -> bool:
        """Align the transfer-function ray grid with the beam's X-axis.

        The default is alignment with the Y-axis. X-axis alignment can be
        useful in highly tilted systems.
        """
        return bool(self.ThePhysicalOpticsData.UseXaxisReference)

    @use_x_axis_reference.setter
    def use_x_axis_reference(self, value: bool):
        self._set_value("UseXaxisReference", bool(value))

    @property
    def resample(self) -> bool:
        """Resample the beam after refraction through this surface.

        Use :attr:`sampling_x`, :attr:`sampling_y`, :attr:`width_x`, and
        :attr:`width_y` for manual resampling, or enable :attr:`auto_resample`.
        OpticStudio ignores resampling when :attr:`use_rays` is enabled.
        """
        return bool(self.ThePhysicalOpticsData.ResampleAfterRefraction)

    @resample.setter
    def resample(self, value: bool):
        self._set_value("ResampleAfterRefraction", bool(value))

    @property
    def auto_resample(self) -> bool:
        """Automatically refit the pilot beam and choose resampled beam widths.

        This applies when :attr:`resample` is enabled. The number of sampling
        points along each axis is not changed. Enable :attr:`resample` before
        setting this to True.
        """
        return bool(self.ThePhysicalOpticsData.AutoResample)

    @auto_resample.setter
    def auto_resample(self, value: bool):
        if value and not self.resample:
            raise RuntimeError("Enable resample before enabling auto_resample.")
        self._set_value("AutoResample", bool(value))

    def _require_manual_resampling(self):
        if not self.resample or self.auto_resample:
            raise RuntimeError("Enable resample and disable auto_resample before changing manual resampling settings.")

    def _set_sampling(self, axis: Literal["X", "Y"], value: int):
        if isinstance(value, bool) or not isinstance(value, Integral):
            raise TypeError("Surface POP sampling must be an integer.")
        if value not in (32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384):
            raise ValueError("Surface POP sampling must be a power of two from 32 through 16384.")
        self._require_manual_resampling()
        sampling = get_zosapi_symbol(f"Editors.LDE.XYSampling.S{value}")
        self._set_value(f"{axis}Sampling", sampling)

    @property
    def sampling_x(self) -> int:
        """Number of X sampling points after resampling, a power of two from 32 to 16384.

        Enable :attr:`resample` and disable :attr:`auto_resample` before setting.
        """
        return int(str(self.ThePhysicalOpticsData.XSampling).removeprefix("S"))

    @sampling_x.setter
    def sampling_x(self, value: int):
        self._set_sampling("X", value)

    @property
    def sampling_y(self) -> int:
        """Number of Y sampling points after resampling, a power of two from 32 to 16384.

        Enable :attr:`resample` and disable :attr:`auto_resample` before setting.
        """
        return int(str(self.ThePhysicalOpticsData.YSampling).removeprefix("S"))

    @sampling_y.setter
    def sampling_y(self, value: int):
        self._set_sampling("Y", value)

    def _set_length(self, name: str, value: ConvertableToRealScalarQuantityTy):
        quantity = lens_quantity(value, self.owner.opsys)
        magnitude = float(quantity.m)
        if not math.isfinite(magnitude):
            raise ValueError("Surface POP lengths must be finite; use zero for an infinite pilot radius.")
        if name in ("XWidth", "YWidth"):
            if magnitude <= 0:
                raise ValueError("Surface POP beam widths must be positive.")
            self._require_manual_resampling()
        elif self.pilot_radius_mode != "user":
            raise RuntimeError("Set pilot_radius_mode to 'user' before changing pilot radii.")
        self._set_value(name, magnitude)

    @property
    def width_x(self) -> RealQuantityTy:
        """Full X array width for manual resampling, in lens units.

        Enable :attr:`resample` and disable :attr:`auto_resample` before setting.
        """
        return lens_quantity(float(self.ThePhysicalOpticsData.XWidth), self.owner.opsys)

    @width_x.setter
    def width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._set_length("XWidth", value)

    @property
    def width_y(self) -> RealQuantityTy:
        """Full Y array width for manual resampling, in lens units.

        Enable :attr:`resample` and disable :attr:`auto_resample` before setting.
        """
        return lens_quantity(float(self.ThePhysicalOpticsData.YWidth), self.owner.opsys)

    @width_y.setter
    def width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._set_length("YWidth", value)

    @property
    def pilot_radius_mode(self) -> _TY_PILOT_RADIUS_MODE:
        """Method used to select the output pilot beam's phase radius of curvature.

        ``"best_fit"`` fits the pilot beam using ray tracing and is recommended.
        ``"shorter"`` and ``"longer"`` select between the X/Y phase radii;
        ``"x"`` and ``"y"`` select an axis explicitly. ``"plane"`` places a
        waist at this surface with infinite phase radius. ``"user"`` uses
        :attr:`pilot_radius_x` and :attr:`pilot_radius_y`.
        """
        api_name = str(self.ThePhysicalOpticsData.OutputPilotRadius)
        for alias, name in _PILOT_RADIUS_MODES.items():
            if name == api_name:
                return alias
        raise ValueError(f"Unrecognized output pilot radius mode from ZOS-API: {api_name!r}")

    @pilot_radius_mode.setter
    def pilot_radius_mode(self, value: _TY_PILOT_RADIUS_MODE):
        if value not in _PILOT_RADIUS_MODES:
            raise ValueError(f"Output pilot radius mode must be one of: {tuple(_PILOT_RADIUS_MODES)}")
        self._set_value(
            "OutputPilotRadius", get_zosapi_symbol(f"Editors.LDE.PilotRadiusMode.{_PILOT_RADIUS_MODES[value]}")
        )

    @property
    def pilot_radius_x(self) -> RealQuantityTy:
        """User-defined X phase radius in lens units; zero means infinite radius.

        Set :attr:`pilot_radius_mode` to ``"user"`` before changing this value.
        """
        return lens_quantity(float(self.ThePhysicalOpticsData.XRadius), self.owner.opsys)

    @pilot_radius_x.setter
    def pilot_radius_x(self, value: ConvertableToRealScalarQuantityTy):
        self._set_length("XRadius", value)

    @property
    def pilot_radius_y(self) -> RealQuantityTy:
        """User-defined Y phase radius in lens units; zero means infinite radius.

        Set :attr:`pilot_radius_mode` to ``"user"`` before changing this value.
        """
        return lens_quantity(float(self.ThePhysicalOpticsData.YRadius), self.owner.opsys)

    @pilot_radius_y.setter
    def pilot_radius_y(self, value: ConvertableToRealScalarQuantityTy):
        self._set_length("YRadius", value)

    @property
    @raise_if_owner_destroyed("surface", "physical optics settings")
    def owner(self) -> "Surface":
        """The surface that owns these physical optics settings."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    def ThePhysicalOpticsData(self) -> Any:
        """The underlying ``ZOSAPI.Editors.LDE.ILDEPhysicalOpticsData``.

        Resolve through the surface so retained settings follow surface
        insertions, removals, and type changes.
        """
        return self.owner.TheLDERow.PhysicalOpticsData
